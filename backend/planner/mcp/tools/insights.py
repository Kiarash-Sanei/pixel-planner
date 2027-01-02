"""Looking back: patterns, weeks and earlier years. Also the site's assistant and the file with everything."""

from ...services import assistant, backup, insights, memories, reviews
from ...services.problem import Problem
from ..registry import choice, date, number, text, tool, yes_no
from ..shapes import events_facts, mood_facts, tag_name

WEEK = date("Any day of the week, which runs from Monday to Sunday.")


@tool("Find patterns", "read")
def get_patterns(agent):
    """How mood compares with sleep, tags, habits and hours done in the last year, and when events get finished.
    Each group says how many days it is based on. `ready` needs 10 in each group; `clear` means they really differ.
    They only happen together: don't say that one causes the other."""
    return {"patterns": insights.find(agent.user)}


@tool("Review a week", "read", ["date"], date=WEEK)
def get_review(agent, date):
    """A week in numbers next to the week before it: moods, hours, sleep, finished tasks, pages and habits.
    With the Private permission also what the user wrote about it."""
    found = reviews.review(agent.user, date, agent.can("private"))
    for week in (found["this_week"], found["week_before"]):
        week["top_tag"] = week["top_tag"] and tag_name(week["top_tag"])
    return found


@tool("Write about a week", "private write", ["date", "text"], date=WEEK,
      text=text("What to write, as plain text. Replaces what is there; empty removes it.", maxLength=reviews.MAX_LENGTH))
def write_reflection(agent, date, text):
    """Save the user's thoughts on a week. Returns the text before and after."""
    before = reviews.reflection(agent.user, date)
    if before and not text.strip() and not agent.can("delete"):
        raise Problem("Removing a reflection needs the Delete permission.", 403)
    return {"week": reviews.monday(date).isoformat(), "before": before, "after": reviews.write(agent.user, date, text, before)}


@tool("Get this day in earlier years", "read", ["date"], date=date("The day."))
def get_earlier_years(agent, date):
    """Moods and events of the same day in earlier years, newest first. With the Private permission also the diary and the date plan."""
    found = memories.on_this_day(agent.user, date, agent.can("private"))
    return {"years": [{**memory, "mood": mood_facts(memory["mood"]), "events": events_facts(agent, memory["events"])} for memory in found]}


@tool("Get the assistant's messages", "read")
def get_assistant(agent):
    """What Pixel, the character on the site, has to say right now, and its settings. It follows fixed rules, without AI."""
    return assistant.state(agent.user)


@tool("Change the assistant", "write", **{
    "on": yes_no("Whether the character is on the site."),
    "quiet": {"type": "array", "items": {"enum": list(assistant.KINDS)}, "uniqueItems": True,
              "description": "Every kind of message it should keep to itself. Replaces the list; empty allows all."}})
def set_assistant(agent, **fields):
    """Show or hide the character on the site, or choose which kinds of messages it gives. Returns the settings before and after."""
    if not fields:
        raise Problem("Say what to change.")
    before, after = assistant.state(agent.user), assistant.change(agent.user, fields)
    return {"before": {key: before[key] for key in ("on", "quiet")}, "after": {key: after[key] for key in ("on", "quiet")}}


@tool("Dismiss a message", "write", ["key"], key=text("The message's `key`, from get_assistant.", minLength=1, maxLength=100))
def dismiss_message(agent, key):
    """Stop the assistant from showing one of its messages again. Returns the messages that are left."""
    return {"dismissed": key, "messages": assistant.dismiss(agent.user, key)["messages"]}


@tool("Get a comment", "read", ["action"], action=choice("What was just done.", *assistant.ACTIONS),
      id=number("The `id` of the event, task, book or habit it was done to."), date=date("The day it was about."))
def get_comment(agent, action, id=None, date=None):
    """What the assistant says right after something was done, with the numbers behind it."""
    if action in assistant.PRIVATE and not agent.can("private"):
        raise Problem("Comments on the diary, dates and reflections need the Private permission.", 403)
    return assistant.comment(agent.user, action, id, date)


@tool("Export everything", "read private")
def export_everything(agent):
    """All of the user's data as one object: moods, diary, dates, events, tasks, sleep, books, habits, reflections and profile.
    restore_everything can put it back. It can be very long."""
    return backup.export(agent.user)


@tool("Restore everything", "private write delete account", ["data", "confirm"],
      data={"type": "object", "description": "The whole object from export_everything."},
      confirm=yes_no("true, after the user agreed that this replaces all of their data."))
def restore_everything(agent, data, confirm):
    """Replace all of the user's data with an export. Everything that isn't in it is deleted. Ask the user first.
    Returns `before`, an export of what was there, which can undo this."""
    if not confirm:
        raise Problem("Ask the user first, then send `confirm`: true.")
    before = backup.export(agent.user)
    return {"before": before, "restored": backup.restore(agent.user, data)}
