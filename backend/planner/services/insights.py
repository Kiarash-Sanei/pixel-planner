"""What tends to go together in the last year. It counts and compares; it never says that one thing causes another."""

import datetime

from . import clock, events, habits, sleep, stats
from .moods import tag_name

DAY = datetime.timedelta(days=1)
PERIOD = datetime.timedelta(days=365)
ENOUGH = 10  # Days or events in each group, before they are compared.
CLEAR_MOOD = 0.5  # On the scale of 1 to 5.
CLEAR_SHARE = 20  # Percentage points.
LONG_NIGHT = 7 * 60
LOTS = {"serious": 4 * 60, "fun": 2 * 60}
EVIDENCE = 31


def _compare(key, title, unit, groups, clear):
    """Two or more groups of (date, value). `ready` says whether each has enough, `clear` whether they really differ."""
    shown = [{
        "name": name, "count": len(rows), "value": round(sum(value for _, value in rows) / len(rows), 1) if rows else None,
        "days": sorted({date.isoformat() for date, _ in rows}, reverse=True)[:EVIDENCE],
    } for name, rows in groups]
    ready = all(group["count"] >= ENOUGH for group in shown)
    averages = [sum(value for _, value in rows) / len(rows) for _, rows in groups if rows]
    return {"key": key, "title": title, "unit": unit, "ready": ready, "groups": shown,
            "clear": ready and max(averages) - min(averages) >= clear}


def find(user):
    """Comparisons over the last year, the clear ones first. Tags and habits only once there is enough to compare."""
    today = clock.today(user)
    first, last = today - PERIOD, today + DAY
    days = {day.date: day for day in user.days.filter(date__gte=first, date__lt=last)}
    moods = {date: day.mood for date, day in days.items()}

    def split(key, title, name, other, chosen, among=None):
        rows = [(date, mood) for date, mood in moods.items() if among is None or date in among]
        return _compare(key, title, "mood", [(name, [row for row in rows if row[0] in chosen]),
                                             (other, [row for row in rows if row[0] not in chosen])], CLEAR_MOOD)

    nights = {datetime.date.fromisoformat(key): night["minutes"] for key, night in sleep.between(user, first, last).items()}
    found = [split("sleep", "Mood and sleep", "7 hours or more", "Less than 7 hours",
                   {date for date, minutes in nights.items() if minutes >= LONG_NIGHT}, nights)]

    done = {datetime.date.fromisoformat(key): value for key, value in events.hours(user, first, last).items()}
    for kind, least in LOTS.items():
        found.append(split(kind, f"Mood and {kind} hours", f"{stats.in_hours(least):g} or more {kind} hours done", "Fewer",
                           {date for date, value in done.items() if value[kind] >= least}))

    tags = {}
    for date, day in days.items():
        for tag in day.tags:
            tags.setdefault(tag.lower(), (tag, set()))[1].add(date)
    for key, (tag, dates) in sorted(tags.items()):
        found.append(split(f"tag-{key}", f"Mood and “{tag_name(tag)}”", "Days with this tag", "Other days", dates))
    for habit in habits.all_habits(user):
        dates = {row.date for row in habit.days.all()}
        if dates:
            since = {date for date in moods if date >= min(dates)}
            found.append(split(f"habit-{habit.pk}", f"Mood and “{habit.name}”", "Days you did it", "Days you didn't", dates, since))

    parts = {"Before noon": [], "Noon to 18:00": [], "After 18:00": []}
    for event, begins in events.occurrences(user, events.midnight(first), events.midnight(today)):
        if begins.date() >= first:
            part = "Before noon" if begins.hour < 12 else "Noon to 18:00" if begins.hour < 18 else "After 18:00"
            parts[part].append((begins.date(), 100 if begins.date() in event.done_dates else 0))
    found.append(_compare("finishing", "Events you finish", "percent", list(parts.items()), CLEAR_SHARE))

    always = {"sleep", "serious", "fun", "finishing"}
    return sorted((item for item in found if item["ready"] or item["key"] in always), key=lambda item: (not item["clear"], not item["ready"]))


def sentence(item):
    """A clear comparison in words."""
    groups = sorted(item["groups"], key=lambda group: -group["value"])
    best, worst = groups[0], groups[-1]
    if item["unit"] == "percent":
        return f"{best['name']} you finish {best['value']:g}% of your events, {worst['name'].lower()} {worst['value']:g}%."
    first, second = item["groups"]
    return f"{item['title']}: your mood averages {first['value']:g} on “{first['name'].lower()}” and {second['value']:g} on “{second['name'].lower()}”."
