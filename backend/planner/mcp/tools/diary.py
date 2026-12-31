from ...services import richtext
from ...services.problem import Problem
from ..registry import choice, date, tool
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
