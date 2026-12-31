from django.conf import settings

from ...ics import calendar_text
from ...services import account, calendar, clock
from ...services.problem import Problem
from ..registry import choice, date, text, tool
from ..shapes import DAY
from .look import period


def link_facts(profile):
    if not profile.calendar_token:
        return {"on": False}
    link = calendar.link_json(profile)
    address = settings.SITE_URL + link["path"]
    return {
        "on": True,
        "address": address,
        "from": link["from"] and link["from"].isoformat(),
        "to": link["to"] and link["to"].isoformat(),
        "time_zone": profile.calendar_zone,
        "add_to_google": calendar.google_address(address),
    }


@tool("Get the calendar link", "account", read_only=True)
def get_calendar_link(agent):
    """Whether the Google Calendar link is on, its secret address, its dates (none means every event) and the address
    that adds it to Google. Anyone with the secret address can read the events."""
    return link_facts(account.profile_of(agent.user))


@tool("Set the calendar link", "account", ["events"],
      events=choice("Which events it covers. `days` needs `from` and `to`.", "all", "this_month", "this_year", "days"),
      **{"from": date("First day, for `days`."), "to": date("Last day, included, for `days`.")},
      time_zone=text("Time zone of the events, like Asia/Tehran. Default: the user's."))
def set_calendar_link(agent, events, first=None, last=None, time_zone=None):
    """Turn the Google Calendar link on, or change which events it covers. The secret address stays the same while it's on.
    The user finishes by opening `add_to_google` and confirming there. Google can take a day to notice changes."""
    if (events == "days") != bool(first and last) or bool(first) != bool(last):
        raise Problem("Send `from` and `to` with `events`: `days`, and only then.")
    if events.startswith("this"):
        today = clock.today(agent.user)
        first, end = period(today.year, today.month if events == "this_month" else None, "gregorian")
        last = end - DAY
    return link_facts(calendar.turn_on(agent.user, time_zone or clock.zone_of(agent.user), first, last))


@tool("Remove the calendar link", "account")
def remove_calendar_link(agent):
    """Turn the Google Calendar link off. Its address stops working for good, and calendars using it stop updating."""
    return link_facts(calendar.turn_off(agent.user))


@tool("Get a calendar file", "read", **{"from": date("First day. Leave both out for every event."), "to": date("Last day, included.")})
def get_calendar_file(agent, first=None, last=None):
    """The events as iCalendar (.ics) text, for adding them to another calendar."""
    if bool(first) != bool(last):
        raise Problem("Send both `from` and `to`, or neither.")
    if first and not DAY * 0 <= last - first <= calendar.MAX_RANGE:
        raise Problem("Pick a last day after the first, at most 5 years later.")
    return {"text": calendar_text(agent.user.events.order_by("pk"), clock.zone_of(agent.user), first, last)}
