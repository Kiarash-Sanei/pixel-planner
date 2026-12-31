"""Events as iCalendar text (RFC 5545), for Google Calendar and other calendar apps."""

import datetime
import zoneinfo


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


def event_lines(event, zone):
    def local(name, time):
        return f"{name};TZID={zone}:{stamp(time)}"

    yield "BEGIN:VEVENT"
    yield f"UID:event-{event.pk}@mood-pixels"
    yield f"DTSTAMP:{stamp(event.updated_at)}Z"
    yield local("DTSTART", event.starts_at)
    yield local("DTEND", event.ends_at)
    yield f"SUMMARY:{escape(event.title or '(No title)')}"
    if event.description:
        yield f"DESCRIPTION:{escape(event.description)}"
    if event.location:
        yield f"LOCATION:{escape(event.location)}"
    if event.repeat:
        rule = f"RRULE:FREQ={event.repeat.upper()}"
        if event.repeat_until:
            last = datetime.datetime.combine(event.repeat_until, datetime.time(23, 59, 59), zone)
            rule += f";UNTIL={stamp(last.astimezone(datetime.UTC))}Z"
        yield rule
    for date in event.skipped_dates:
        yield local("EXDATE", datetime.datetime.combine(date, event.starts_at.time()))
    yield "END:VEVENT"


def calendar_text(events, zone_name):
    """Events have no time zone of their own, so they get the user's."""
    zone = zoneinfo.ZoneInfo(zone_name)
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Mood Pixels//EN", "CALSCALE:GREGORIAN",
             "X-WR-CALNAME:Mood Pixels", f"X-WR-TIMEZONE:{zone_name}"]
    for event in events:
        lines += event_lines(event, zone)
    return "".join(f"{fold(line)}\r\n" for line in [*lines, "END:VCALENDAR"])
