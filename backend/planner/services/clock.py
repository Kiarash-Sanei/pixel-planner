"""Dates as the user sees them. The server itself runs in UTC."""

import datetime
import zoneinfo

from .account import profile_of
from .problem import Problem

UTC = datetime.UTC
FURTHEST_AHEAD = datetime.timedelta(hours=14)  # The earliest time zone, UTC+14.


def check_zone(name):
    if not isinstance(name, str) or name not in zoneinfo.available_timezones():
        raise Problem("Unknown time zone.")
    return name


def set_zone(user, name):
    profile = profile_of(user)
    if profile.time_zone != check_zone(name):
        profile.time_zone = name
        profile.save()


def zone_of(user):
    """What the browser last reported, or else the zone chosen for the calendar link."""
    profile = profile_of(user)
    return profile.time_zone or (profile.calendar_zone if profile.calendar_token else "UTC")


def now(user):
    return datetime.datetime.now(zoneinfo.ZoneInfo(zone_of(user))).replace(tzinfo=None)


def today(user):
    return now(user).date()


def latest_today():
    """The date where it is already latest. Later days are in the future for everyone."""
    return (datetime.datetime.now(UTC) + FURTHEST_AHEAD).date()
