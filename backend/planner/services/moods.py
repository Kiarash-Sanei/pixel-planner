import datetime
import secrets

from django.db import transaction

from ..forms import clean_day
from ..models import ClearedDay, Day
from .clock import latest_today
from .problem import Problem, lock

MAX_DAYS = 10000
RESTORABLE = datetime.timedelta(days=30)
PRESET_TAGS = {"work": "Work", "rest": "Rest", "move": "Exercise", "focus": "Focus", "friends": "Friends",
               "family": "Family", "sleep": "Sleep", "outside": "Outdoors"}


def tag_name(tag):
    return PRESET_TAGS.get(tag, tag)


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


@transaction.atomic
def edit_day(user, date, changes):
    """Change only some of a day's fields, or remove it with None. Returns the entry before and after."""
    lock(user)
    current = user.days.filter(date=date).first()
    before = day_json(current) if current else None
    if changes is not None:
        if not before and "mood" not in changes:
            raise Problem("Choose a `mood` too: this day has none yet.")
        changes = {**(before or {}), **changes}
    return before, change_day(user, date, before, changes)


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
        if date > latest_today():
            raise Problem("You can't log a mood for a day that hasn't come yet.")
        try:
            fields = clean_day(entry)
        except ValueError as error:
            raise Problem(str(error))
        return day_json(Day.objects.update_or_create(user=user, date=date, defaults=fields)[0])


@transaction.atomic
def clear(user):
    """Remove every mood, keeping a copy. Returns the code that brings them back, and how many there were."""
    lock(user)
    ClearedDay.objects.filter(cleared_at__lt=datetime.datetime.now() - RESTORABLE).delete()
    code = secrets.token_urlsafe(12)
    rows = [ClearedDay(user=user, restore_code=code, date=day.date, **day_json(day)) for day in user.days.all()]
    ClearedDay.objects.bulk_create(rows, batch_size=1000)
    user.days.all().delete()
    return code, len(rows)


@transaction.atomic
def restore(user, code):
    """Bring cleared moods back. Days logged since then keep their new mood."""
    lock(user)
    found = user.cleared_days.filter(restore_code=code, cleared_at__gte=datetime.datetime.now() - RESTORABLE)
    rows = [Day(user=user, date=day.date, **day_json(day)) for day in found]
    if not rows:
        raise Problem("That restore code is wrong or older than 30 days.", 404)
    before = user.days.count()
    Day.objects.bulk_create(rows, batch_size=1000, ignore_conflicts=True)
    found.delete()
    return user.days.count() - before
