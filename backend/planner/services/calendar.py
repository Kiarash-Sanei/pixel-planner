import datetime
import secrets
from urllib.parse import urlencode

from ..ics import calendar_text
from .account import profile_of
from .clock import check_zone
from .problem import Problem

MAX_RANGE = datetime.timedelta(days=5 * 366)


def link_json(profile):
    return {
        "path": f"/api/calendar/{profile.calendar_token}/" if profile.calendar_token else None,
        "from": profile.calendar_from,
        "to": profile.calendar_to,
    }


def google_address(address):
    """Google's page for adding a calendar. It asks the user to confirm."""
    return "https://calendar.google.com/calendar/r?" + urlencode({"cid": address.replace("https://", "webcal://").replace("http://", "webcal://")})


def turn_on(user, zone, first=None, last=None):
    """Create the secret address, or change what the existing one covers. No dates means every event."""
    check_zone(zone)
    if first and not datetime.timedelta(0) <= last - first <= MAX_RANGE:
        raise Problem("Pick a last day after the first, at most 5 years later.")
    profile = profile_of(user)
    profile.calendar_zone, profile.calendar_from, profile.calendar_to = zone, first, last
    profile.calendar_token = profile.calendar_token or secrets.token_urlsafe(32)
    profile.save()
    return profile


def turn_off(user):
    """The old address stops working for good."""
    profile = profile_of(user)
    if profile.calendar_token:
        profile.calendar_token = None
        profile.save()
    return profile


def feed(profile):
    return calendar_text(profile.user.events.order_by("pk"), profile.calendar_zone, profile.calendar_from, profile.calendar_to)
