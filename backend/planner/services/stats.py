"""Numbers worked out from a day or a year. The site shows the same ones; `test_stats` keeps them equal."""

import datetime
from decimal import ROUND_HALF_UP, Decimal

from . import events, sleep

DAY = datetime.timedelta(days=1)


def streak(user, today):
    """Days in a row with a mood. Today still counts as open until it is logged."""
    logged = set(user.days.filter(date__lte=today).values_list("date", flat=True))
    day = today if today in logged else today - DAY
    length = 0
    while day in logged:
        length += 1
        day -= DAY
    return length


def moods_between(user, first, last):
    """For days in [first, last): how many are logged, their average mood, the top tag and a count per mood."""
    counts = dict.fromkeys(range(1, 6), 0)
    tags = {}
    for day in user.days.filter(date__gte=first, date__lt=last).order_by("date"):
        counts[day.mood] += 1
        for tag in day.tags:
            tags[tag.lower()] = (tag, tags.get(tag.lower(), ("", 0))[1] + 1)
    logged = sum(counts.values())
    average = Decimal(sum(mood * count for mood, count in counts.items()) / logged) if logged else None
    return {
        "logged": logged,
        "average": float(average.quantize(Decimal("0.1"), ROUND_HALF_UP)) if logged else None,
        "top_tag": max(tags.values(), key=lambda item: item[1])[0] if tags else None,
        "counts": counts,
    }


def in_hours(minutes):
    """90 becomes 1.5, 100 becomes 1.7."""
    return int(minutes / 6 + 0.5) / 10


def total_hours(user, first, last):
    """Done hours per kind for days in [first, last), however long that is."""
    total = {"serious": 0, "fun": 0}
    while first < last:
        until = min(last, first + events.MAX_HOURS_RANGE)
        for day in events.hours(user, first, until).values():
            for kind, minutes in day.items():
                total[kind] += minutes
        first = until
    return {kind: in_hours(minutes) for kind, minutes in total.items()}


def sleep_between(user, first, last):
    """For days in [first, last): how many have a known night before them, and the average hours slept."""
    found = [night["minutes"] for night in sleep.between(user, first, last).values()]
    return {"nights": len(found), "average": in_hours(sum(found) / len(found)) if found else None}


def day_hours(found, date):
    """Done and planned hours on `date` per kind, from the events that touch it."""
    minutes = {kind: {"done": 0, "planned": 0} for kind in ("serious", "fun")}
    for event in found:
        begins, ends = (datetime.datetime.fromisoformat(event[name]) for name in ("starts_at", "ends_at"))
        for day, length in events.pieces(begins, ends):
            if day == date:
                minutes[event["kind"]]["planned"] += length
                minutes[event["kind"]]["done"] += length if event["done"] else 0
    return {kind: {name: in_hours(value) for name, value in both.items()} for kind, both in minutes.items()}
