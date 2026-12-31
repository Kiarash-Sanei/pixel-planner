from django.db import transaction

from ..forms import DatePlanForm
from ..models import DatePlan
from .problem import check, check_version, lock


def plan_json(plan):
    return {"person": plan.person, "description": plan.description}


def between(user, first, last):
    """Dates planned for days in [first, last)."""
    return {plan.date.isoformat(): plan_json(plan) for plan in user.date_plans.filter(date__gte=first, date__lt=last)}


@transaction.atomic
def save(user, date, fields, version=None):
    lock(user)
    plan = user.date_plans.filter(date=date).first() or DatePlan(user=user, date=date)
    check_version(plan, version)
    plan = check(DatePlanForm(fields, instance=plan))
    plan.save()
    return plan_json(plan)


def remove(user, date):
    """The day stops being a date. Its events stay."""
    user.date_plans.filter(date=date).delete()
