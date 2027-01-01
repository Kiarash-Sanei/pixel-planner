from ...services import events, sleep
from ...services.problem import Problem
from ..registry import date, number, tool
from ..shapes import night_facts, span, without_empty
from .look import CURSOR, RANGE, start_at

DATE = date("The day the user woke up.")


@tool("List sleep", "read", ["from", "to"], **RANGE, cursor=CURSOR)
def list_sleep(agent, first, last, cursor=None):
    """Hours of sleep before each day in a range. `calculated` is the time between the last event of the day before and the
    first event of the day; `corrected` says the user set another length by hand. Unknown nights are left out."""
    first, last = span(first, last)
    at = start_at(first, last, cursor)
    until = min(last, at + events.MAX_HOURS_RANGE)
    nights = sleep.between(agent.user, at, until) if at < until else {}
    return without_empty({
        "nights": [{"date": key, **night_facts(night)} for key, night in nights.items()],
        "next_cursor": until.isoformat() if until < last else None,
    })


@tool("Correct sleep", "write", ["date", "minutes"], date=DATE, minutes=number("How long the user slept, in minutes.", minimum=0, maximum=sleep.MAX_MINUTES))
def set_sleep(agent, date, minutes):
    """Set how long the user slept before a day, instead of the time calculated from the events. Returns the night before and after."""
    before = sleep.on(agent.user, date)
    return {"date": date.isoformat(), "before": night_facts(before), "after": night_facts(sleep.correct(agent.user, date, minutes))}


@tool("Undo a sleep correction", "delete", ["date"], date=DATE)
def reset_sleep(agent, date):
    """Remove a correction, so the sleep before that day is calculated from the events again. Returns the night before and after;
    set_sleep can bring the correction back."""
    before = sleep.on(agent.user, date)
    if not before or not before["corrected"]:
        raise Problem(f"The sleep before {date} was not corrected.", 404)
    sleep.reset(agent.user, date)
    return {"date": date.isoformat(), "before": night_facts(before), "after": night_facts(sleep.on(agent.user, date))}
