import datetime

from django.db import transaction
from django.shortcuts import get_object_or_404

from ..forms import EventForm
from ..models import Event
from .problem import Problem, check, check_version

MAX_RANGE = datetime.timedelta(days=62)
MAX_HOURS_RANGE = datetime.timedelta(days=366)
GONE = "That occurrence no longer exists. Reload the page."


def midnight(date):
    return datetime.datetime.combine(date, datetime.time.min)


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
        "every": event.every,
        "weekdays": event.weekdays,
        "repeat_until": event.repeat_until.isoformat() if event.repeat_until else None,
        "task": event.task_id,
        "task_name": event.task.name if event.task else None,
        "task_done": bool(event.task and event.task.done_at),
        "occurrence": start.date().isoformat(),
    }


def occurrences(user, start, end):
    """Every (event, start time) that overlaps [start, end), which are times."""
    rows = user.events.select_related("task").filter(starts_at__lt=end)
    rows = rows.filter(repeat="", ends_at__gt=start) | rows.exclude(repeat="")
    return [(row, begins) for row in rows for begins in row.occurrences(start, end)]


def between(user, first, last):
    """Occurrences that overlap [first, last), in order."""
    if not datetime.timedelta(0) < last - first <= MAX_RANGE or first.year < 1970 or last.year > 2101:
        raise Problem("Ask for between 1 and 62 days.")
    found = [event_json(row, begins) for row, begins in occurrences(user, midnight(first), midnight(last))]
    return sorted(found, key=lambda item: (item["starts_at"], item["id"]))


def create(user, fields):
    event = check(EventForm(fields, instance=Event(user=user)))
    event.save()
    return event_json(event, event.starts_at)


def occurrence_of(event, date):
    if date is None:
        raise Problem("Say which `occurrence` of the series you mean, as a date like 2026-12-31.")
    if not event.occurs_on(date):
        raise Problem(GONE, 409)


def found(user, event_id):
    return get_object_or_404(user.events, pk=event_id)


def locked(user, event_id):
    return get_object_or_404(user.events.select_for_update(), pk=event_id)


def fields_of(event, start):
    """What the form shows for the occurrence that begins at `start`."""
    shown = event_json(event, start)
    return {name: shown[name] for name in EventForm.Meta.fields}


@transaction.atomic
def edit(user, event_id, changes, date=None, only_this=False, version=None):
    """Like `change`, but fields left out keep their value. A new start alone moves the event, keeping its length."""
    event = locked(user, event_id)
    check_version(event, version)
    if event.repeat:
        occurrence_of(event, date)
    start = datetime.datetime.combine(date, event.starts_at.time()) if event.repeat else event.starts_at
    fields = {**fields_of(event, start), **changes}
    if changes.get("repeat", event.repeat) != event.repeat:  # The old pattern's details don't fit a new one.
        fields = {**fields, "every": changes.get("every", 1), "weekdays": changes.get("weekdays", [])}
    if "starts_at" in changes and "ends_at" not in changes:
        try:
            fields["ends_at"] = stamp(datetime.datetime.fromisoformat(changes["starts_at"]) + (event.ends_at - event.starts_at))
        except (TypeError, ValueError):
            raise Problem("`starts_at` must be a time like 2026-12-31T09:00.")
    return change(user, event_id, fields, date, only_this)


@transaction.atomic
def change(user, event_id, fields, date=None, only_this=False):
    """Replace an event's fields. For a repeating one, `date` is the occurrence being edited."""
    event = locked(user, event_id)
    if not event.repeat:
        return _change_single(event, fields)
    occurrence_of(event, date)
    return _split_off(event, fields, date) if only_this else _change_series(event, fields, date)


def _change_single(event, fields):
    was_done = event.starts_at.date() in event.done_dates
    event = check(EventForm(fields, instance=event))
    event.done_dates = [event.starts_at.date()] if was_done else []
    event.save()
    return event_json(event, event.starts_at)


def _split_off(series, fields, date):
    """The occurrence becomes an event of its own, and the series skips that date."""
    single = check(EventForm({**fields, "repeat": "", "repeat_until": None}, instance=Event(user=series.user)))
    single.done_dates = [single.starts_at.date()] if date in series.done_dates else []
    single.save()
    _skip(series, date)
    return event_json(single, single.starts_at)


def _skip(series, date):
    series.skipped_dates = [*series.skipped_dates, date]
    series.done_dates = [day for day in series.done_dates if day != date]
    series.save(update_fields=["skipped_dates", "done_dates", "updated_at"])


def _change_series(event, fields, date):
    """The fields hold one occurrence's times. Apply the same shift to the series start, so earlier ones stay in it."""
    first, old_repeat = event.starts_at.date(), event.repeat
    skipped, done = event.skipped_dates, event.done_dates
    event = check(EventForm(_move_weekdays(event, fields, date), instance=event))
    length = event.ends_at - event.starts_at
    shift = event.starts_at.date() - date
    if event.repeat:  # A series that stops repeating stays on the date being edited.
        start = first + shift
        monday = start - datetime.timedelta(days=start.weekday())
        # Its first weekday may be gone. Then it starts on the next one that is left.
        while event.weekdays and (start.weekday() not in event.weekdays or (start - monday).days // 7 % event.every):
            start += datetime.timedelta(days=1)
        event.starts_at = datetime.datetime.combine(start, event.starts_at.time())
        event.ends_at = event.starts_at + length
    # These dates only make sense for the pattern they were made in.
    same = event.repeat == old_repeat
    event.skipped_dates = [day + shift for day in skipped] if same else []
    event.done_dates = [day + shift for day in done if same or day == date]
    event.save()
    return event_json(event, event.starts_at)


def _move_weekdays(event, fields, date):
    """Moving a Monday and Wednesday series one day later makes it Tuesday and Thursday, unless new weekdays were chosen."""
    try:
        shift = (datetime.datetime.fromisoformat(fields["starts_at"]).date() - date).days
        chosen = sorted(set(fields.get("weekdays", event.weekdays)))
    except (KeyError, TypeError, ValueError):
        return fields  # The form says what is wrong.
    if not event.weekdays or chosen != event.weekdays:
        return fields
    return {**fields, "weekdays": [(day + shift) % 7 for day in event.weekdays]}


@transaction.atomic
def remove(user, event_id, date=None, only_this=False):
    """Delete an event, a whole series, or only the occurrence on `date`."""
    event = locked(user, event_id)
    if event.repeat:
        occurrence_of(event, date)
    if event.repeat and only_this:
        _skip(event, date)
    else:
        event.delete()


@transaction.atomic
def set_done(user, event_id, date, done):
    event = locked(user, event_id)
    occurrence_of(event, date)
    event.done_dates = [day for day in event.done_dates if day != date] + ([date] if done else [])
    event.save(update_fields=["done_dates", "updated_at"])
    return event_json(event, datetime.datetime.combine(date, event.starts_at.time()))


def pieces(begins, ends):
    """Split a span at every midnight: (date, minutes)."""
    while begins < ends:
        until = min(ends, midnight(begins.date() + datetime.timedelta(days=1)))
        yield begins.date(), int((until - begins).total_seconds() // 60)
        begins = until


def hours(user, first, last):
    """Minutes of done events per day and kind, for days in [first, last)."""
    if not datetime.timedelta(0) < last - first <= MAX_HOURS_RANGE:
        raise Problem("Ask for between 1 and 366 days.")
    totals = {}
    for event in user.events.exclude(done_dates=[]):
        for done in event.done_dates:
            begins = datetime.datetime.combine(done, event.starts_at.time())
            for date, minutes in pieces(begins, begins + (event.ends_at - event.starts_at)):
                if first <= date < last:
                    totals.setdefault(date.isoformat(), {"serious": 0, "fun": 0})[event.kind] += minutes
    return totals
