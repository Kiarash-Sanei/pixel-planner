"""How things look to an agent: names instead of numbers, both calendars, and a version to send back."""

import datetime

from ..models import Event
from ..services import jalali
from ..services.problem import Problem, version_of

MOODS = ["Rough", "Low", "Calm", "Good", "Great"]
PRESET_TAGS = {"work": "Work", "rest": "Rest", "move": "Exercise", "focus": "Focus", "friends": "Friends",
               "family": "Family", "sleep": "Sleep", "outside": "Outdoors"}
TAG_KEYS = {label.lower(): key for key, label in PRESET_TAGS.items()}
DAY = datetime.timedelta(days=1)


def day_facts(date):
    return {"date": date.isoformat(), "weekday": date.strftime("%A"), "jalali": jalali.key(date)}


def tag_name(tag):
    return PRESET_TAGS.get(tag, tag)


def tag_key(tag):
    """Presets are stored by key, whatever name or capitals were used."""
    tag = tag.strip()
    return TAG_KEYS.get(tag.lower(), tag)


def mood_facts(day):
    """From `moods.day_json`, or None."""
    return day and {"mood": MOODS[day["mood"] - 1], "level": day["mood"], "tags": [tag_name(tag) for tag in day["tags"]], "note": day["note"]}


def event_facts(agent, event, versions):
    """From `events.event_json`."""
    start = datetime.date.fromisoformat(event["occurrence"])
    facts = {**event, "repeat": event["repeat"] or "none", "jalali": jalali.key(start), "version": versions.get(event["id"])}
    if not agent.can("private"):
        del facts["part_of_date"]
    return facts


def versions(user, ids):
    return {row.pk: version_of(row) for row in Event.objects.filter(user=user, pk__in=ids)}


def events_facts(agent, found):
    known = versions(agent.user, {event["id"] for event in found})
    return [event_facts(agent, event, known) for event in found]


def span(first, last):
    """An inclusive range from the agent, as the half-open one the services use."""
    if last < first:
        raise Problem("`to` must be on or after `from`.")
    return first, last + DAY


def without_empty(facts):
    return {key: value for key, value in facts.items() if value is not None}
