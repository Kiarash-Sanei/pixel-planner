from ...services import clock, moods
from ...services.problem import Problem
from ..registry import choice, date, read_date, text, tool
from ..shapes import MOODS, mood_facts, read_mood_fields

MOOD = choice("How the day was, from worst to best: Rough, Low, Calm, Good, Great.", *MOODS)
TAGS = {"type": "array", "items": {"type": "string", "minLength": 1, "maxLength": 20}, "maxItems": 5,
        "description": "Up to 5 tags. Replaces the day's tags; an empty list removes them."}
NOTE = text("One line about the day. Empty removes it.", maxLength=140)


def not_in_future(agent, day):
    if day > clock.today(agent.user):
        raise Problem(f"{day} hasn't come yet, so it can't have a mood.")


@tool("Set a mood", "write", ["date"], date=date("The day."), mood=MOOD, tags=TAGS, note=NOTE)
def set_mood(agent, date, **fields):
    """Set a day's mood, tags or note. Anything left out keeps its value. Returns the entry before and after,
    so a change can be undone."""
    not_in_future(agent, date)
    before, after = moods.edit_day(agent.user, date, read_mood_fields(fields))
    return {"date": date.isoformat(), "before": mood_facts(before), "after": mood_facts(after)}


@tool("Delete a mood", "delete", ["date"], date=date("The day."))
def delete_mood(agent, date):
    """Remove a day's mood, tags and note. Returns what was removed; set_mood can bring it back."""
    removed, _ = moods.edit_day(agent.user, date, None)
    if not removed:
        raise Problem(f"{date} has no mood.", 404)
    return {"date": date.isoformat(), "removed": mood_facts(removed)}


@tool("Save many moods", "write", days={
    "type": "array", "minItems": 1, "maxItems": 1000, "description": "One entry per day. Each replaces what the day had.",
    "items": {"type": "object", "required": ["date", "mood"], "additionalProperties": False, "properties": {
        "date": {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$", "description": "Gregorian, like 2026-12-31."},
        "mood": MOOD, "tags": TAGS, "note": NOTE}},
}, restore_code=text("Brings back moods removed by clear_moods. Days logged since then keep their new mood."))
def save_moods(agent, days=None, restore_code=None):
    """Save the moods of many days at once, or bring back cleared moods with a restore code. Send one of the two."""
    if (days is None) == (restore_code is None):
        raise Problem("Send either `days` or `restore_code`.")
    if restore_code is not None:
        return {"restored": moods.restore(agent.user, restore_code)}
    entries = {}
    for item in days:
        day = read_date(item["date"], "gregorian")
        not_in_future(agent, day)
        if day.isoformat() in entries:
            raise Problem(f"{day} appears twice.")
        entries[day.isoformat()] = read_mood_fields({key: value for key, value in item.items() if key != "date"})
    moods.save_days(agent.user, entries)
    return {"saved": len(entries)}


@tool("Clear all moods", "delete", ["confirm"], confirm={"const": True, "description": "Must be true. Ask the user first."})
def clear_moods(agent, confirm):
    """Remove every mood, tag and note of every day. The diary, events and dates stay. Returns a restore code that
    save_moods accepts for 30 days: give it to the user."""
    code, count = moods.clear(agent.user)
    return {"cleared": count, "restore_code": code} if count else {"cleared": 0}
