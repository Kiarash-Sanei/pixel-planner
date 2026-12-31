import base64
import binascii
import datetime
import json
import secrets
import zoneinfo
from functools import wraps

from django.contrib.auth import authenticate, get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie

from .forms import DatePlanForm, EventForm, ProfileForm, clean_day
from .ics import calendar_text
from .models import DatePlan, Day, Event, Profile

MAX_DAYS = 10000
MAX_DIARY = 100_000
MAX_AVATAR_BYTES = 200_000
MAX_CALENDAR_RANGE = datetime.timedelta(days=5 * 366)
MAX_RANGE = datetime.timedelta(days=62)


class ApiError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def api(*methods, public=False):
    """JSON endpoint: checks method and login, parses the body, reports errors as JSON."""

    def decorate(view):
        @never_cache
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            try:
                if request.method not in methods:
                    raise ApiError("Method not allowed.", 405)
                if not public and not request.user.is_authenticated:
                    raise ApiError("Log in first.", 401)
                request.json = None
                if request.body:
                    try:
                        request.json = json.loads(request.body)
                    except ValueError:
                        raise ApiError("Invalid JSON.")
                if request.method in ("POST", "PUT") and not isinstance(request.json, dict):
                    raise ApiError("Send a JSON object.")
                return view(request, *args, **kwargs)
            except ApiError as error:
                return JsonResponse({"error": str(error)}, status=error.status)
            except Http404:
                return JsonResponse({"error": "That no longer exists. Reload the page."}, status=404)

        return wrapped

    return decorate


# Login


def user_json(user):
    profile = Profile.objects.filter(user=user).first() or Profile(user=user)
    return {
        "username": user.username,
        "name": profile.name,
        "nickname": profile.nickname,
        # Changes with every upload, so browsers never show an old picture.
        "avatar": f"/api/profile/avatar/?v={int(profile.updated_at.timestamp() * 1000)}" if profile.avatar else None,
    }


@ensure_csrf_cookie
@api("GET", public=True)
def me(request):
    return JsonResponse(user_json(request.user) if request.user.is_authenticated else {"username": None})


@api("POST", public=True)
def log_in(request):
    username, password = request.json.get("username"), request.json.get("password")
    if not isinstance(username, str) or not isinstance(password, str) or "\x00" in username:
        raise ApiError("Enter your username and password.")
    # Phones like to change capitalization, so usernames ignore it.
    match = get_user_model().objects.filter(username__iexact=username.strip()).first()
    user = authenticate(request, username=match.username if match else username, password=password)
    if user is None:
        raise ApiError("Wrong username or password.", 401)
    login(request, user)
    return JsonResponse(user_json(user))


@api("POST", public=True)
def log_out(request):
    logout(request)
    return HttpResponse(status=204)


# Profile


@api("PUT")
def profile(request):
    form = ProfileForm(request.json, instance=Profile.objects.get_or_create(user=request.user)[0])
    if not form.is_valid():
        raise ApiError(next(iter(form.errors.values()))[0])
    form.save()
    return JsonResponse(user_json(request.user))


@api("GET", "PUT", "DELETE")
def avatar(request):
    """The picture itself on GET. PUT takes `image`, a base64 JPEG."""
    if request.method == "GET":
        found = Profile.objects.filter(user=request.user).first()
        if not found or not found.avatar:
            raise ApiError("There is no picture.", 404)
        return HttpResponse(bytes(found.avatar), content_type="image/jpeg")
    image = b""
    if request.method == "PUT":
        try:
            image = base64.b64decode(request.json.get("image") or "", validate=True)
        except (TypeError, ValueError, binascii.Error):
            raise ApiError("Send a JPEG picture.")
        if len(image) > MAX_AVATAR_BYTES:
            raise ApiError("That picture is too large.")
        if not image.startswith(b"\xff\xd8\xff"):
            raise ApiError("Send a JPEG picture.")
    row = Profile.objects.get_or_create(user=request.user)[0]
    row.avatar = image
    row.save()
    return JsonResponse(user_json(request.user))


@api("PUT")
def password(request):
    """Change the password. Other devices are logged out; this one stays in."""
    current, new = request.json.get("current"), request.json.get("new")
    if not isinstance(current, str) or not isinstance(new, str):
        raise ApiError("Enter your current and new password.")
    if not request.user.check_password(current):
        raise ApiError("Your current password is wrong.")
    try:
        validate_password(new, request.user)
    except ValidationError as error:
        raise ApiError(" ".join(error.messages))
    request.user.set_password(new)
    request.user.save(update_fields=["password"])
    update_session_auth_hash(request, request.user)
    return HttpResponse(status=204)


# Calendar link


@api("GET", "POST", "DELETE")
def calendar_link(request):
    """The secret address other calendars can read. POST turns it on, DELETE makes the old address stop working."""
    row = Profile.objects.filter(user=request.user).first() or Profile(user=request.user)
    if request.method == "POST":
        zone = request.json.get("zone")
        if not isinstance(zone, str) or zone not in zoneinfo.available_timezones():
            raise ApiError("Unknown time zone.")
        first, last = request.json.get("from"), request.json.get("to")
        if first is not None or last is not None:
            first, last = parse_date(first, "from"), parse_date(last, "to")
            if not datetime.timedelta(0) <= last - first <= MAX_CALENDAR_RANGE:
                raise ApiError("Pick a last day after the first, at most 5 years later.")
        row.calendar_from, row.calendar_to = first, last
        row.calendar_zone = zone
        row.calendar_token = row.calendar_token or secrets.token_urlsafe(32)
        row.save()
    elif request.method == "DELETE" and row.calendar_token:
        row.calendar_token = None
        row.save()
    return JsonResponse({
        "path": f"/api/calendar/{row.calendar_token}/" if row.calendar_token else None,
        "from": row.calendar_from,
        "to": row.calendar_to,
    })


@api("GET", "HEAD", public=True)
def calendar_feed(request, token):
    """The events in the chosen range as iCalendar. Google can't log in, so knowing the token is the permission."""
    row = get_object_or_404(Profile.objects.select_related("user"), calendar_token=token)
    return HttpResponse(calendar_text(row.user.events.order_by("pk"), row.calendar_zone, row.calendar_from, row.calendar_to),
                        content_type="text/calendar; charset=utf-8")


# Moods


def day_json(day):
    return {"mood": day.mood, "tags": day.tags, "note": day.note}


def all_days(user):
    return JsonResponse({"days": {day.date.isoformat(): day_json(day) for day in user.days.order_by("date")}})


@api("GET", "POST", "PUT")
def days(request):
    """GET everything. POST merges days in; PUT replaces everything."""
    if request.method == "GET":
        return all_days(request.user)
    raw = request.json.get("days")
    if not isinstance(raw, dict) or len(raw) > MAX_DAYS:
        raise ApiError(f"Send up to {MAX_DAYS} days.")
    try:
        rows = [Day(user=request.user, date=datetime.date.fromisoformat(key), **clean_day(value))
                for key, value in raw.items()]
    except ValueError as error:
        raise ApiError(str(error))
    if len({row.date for row in rows}) != len(rows):
        raise ApiError("A date appears twice.")
    with transaction.atomic():
        if request.method == "PUT":
            request.user.days.all().delete()
        Day.objects.bulk_create(rows, batch_size=1000, update_conflicts=True, unique_fields=["user", "date"],
                                update_fields=["mood", "tags", "note", "updated_at"])
    return all_days(request.user)


@api("PUT", "DELETE")
def day(request, date):
    """Change one day. `base` is the entry the edit started from; a mismatch means someone else changed it."""
    body = request.json if isinstance(request.json, dict) else {}
    with transaction.atomic():
        # Lock the user, not the day: the day may not exist yet.
        get_user_model().objects.select_for_update().get(pk=request.user.pk)
        current = request.user.days.filter(date=date).first()
        if body.get("base") != (day_json(current) if current else None):
            raise ApiError("This day was changed somewhere else. Copy your note, then reload.", 409)
        if request.method == "DELETE":
            if current:
                current.delete()
            return HttpResponse(status=204)
        try:
            fields = clean_day(body.get("entry"))
        except ValueError as error:
            raise ApiError(str(error))
        saved, _ = Day.objects.update_or_create(user=request.user, date=date, defaults=fields)
    return JsonResponse(day_json(saved))


# Diary


@api("GET", "PUT")
def diary(request, date):
    """Read or write one day's diary, as the editor's HTML. `base` is the text the edit started from; empty text deletes the entry."""
    if request.method == "GET":
        entry = request.user.diary.filter(date=date).first()
        return JsonResponse({"text": entry.text if entry else ""})
    text = request.json.get("text")
    if not isinstance(text, str) or len(text) > MAX_DIARY or "\x00" in text:
        raise ApiError("This diary entry is too long.")
    with transaction.atomic():
        get_user_model().objects.select_for_update().get(pk=request.user.pk)
        entry = request.user.diary.filter(date=date).first()
        if request.json.get("base") != (entry.text if entry else ""):
            raise ApiError("This diary was changed somewhere else. Copy your text, then reload.", 409)
        if text.strip():
            request.user.diary.update_or_create(date=date, defaults={"text": text})
        elif entry:
            entry.delete()
            text = ""
        else:
            text = ""
    return JsonResponse({"text": text})


# Dates with someone


def date_plan_json(plan):
    return {"person": plan.person, "description": plan.description}


@api("GET")
def date_plans(request):
    """Dates planned for days in [from, to)."""
    first, last = parse_date(request.GET.get("from"), "from"), parse_date(request.GET.get("to"), "to")
    found = request.user.date_plans.filter(date__gte=first, date__lt=last)
    return JsonResponse({"dates": {plan.date.isoformat(): date_plan_json(plan) for plan in found}})


@api("PUT", "DELETE")
def date_plan(request, date):
    plan = request.user.date_plans.filter(date=date).first()
    if request.method == "DELETE":
        if plan:
            plan.delete()
        return HttpResponse(status=204)
    form = DatePlanForm(request.json, instance=plan or DatePlan(user=request.user, date=date))
    if not form.is_valid():
        raise ApiError(next(iter(form.errors.values()))[0])
    return JsonResponse(date_plan_json(form.save()))


# Events


def stamp(value):
    return value.strftime("%Y-%m-%dT%H:%M")


def event_json(event, start):
    return {
        "id": event.id,
        "title": event.title,
        "description": event.description,
        "location": event.location,
        "kind": event.kind,
        "part_of_date": event.part_of_date,
        "done": start.date() in event.done_dates,
        "starts_at": stamp(start),
        "ends_at": stamp(start + (event.ends_at - event.starts_at)),
        "repeat": event.repeat,
        "repeat_until": event.repeat_until.isoformat() if event.repeat_until else None,
        "occurrence": start.date().isoformat(),
    }


def parse_date(value, name):
    try:
        return datetime.date.fromisoformat(value or "")
    except ValueError:
        raise ApiError(f"`{name}` must be a date like 2026-12-31.")


def valid_event(body, instance):
    form = EventForm(body, instance=instance)
    if not form.is_valid():
        raise ApiError(next(iter(form.errors.values()))[0])
    return form.save(commit=False)


@api("GET", "POST")
def events(request):
    """GET occurrences overlapping [from, to). POST creates an event."""
    if request.method == "POST":
        created = valid_event(request.json, Event(user=request.user))
        created.save()
        return JsonResponse(event_json(created, created.starts_at), status=201)
    first, last = parse_date(request.GET.get("from"), "from"), parse_date(request.GET.get("to"), "to")
    if not datetime.timedelta(0) < last - first <= MAX_RANGE or first.year < 1970 or last.year > 2101:
        raise ApiError("Ask for between 1 and 62 days.")
    start = datetime.datetime.combine(first, datetime.time.min)
    end = datetime.datetime.combine(last, datetime.time.min)
    rows = request.user.events.filter(starts_at__lt=end)
    rows = rows.filter(repeat="", ends_at__gt=start) | rows.exclude(repeat="")
    found = [event_json(row, begins) for row in rows for begins in row.occurrences(start, end)]
    found.sort(key=lambda item: (item["starts_at"], item["id"]))
    return JsonResponse({"events": found})


@api("PUT", "DELETE")
def event(request, event_id):
    """Change or delete an event.

    `occurrence` is the date of the occurrence being edited. With `scope=this`
    only that one changes; otherwise the whole series does.
    """
    only_this = request.GET.get("scope") == "this"
    with transaction.atomic():
        row = get_object_or_404(request.user.events.select_for_update(), pk=event_id)
        if not row.repeat:
            if request.method == "DELETE":
                row.delete()
                return HttpResponse(status=204)
            was_done = row.starts_at.date() in row.done_dates
            row = valid_event(request.json, row)
            row.done_dates = [row.starts_at.date()] if was_done else []
            row.save()
            return JsonResponse(event_json(row, row.starts_at))

        date = parse_date(request.GET.get("occurrence"), "occurrence")
        if not row.occurs_on(date):
            raise ApiError("That occurrence no longer exists. Reload the page.", 409)

        if request.method == "DELETE" and not only_this:
            row.delete()
            return HttpResponse(status=204)

        was_done = date in row.done_dates
        if only_this:
            single = None
            if request.method == "PUT":
                body = {**request.json, "repeat": "", "repeat_until": None}
                single = valid_event(body, Event(user=request.user))
                single.done_dates = [single.starts_at.date()] if was_done else []
                single.save()
            row.skipped_dates = [*row.skipped_dates, date]
            row.done_dates = [day for day in row.done_dates if day != date]
            row.save(update_fields=["skipped_dates", "done_dates", "updated_at"])
            return JsonResponse(event_json(single, single.starts_at)) if single else HttpResponse(status=204)

        # The form shows this occurrence's times. Apply the same shift to the
        # series start, so earlier occurrences stay in the series.
        first = row.starts_at.date()
        old_repeat = row.repeat
        skipped, done = row.skipped_dates, row.done_dates
        row = valid_event(request.json, row)
        length = row.ends_at - row.starts_at
        shift = row.starts_at.date() - date
        if row.repeat:  # A series that stops repeating stays on the date being edited.
            row.starts_at = datetime.datetime.combine(first + shift, row.starts_at.time())
            row.ends_at = row.starts_at + length
        # These dates only make sense for the pattern they were made in.
        same = row.repeat == old_repeat
        row.skipped_dates = [day + shift for day in skipped] if same else []
        row.done_dates = [day + shift for day in done if same or day == date]
        row.save()
    return JsonResponse(event_json(row, row.starts_at))


@api("PUT")
def event_done(request, event_id):
    """Mark one occurrence as done or not done."""
    done = request.json.get("done")
    if not isinstance(done, bool):
        raise ApiError("`done` must be true or false.")
    date = parse_date(request.GET.get("occurrence"), "occurrence")
    with transaction.atomic():
        row = get_object_or_404(request.user.events.select_for_update(), pk=event_id)
        if not row.occurs_on(date):
            raise ApiError("That event no longer exists. Reload the page.", 409)
        row.done_dates = [day for day in row.done_dates if day != date] + ([date] if done else [])
        row.save(update_fields=["done_dates", "updated_at"])
    return JsonResponse(event_json(row, datetime.datetime.combine(date, row.starts_at.time())))


@api("GET")
def hours(request):
    """Minutes of done events per day and kind, for days in [from, to)."""
    first, last = parse_date(request.GET.get("from"), "from"), parse_date(request.GET.get("to"), "to")
    if not datetime.timedelta(0) < last - first <= datetime.timedelta(days=366):
        raise ApiError("Ask for between 1 and 366 days.")
    totals = {}
    for row in request.user.events.exclude(done_dates=[]):
        for date in row.done_dates:
            begins = datetime.datetime.combine(date, row.starts_at.time())
            ends = begins + (row.ends_at - row.starts_at)
            while begins < ends:  # Split events that cross midnight.
                midnight = datetime.datetime.combine(begins.date() + datetime.timedelta(days=1), datetime.time.min)
                until = min(ends, midnight)
                if first <= begins.date() < last:
                    day = totals.setdefault(begins.date().isoformat(), {"serious": 0, "fun": 0})
                    day[row.kind] += int((until - begins).total_seconds() // 60)
                begins = until
    return JsonResponse({"hours": totals})
