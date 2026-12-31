from ...services import dates, events, jalali
from ...services.problem import version_of
from ..registry import date, tool
from ..shapes import DAY, events_facts, span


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
