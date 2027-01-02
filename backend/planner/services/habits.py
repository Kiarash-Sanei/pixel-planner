"""Things to do every day, and the days they were done."""

import datetime

from django.db import transaction
from django.shortcuts import get_object_or_404

from ..forms import HabitForm
from ..models import Habit, HabitDay
from . import clock
from .problem import Problem, check, check_version, lock

DAY = datetime.timedelta(days=1)
MOST = 50


def streaks(dates, today):
    """Days in a row up to today, which stays open until it is over, and the longest row ever."""
    done = set(dates)
    day, current = today if today in done else today - DAY, 0
    while day in done:
        current += 1
        day -= DAY
    best = length = 0
    before = None
    for date in sorted(done):
        length = length + 1 if before and date - before == DAY else 1
        best, before = max(best, length), date
    return current, best


def habit_json(habit, today=None):
    dates = sorted(row.date for row in habit.days.all())
    current, best = streaks(dates, today or clock.today(habit.user))
    return {"id": habit.pk, "name": habit.name, "streak": current, "best": best, "days": [date.isoformat() for date in dates]}


def all_habits(user):
    """Oldest first, so they keep their place."""
    return list(user.habits.prefetch_related("days").order_by("pk"))


def all_json(user):
    today = clock.today(user)
    return [habit_json(habit, today) for habit in all_habits(user)]


def find(user, habit_id):
    return get_object_or_404(user.habits, pk=habit_id)


@transaction.atomic
def create(user, fields):
    lock(user)
    if user.habits.count() >= MOST:
        raise Problem(f"You can have up to {MOST} habits. Delete one first.")
    habit = check(HabitForm(fields, instance=Habit(user=user)))
    habit.save()
    return habit_json(habit)


@transaction.atomic
def change(user, habit_id, fields, version=None):
    lock(user)
    habit = find(user, habit_id)
    check_version(habit, version)
    habit = check(HabitForm(fields, instance=habit))
    habit.save()
    return habit_json(habit)


def remove(user, habit_id):
    find(user, habit_id).delete()


@transaction.atomic
def set_done(user, habit_id, date, done):
    """Mark a habit as done or not done on a day."""
    lock(user)
    habit = find(user, habit_id)
    if not isinstance(done, bool):
        raise Problem("`done` must be true or false.")
    if not done:
        habit.days.filter(date=date).delete()
    elif date > clock.latest_today():
        raise Problem("You can't mark a habit for a day that hasn't come yet.")
    else:
        HabitDay.objects.get_or_create(habit=habit, date=date)
    return habit_json(habit)
