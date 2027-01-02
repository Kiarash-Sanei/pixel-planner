"""A week in numbers, next to the week before it, and what the user wrote about it."""

import datetime
import zoneinfo

from django.db import transaction

from ..models import Reflection
from . import books, clock, events, habits, stats
from .problem import Problem, lock

DAY = datetime.timedelta(days=1)
WEEK = datetime.timedelta(days=7)
MAX_LENGTH = 4000


def monday(date):
    return date - datetime.timedelta(days=date.weekday())


def finished_tasks(user, first, last):
    """Tasks done on the user's days in [first, last). Their times are stored in UTC."""
    zone = zoneinfo.ZoneInfo(clock.zone_of(user))
    start, end = (events.midnight(day).replace(tzinfo=zone).astimezone(datetime.UTC).replace(tzinfo=None) for day in (first, last))
    return list(user.tasks.filter(done_at__gte=start, done_at__lt=end).order_by("done_at").values_list("name", flat=True))


def numbers(user, first, known=None):
    """What happened in the week that starts on `first`. `known` are all books and habits, if already read."""
    last = first + WEEK
    all_books, all_habits = known or (books.all_json(user), habits.all_json(user))
    found, slept = stats.moods_between(user, first, last), stats.sleep_between(user, first, last)
    week = {(first + DAY * number).isoformat() for number in range(7)}
    planned = sum(
        minutes for event, begins in events.occurrences(user, events.midnight(first), events.midnight(last))
        for date, minutes in events.pieces(begins, begins + (event.ends_at - event.starts_at)) if first <= date < last)
    return {
        "moods_logged": found["logged"], "average_mood": found["average"], "top_tag": found["top_tag"],
        "hours_done": stats.total_hours(user, first, last), "hours_planned": stats.in_hours(planned),
        "average_sleep_hours": slept["average"], "nights_with_sleep": slept["nights"],
        "tasks_done": finished_tasks(user, first, last),
        "pages_read": sum(day["read"] for book in all_books for day in book["days"] if day["date"] in week),
        "habits": [{"name": habit["name"], "days": len(week & set(habit["days"]))} for habit in all_habits],
    }


def review(user, date, private=True):
    """The week `date` is in, from Monday to Sunday."""
    first = monday(date)
    known = books.all_json(user), habits.all_json(user)
    found = {"from": first.isoformat(), "to": (first + DAY * 6).isoformat(),
             "this_week": numbers(user, first, known), "week_before": numbers(user, first - WEEK, known)}
    if private:
        found["reflection"] = reflection(user, first)
    return found


def reflection(user, week):
    row = user.reflections.filter(week=monday(week)).first()
    return row.text if row else ""


def write(user, date, text, base):
    """Save what the user wrote about a week. `base` is the text the edit started from; empty text deletes."""
    if not isinstance(text, str) or len(text) > MAX_LENGTH or "\x00" in text:
        raise Problem(f"A reflection can have up to {MAX_LENGTH} characters.")
    week, text = monday(date), text.strip()
    with transaction.atomic():
        lock(user)
        if base != reflection(user, week):
            raise Problem("This reflection was changed somewhere else. Copy your text, then reload.", 409)
        if text:
            Reflection.objects.update_or_create(user=user, week=week, defaults={"text": text})
        else:
            user.reflections.filter(week=week).delete()
    return text
