"""Hours of sleep before each day: worked out from the events, unless the user corrected them."""

import datetime

from ..models import SleepCorrection
from . import clock
from .events import MAX_HOURS_RANGE, midnight, stamp
from .problem import Problem

DAY = datetime.timedelta(days=1)
MAX_MINUTES = 24 * 60
# A longer gap means the day simply had few events, not that the user slept through it.
LONGEST_NIGHT = datetime.timedelta(hours=16)


def _from_events(user, first, last):
    """For days in [first, last): the end of the last event that began before the day, and the start of its first one."""
    if first >= last:
        return {}
    start, end = midnight(first - DAY), midnight(last)
    ended, began = {}, {}
    rows = user.events.filter(starts_at__lt=end)
    for event in rows.filter(repeat="", ends_at__gt=start) | rows.exclude(repeat=""):
        length = event.ends_at - event.starts_at
        for begins in event.occurrences(start, end):
            ends, day = begins + length, begins.date()
            began[day] = min(begins, began.get(day, begins))
            # An event that runs past midnight counts for every day it touches.
            day = max(day, first - DAY)
            while day < last and midnight(day) < ends:
                ended[day] = max(ends, ended.get(day, ends))
                day += DAY
    nights = {}
    for day, woke in began.items():
        slept = ended.get(day - DAY)
        if first <= day and slept and datetime.timedelta(0) < woke - slept <= LONGEST_NIGHT:
            nights[day] = {"minutes": int((woke - slept).total_seconds() // 60), "from": stamp(slept), "to": stamp(woke)}
    return nights


def between(user, first, last):
    """Nights before the days in [first, last), by the day the user woke up. Unknown nights are left out.

    `calculated` is what the events say, or None. Nights that haven't come yet are not worked out.
    """
    if not datetime.timedelta(0) < last - first <= MAX_HOURS_RANGE or first.year < 1970 or last.year > 2101:
        raise Problem("Ask for between 1 and 366 days.")
    calculated = _from_events(user, first, min(last, clock.today(user) + DAY))
    corrected = dict(user.sleep_corrections.filter(date__gte=first, date__lt=last).values_list("date", "minutes"))
    return {
        day.isoformat(): {
            "minutes": corrected[day] if day in corrected else calculated[day]["minutes"],
            "corrected": day in corrected,
            "calculated": calculated.get(day),
        }
        for day in sorted({*calculated, *corrected})
    }


def on(user, date):
    return between(user, date, date + DAY).get(date.isoformat())


def correct(user, date, minutes):
    """Use this length instead of the calculated one, even if the events change later."""
    if type(minutes) is not int or not 0 <= minutes <= MAX_MINUTES:
        raise Problem("Sleep must be between 0 and 24 hours.")
    if date > clock.latest_today():
        raise Problem("You can't log sleep for a day that hasn't come yet.")
    SleepCorrection.objects.update_or_create(user=user, date=date, defaults={"minutes": minutes})
    return on(user, date)


def reset(user, date):
    """Go back to what the events say."""
    user.sleep_corrections.filter(date=date).delete()
