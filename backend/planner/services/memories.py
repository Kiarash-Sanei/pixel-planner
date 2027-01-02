"""The same day in earlier years."""

import datetime

from . import account, dates, events, jalali, moods

FIRST_YEAR = 1970


def _earlier(date, calendar):
    """The same day in every earlier year, with how many years ago it was."""
    year, month, day = jalali.from_gregorian(date) if calendar == "jalali" else (date.year, date.month, date.day)
    make = jalali.to_gregorian if calendar == "jalali" else datetime.date
    found = {}
    for ago in range(1, date.year - FIRST_YEAR + 1):
        try:
            found[make(year - ago, month, day)] = ago
        except ValueError:  # 29 February or 30 Esfand.
            continue
    return found


def on_this_day(user, date, private=True):
    """Earlier years in which something was logged or planned on this day of the user's main calendar, newest first."""
    earlier, found = _earlier(date, account.profile_of(user).main_calendar), {}

    def year(day):
        return found.setdefault(day, {"date": day.isoformat(), "years_ago": earlier[day], "mood": None, "events": []})

    for day in user.days.filter(date__in=earlier):
        year(day.date)["mood"] = moods.day_json(day)
    for event in user.events.select_related("task").filter(starts_at__lt=events.midnight(date)):
        for day in earlier:
            if day >= event.starts_at.date() and event.occurs_on(day):
                year(day)["events"].append(events.event_json(event, datetime.datetime.combine(day, event.starts_at.time())))
    if private:
        for entry in user.diary.filter(date__in=earlier):
            year(entry.date)["diary"] = entry.text
        for plan in user.date_plans.filter(date__in=earlier):
            year(plan.date)["date_plan"] = dates.plan_json(plan)
    for memory in found.values():
        memory["events"].sort(key=lambda event: event["starts_at"])
        if private:
            memory.setdefault("diary", "")
            memory.setdefault("date_plan", None)
    return [found[key] for key in sorted(found, reverse=True)]
