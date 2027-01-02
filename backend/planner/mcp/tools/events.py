import datetime

from ...forms import WEEKDAYS
from ...services import events
from ...services.problem import Problem
from ..registry import choice, date, number, text, time, tool, yes_no
from ..shapes import VERSION, event_facts, versions

FIELDS = {
    "title": text("The title.", maxLength=200),
    "kind": choice("Serious things like work, or fun ones.", "serious", "fun"),
    "starts_at": time("When it starts."),
    "ends_at": time("When it ends. For midnight, use 00:00 of the next day."),
    "location": text("Where. Empty removes it.", maxLength=200),
    "description": text("Details. Empty removes them.", maxLength=4000),
    "repeat": choice("How often it repeats. `none` stops repeating.", "none", "daily", "weekly", "monthly", "yearly"),
    "every": number("2 repeats every other day, week, month or year. Default: 1.", minimum=1, maximum=99),
    "weekdays": {"type": "array", "items": {"enum": WEEKDAYS}, "uniqueItems": True,
                 "description": "For weekly repeats: every weekday it is on, including the one it starts on. Empty means only that one."},
    "task": {"type": ["integer", "null"], "description": "The `id` of the task this time is for. null removes the link."},
    "repeat_until": {**date("Last day a repeat may start on."), "type": ["string", "null"]},
    "part_of_date": yes_no("Whether it belongs to the day's date plan. Needs the Private permission."),
}
EVENT = number("The event's `id`.")
OCCURRENCE = date("Which time of a repeating event you mean: its `occurrence`.")
SCOPE = choice("For repeating events only, and then required: `this` occurrence, or `all` of the series.", "this", "all")


def read_fields(agent, fields):
    if "part_of_date" in fields and not agent.can("private"):
        raise Problem("`part_of_date` needs the Private permission.")
    read = dict(fields)
    if "repeat" in read:
        read["repeat"] = read["repeat"].replace("none", "")
    if "weekdays" in read:
        read["weekdays"] = [WEEKDAYS.index(day) for day in read["weekdays"]]
    return read


def read_target(event, occurrence, scope):
    """The occurrence, and whether only that one is meant. A series is never changed by accident."""
    if not event.repeat:
        return event.starts_at.date(), False
    if not occurrence or not scope:
        raise Problem("This event repeats. Send its `occurrence`, and `scope`: `this` for only that one, or `all` for the whole series.")
    events.occurrence_of(event, occurrence)
    return occurrence, scope == "this"


def shown(agent, event_id, start=None):
    row = events.found(agent.user, event_id)
    return event_facts(agent, events.event_json(row, start or row.starts_at), versions(agent.user, [row.pk]))


@tool("Create an event", "write", ["title", "starts_at"], **FIELDS)
def create_event(agent, starts_at, ends_at=None, **fields):
    """Add an event to the plan. It lasts an hour unless `ends_at` says otherwise, and is serious unless `kind` says fun."""
    if not ends_at:
        ends_at = events.stamp(datetime.datetime.fromisoformat(starts_at) + datetime.timedelta(hours=1))
    made = events.create(agent.user, {"kind": "serious", **read_fields(agent, fields), "starts_at": starts_at, "ends_at": ends_at})
    return shown(agent, made["id"])


@tool("Change an event", "write", ["event_id", "version"], event_id=EVENT, version=VERSION, occurrence=OCCURRENCE, scope=SCOPE, **FIELDS)
def update_event(agent, event_id, version, occurrence=None, scope=None, **fields):
    """Move, resize, rename or otherwise change an event. Anything left out keeps its value, and a new start alone moves
    the event without changing its length. With `scope` `this`, that occurrence becomes an event of its own with a new `id`.
    Returns the event before and after."""
    event = events.found(agent.user, event_id)
    day, only_this = read_target(event, occurrence, scope)
    if not fields:
        raise Problem("Say what to change.")
    if only_this and {"repeat", "repeat_until", "every", "weekdays"} & set(fields):
        raise Problem("To change how it repeats, use `scope`: `all`.")
    before = shown(agent, event_id, datetime.datetime.combine(day, event.starts_at.time()))
    changed = events.edit(agent.user, event_id, read_fields(agent, fields), day if event.repeat else None, only_this, version)
    return {"before": before, "after": shown(agent, changed["id"])}


@tool("Delete an event", "delete", ["event_id"], event_id=EVENT, occurrence=OCCURRENCE, scope=SCOPE)
def delete_event(agent, event_id, occurrence=None, scope=None):
    """Delete an event, one occurrence of a repeating event, or the whole series. Returns what was removed;
    create_event can bring it back with a new `id`."""
    event = events.found(agent.user, event_id)
    day, only_this = read_target(event, occurrence, scope)
    start = datetime.datetime.combine(day, event.starts_at.time()) if only_this else None
    removed = shown(agent, event_id, start)
    if event.repeat and not only_this:
        removed["skipped_dates"] = [skipped.isoformat() for skipped in event.skipped_dates]
        removed["done_dates"] = [done.isoformat() for done in event.done_dates]
    events.remove(agent.user, event_id, day if event.repeat else None, only_this)
    return {"removed": removed}


@tool("Mark an event as done", "write", ["event_id", "done"], event_id=EVENT, occurrence=OCCURRENCE,
      done=yes_no("true for done, false for not done."))
def set_event_done(agent, event_id, done, occurrence=None):
    """Mark an event, or one occurrence of a repeating event, as done or not done. Done events count toward the hours."""
    event = events.found(agent.user, event_id)
    if event.repeat and not occurrence:
        raise Problem("This event repeats. Send the `occurrence` that was done.")
    day = occurrence if event.repeat else event.starts_at.date()
    events.set_done(agent.user, event_id, day, done)
    return shown(agent, event_id, datetime.datetime.combine(day, event.starts_at.time()))
