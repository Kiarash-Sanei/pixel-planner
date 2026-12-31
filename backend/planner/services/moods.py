import datetime

from django.db import transaction

from ..forms import clean_day
from ..models import Day
from .problem import Problem, lock

MAX_DAYS = 10000


def day_json(day):
    return {"mood": day.mood, "tags": day.tags, "note": day.note}


def all_days(user):
    return {day.date.isoformat(): day_json(day) for day in user.days.order_by("date")}


def save_days(user, raw, replace=False):
    """Write many days at once. `replace` removes every other day."""
    if not isinstance(raw, dict) or len(raw) > MAX_DAYS:
        raise Problem(f"Send up to {MAX_DAYS} days.")
    try:
        rows = [Day(user=user, date=datetime.date.fromisoformat(key), **clean_day(value)) for key, value in raw.items()]
    except ValueError as error:
        raise Problem(str(error))
    if len({row.date for row in rows}) != len(rows):
        raise Problem("A date appears twice.")
    with transaction.atomic():
        if replace:
            user.days.all().delete()
        Day.objects.bulk_create(rows, batch_size=1000, update_conflicts=True, unique_fields=["user", "date"],
                                update_fields=["mood", "tags", "note", "updated_at"])


def change_day(user, date, base, entry):
    """Save one day, or remove it when `entry` is None. `base` is the entry the edit started from."""
    with transaction.atomic():
        lock(user)
        current = user.days.filter(date=date).first()
        if base != (day_json(current) if current else None):
            raise Problem("This day was changed somewhere else. Copy your note, then reload.", 409)
        if entry is None:
            if current:
                current.delete()
            return None
        try:
            fields = clean_day(entry)
        except ValueError as error:
            raise Problem(str(error))
        return day_json(Day.objects.update_or_create(user=user, date=date, defaults=fields)[0])
