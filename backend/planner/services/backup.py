"""Everything the user wrote as one file, and putting such a file back."""

import base64
import datetime

from django.db import transaction
from django.utils.dateparse import parse_datetime

from ..forms import BookForm, DatePlanForm, EventForm, HabitForm, TaskForm
from ..models import Book, DatePlan, DiaryEntry, Event, Habit, HabitDay, ReadingDay, Reflection, SleepCorrection, Task
from . import account, diary, events, moods, reviews, sleep
from .problem import Problem, check, lock

APP, VERSION = "pixel", 1
BROKEN = "This file can't be restored. Nothing was changed."


def export(user):
    """Not in it: the password, connected agents and the Google Calendar link, which are about access rather than content."""
    profile = account.profile_of(user)
    return {
        "app": APP,
        "version": VERSION,
        "exported_at": datetime.datetime.now().isoformat(timespec="seconds") + "Z",
        "profile": {"name": profile.name, "nickname": profile.nickname, "main_calendar": profile.main_calendar,
                    "avatar": base64.b64encode(bytes(profile.avatar)).decode()},
        "moods": moods.all_days(user),
        "diary": {row.date.isoformat(): row.text for row in user.diary.order_by("date")},
        "dates": {row.date.isoformat(): {"person": row.person, "description": row.description} for row in user.date_plans.order_by("date")},
        "sleep": {row.date.isoformat(): row.minutes for row in user.sleep_corrections.order_by("date")},
        "reflections": {row.week.isoformat(): row.text for row in user.reflections.order_by("week")},
        "tasks": [{"id": row.pk, "name": row.name, "due": row.due and row.due.isoformat(), "done_at": row.done_at and row.done_at.isoformat(),
                   "waits_for": sorted(other.pk for other in row.waits_for.all())}
                  for row in user.tasks.prefetch_related("waits_for").order_by("pk")],
        "events": [{**events.fields_of(row, row.starts_at), "skipped_dates": [day.isoformat() for day in row.skipped_dates],
                    "done_dates": [day.isoformat() for day in row.done_dates]} for row in user.events.select_related("task").order_by("pk")],
        "books": [{"name": row.name, "pages": row.pages, "target": row.target and row.target.isoformat(),
                   "days": {day.date.isoformat(): day.page for day in sorted(row.days.all(), key=lambda day: day.date)}}
                  for row in user.books.prefetch_related("days").order_by("pk")],
        "habits": [{"name": row.name, "days": sorted(day.date.isoformat() for day in row.days.all())}
                   for row in user.habits.prefetch_related("days").order_by("pk")],
    }


def counts(data):
    """How much of everything a file holds."""
    return {name: len(data[name]) for name in ("moods", "diary", "dates", "sleep", "reflections", "tasks", "events", "books", "habits")}


def restore(user, data):
    """Replace everything with what a file holds. Either all of it works or nothing changes. Returns the counts."""
    if not isinstance(data, dict) or data.get("app") != APP:
        raise Problem("Choose a file that was exported from Pixel.")
    if data.get("version") != VERSION:
        raise Problem("This file is from another version of Pixel.")
    try:
        with transaction.atomic():
            lock(user)
            _replace(user, data)
            return counts(data)
    except Problem as problem:
        raise Problem(f"{BROKEN} {problem}", problem.status)
    except (AttributeError, KeyError, TypeError, ValueError):
        raise Problem(BROKEN)


def _date(value):
    return datetime.date.fromisoformat(value)


def _text(value, most):
    if not isinstance(value, str) or len(value) > most or "\x00" in value:
        raise ValueError
    return value


def _replace(user, data):
    for rows in (user.events, user.tasks, user.books, user.habits, user.diary, user.date_plans, user.sleep_corrections, user.reflections):
        rows.all().delete()

    account.save_names(user, {name: data["profile"][name] for name in ("name", "nickname")})
    account.set_calendar(user, data["profile"]["main_calendar"])
    account.save_avatar(user, base64.b64decode(data["profile"]["avatar"], validate=True))
    moods.save_days(user, data["moods"], replace=True)
    DiaryEntry.objects.bulk_create([DiaryEntry(user=user, date=_date(day), text=diary.clean(_text(text, diary.MAX_LENGTH)))
                                    for day, text in data["diary"].items()], batch_size=200)
    for day, fields in data["dates"].items():
        check(DatePlanForm(fields, instance=DatePlan(user=user, date=_date(day)))).save()
    for day, minutes in data["sleep"].items():
        if type(minutes) is not int or not 0 <= minutes <= sleep.MAX_MINUTES:
            raise ValueError
        SleepCorrection.objects.create(user=user, date=_date(day), minutes=minutes)
    for week, text in data["reflections"].items():
        Reflection.objects.create(user=user, week=reviews.monday(_date(week)), text=_text(text, reviews.MAX_LENGTH))

    made = _tasks(user, data["tasks"])
    for fields in data["events"]:
        event = check(EventForm({**fields, "task": made[fields["task"]].pk if fields.get("task") else None}, instance=Event(user=user)))
        event.skipped_dates = [_date(day) for day in fields["skipped_dates"]]
        event.done_dates = [_date(day) for day in fields["done_dates"]]
        event.save()

    for fields in data["books"]:
        book = check(BookForm(fields, instance=Book(user=user)))
        book.save()
        days = sorted((_date(day), page) for day, page in fields["days"].items())
        pages = [page for _, page in days]
        if any(type(page) is not int or not 1 <= page <= book.pages for page in pages) or pages != sorted(pages):
            raise ValueError
        ReadingDay.objects.bulk_create([ReadingDay(book=book, date=day, page=page) for day, page in days])
    for fields in data["habits"]:
        habit = check(HabitForm(fields, instance=Habit(user=user)))
        habit.save()
        HabitDay.objects.bulk_create([HabitDay(habit=habit, date=_date(day)) for day in set(fields["days"])])


def _tasks(user, rows):
    """Create the tasks with new IDs, each after the ones it waits for. Returns them by their old ID."""
    made, left = {}, list(rows)
    while left:
        ready = [row for row in left if set(row["waits_for"]) <= set(made)]
        if not ready:  # A circle, or a task that isn't in the file.
            raise ValueError
        for row in ready:
            done_at = row["done_at"] and parse_datetime(row["done_at"])
            if row["done_at"] and (not done_at or done_at.tzinfo):
                raise ValueError
            task = check(TaskForm(row, instance=Task(user=user, done_at=done_at)))
            task.save()
            task.waits_for.set([made[other] for other in row["waits_for"]])
            made[row["id"]] = task
        left = [row for row in left if row["id"] not in made]
    return made
