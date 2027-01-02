"""Events as iCalendar text (RFC 5545), for Google Calendar and other calendar apps."""

import datetime
import zoneinfo


WEEKDAYS = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]


def escape(text):
    text = text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\\n")


def fold(line):
    """Lines hold up to 75 bytes; longer ones continue after a line break and a space."""
    parts, current, size = [], "", 0
    for char in line:
        length = len(char.encode())
        if size + length > 75:
            parts.append(current)
            current, size = " ", 1
        current += char
        size += length
    return "\r\n".join([*parts, current])


def stamp(time):
    return time.strftime("%Y%m%dT%H%M%S")


def event_lines(event, zone, only=None):
    """The whole event with its repeats, or only the occurrence that starts at `only`."""
    start = only or event.starts_at
    repeats = event.repeat and not only
    def local(name, time):
        return f"{name};TZID={zone}:{stamp(time)}"

    yield "BEGIN:VEVENT"
    part = f"-{only:%Y%m%d}" if only and event.repeat else ""
    # Keeps the app's first name: calendars would see every event as new if it changed.
    # The site's first name. Changing it would make calendars show every event twice.
    yield f"UID:event-{event.pk}{part}@mood-pixels"
    yield f"DTSTAMP:{stamp(event.updated_at)}Z"
    yield local("DTSTART", start)
    yield local("DTEND", start + (event.ends_at - event.starts_at))
    yield f"SUMMARY:{escape(event.title or '(No title)')}"
    if event.description:
        yield f"DESCRIPTION:{escape(event.description)}"
    if event.location:
        yield f"LOCATION:{escape(event.location)}"
    if repeats:
        rule = f"RRULE:FREQ={event.repeat.upper()}"
        if event.every > 1:
            rule += f";INTERVAL={event.every};WKST=MO"
        if event.weekdays:
            rule += f";BYDAY={','.join(WEEKDAYS[day] for day in event.weekdays)}"
        if event.repeat_until:
            last = datetime.datetime.combine(event.repeat_until, datetime.time(23, 59, 59), zone)
            rule += f";UNTIL={stamp(last.astimezone(datetime.UTC))}Z"
        yield rule
        for date in event.skipped_dates:
            yield local("EXDATE", datetime.datetime.combine(date, event.starts_at.time()))
    yield "END:VEVENT"


def calendar_text(events, zone_name, first=None, last=None):
    """Events have no time zone of their own, so they get the user's.

    With a first and last day, repeats are written out one by one: a rule can't start in the middle.
    """
    zone = zoneinfo.ZoneInfo(zone_name)
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Pixel//EN", "CALSCALE:GREGORIAN",
             "X-WR-CALNAME:Pixel", f"X-WR-TIMEZONE:{zone_name}"]
    for event in events:
        if first is None:
            lines += event_lines(event, zone)
            continue
        begin = datetime.datetime.combine(first, datetime.time.min)
        end = datetime.datetime.combine(last + datetime.timedelta(days=1), datetime.time.min)
        for start in event.occurrences(begin, end):
            lines += event_lines(event, zone, start)
    return "".join(f"{fold(line)}\r\n" for line in [*lines, "END:VCALENDAR"])
