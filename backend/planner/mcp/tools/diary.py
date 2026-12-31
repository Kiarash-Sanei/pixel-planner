from ...services import diary, richtext
from ...services.problem import Problem
from ..registry import choice, date, text, tool
from ..shapes import span, without_empty

PAGE = 60_000  # Characters.


@tool("Read the diary", "private", date=date("One day."), **{"from": date("First day of a range."), "to": date("Last day of a range, included.")},
      format=choice("Default: markdown.", "markdown", "html"))
def get_diary(agent, date=None, first=None, last=None, format="markdown"):
    """What the user wrote about a day, or about every day in a range. Send either `date` or both `from` and `to`."""
    if date and not (first or last):
        first = last = date
    elif date or not (first and last):
        raise Problem("Send either `date`, or both `from` and `to`.")
    first, last = span(first, last)
    entries, size, next_day = [], 0, None
    for entry in agent.user.diary.filter(date__gte=first, date__lt=last).order_by("date"):
        shown = entry.text if format == "html" else richtext.to_markdown(entry.text)
        if entries and size + len(shown) > PAGE:
            next_day = entry.date.isoformat()
            break
        size += len(shown)
        entries.append({"date": entry.date.isoformat(), "text": shown})
    return without_empty({"entries": entries, "continue_from": next_day})


@tool("Write in the diary", "private write", ["date", "text"], date=date("The day."), text=text("What to write. Emoji are fine."),
      format=choice("How the text is written. Default: markdown. Underline is <u>text</u>.", *richtext.FORMATS),
      mode=choice("`append` adds to the end of the day, which is the default. `replace` rewrites the whole day.", "append", "replace"))
def write_diary(agent, date, text, format="markdown", mode="append"):
    """Write about a day. Headings, bold, italic, underline, strikethrough, lists and quotes are kept; other formatting
    is dropped. Returns the day's text before and after, as HTML. To undo, write `before` back with mode `replace` and format `html`."""
    added = richtext.to_html(text, format)
    if not richtext.to_plain(added):
        raise Problem("There is nothing to write. To empty a day, use delete_diary.")
    before = diary.lock_and_read(agent.user, date)
    after = diary.write(agent.user, date, added if mode == "replace" else before + added, before)
    return {"date": date.isoformat(), "before": before, "after": after}


@tool("Delete a diary entry", "private delete", ["date"], date=date("The day."))
def delete_diary(agent, date):
    """Empty a day's diary. Returns the removed text as HTML; write_diary can bring it back."""
    before = diary.lock_and_read(agent.user, date)
    if not before:
        raise Problem(f"{date} has no diary text.", 404)
    diary.write(agent.user, date, "", before)
    return {"date": date.isoformat(), "removed": before}
