from ...services import dates, events, jalali
from ...services.problem import Problem, version_of
from ..registry import date, text, tool
from ..shapes import DAY, VERSION, events_facts, span


def plan_facts(agent, plan):
    found = [event for event in events.between(agent.user, plan.date, plan.date + DAY) if event["part_of_date"]]
    return {"date": plan.date.isoformat(), "jalali": jalali.key(plan.date), **dates.plan_json(plan),
            "version": version_of(plan), "events": events_facts(agent, found)}


@tool("List dates", "private", ["from", "to"], **{"from": date("First day."), "to": date("Last day, included.")})
def list_date_plans(agent, first, last):
    """Days in a range that are dates: who with, what about, and the events that belong to each. Up to 100."""
    first, last = span(first, last)
    rows = agent.user.date_plans.filter(date__gte=first, date__lt=last).order_by("date")[:100]
    return {"dates": [plan_facts(agent, plan) for plan in rows]}


@tool("Set a date", "private write", ["date"], date=date("The day."), person=text("Who the date is with. Needed for a new date.", maxLength=100),
      description=text("About this date. Empty removes it.", maxLength=4000), version=VERSION)
def set_date_plan(agent, date, version=None, **fields):
    """Make a day a date with someone, or change who with or what about. Anything left out keeps its value.
    To add events to it, use create_event with `part_of_date`."""
    plan = agent.user.date_plans.filter(date=date).first()
    if plan and not version:
        raise Problem("That day is already a date. Read it with get_day, then send its `version`.", 409)
    if version and not plan:
        raise Problem("That date was removed. Leave out `version` to make a new one.", 409)
    before = plan and dates.plan_json(plan)
    dates.save(agent.user, date, {**(before or {}), **fields}, version)
    return {"before": before, "after": plan_facts(agent, agent.user.date_plans.get(date=date))}


@tool("Remove a date", "private delete", ["date"], date=date("The day."))
def delete_date_plan(agent, date):
    """The day stops being a date. Its events stay. Returns what was removed; set_date_plan can bring it back."""
    plan = agent.user.date_plans.filter(date=date).first()
    if not plan:
        raise Problem(f"{date} is not a date.", 404)
    removed = plan_facts(agent, plan)
    dates.remove(agent.user, date)
    return {"removed": removed}
