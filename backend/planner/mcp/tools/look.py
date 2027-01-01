"""Reading and finding things. None of these change anything."""

import base64
import datetime

from ...services import clock, dates, diary, events, jalali, moods, poster, richtext, sleep, stats
from ...services.problem import Problem, version_of
from ..registry import PERMISSION_HELP, Images, choice, date, number, text, tool
from ..shapes import DAY, MOODS, PRESET_TAGS, day_facts, event_facts, events_facts, mood_facts, night_facts, span, tag_name, versions, without_empty

PAGE = 200
HELP = [
    "The site shows a year or a month of days, colored by mood. Opening a day shows its mood, diary, date and hour-by-hour plan.",
    "Each event is serious or fun. Marking it as done counts its hours for the day and the year.",
    "A day can be a date: a person, a description and the events that belong to it. Date days show a heart in the calendar.",
    "Tasks have their own board and aren't tied to a day. A task can have a due date and wait for other tasks, which must be done first.",
    "Hours of sleep are worked out for each day, from the end of the last event the day before to the start of its first event. The user can correct them.",
    "Books have a name and a number of pages. For each day, the page reached is saved.",
    "Google Calendar can subscribe to the events through a secret link. Moods, diary and date details are not included.",
    "AI agents are connected and disconnected in the profile menu, under Connected agents.",
    "The site can be installed as an app: in Safari with Share, Add to Home Screen; in Chrome with the menu, Install.",
    "Source code: https://github.com/Kiarash-Sanei/pixel-planner",
]


@tool("Get started", "read")
def get_context(agent):
    """Today's date, time zone, names for moods and tags, all limits, and what the app does. Call this first."""
    now = clock.now(agent.user)
    return {
        "today": day_facts(now.date()),
        "time": now.strftime("%H:%M"),
        "time_zone": clock.zone_of(agent.user),
        "moods": {str(level): name for level, name in enumerate(MOODS, 1)},
        "preset_tags": list(PRESET_TAGS.values()),
        "event_kinds": ["serious", "fun"],
        "repeats": ["none", "daily", "weekly", "monthly", "yearly"],
        "your_permissions": {name: help for name, help in PERMISSION_HELP.items() if agent.can(name)},
        "limits": {
            "years": "1970 to 2100", "moods": "not for future days", "tags_per_day": 5, "tag_characters": 20,
            "note_characters": 140, "event_title_and_location_characters": 200, "description_characters": 4000,
            "event_length": "31 days", "task_and_book_name_characters": 200, "tasks_a_task_can_wait_for": 50,
            "sleep_minutes": 1440, "diary_characters_per_day": diary.MAX_LENGTH, "requests_per_minute": 120,
        },
        "help": HELP,
    }


@tool("Get a day", "read", ["date"], date=date("The day."))
def get_day(agent, date):
    """Everything about one day: mood, tags, note, events, hours of sleep the night before, and serious and fun hours,
    done and planned. With the Private permission also the diary (as Markdown) and the date plan."""
    found = events.between(agent.user, date, date + DAY)
    day = agent.user.days.filter(date=date).first()
    facts = {
        **day_facts(date),
        "is_future": date > clock.today(agent.user),
        "mood": mood_facts(day and moods.day_json(day)),
        "hours": stats.day_hours(found, date),
        "sleep": night_facts(sleep.on(agent.user, date)),
        "events": events_facts(agent, found),
        "previous_day": (date - DAY).isoformat(),
        "next_day": (date + DAY).isoformat(),
    }
    if agent.can("private"):
        plan = agent.user.date_plans.filter(date=date).first()
        facts["diary"] = richtext.to_markdown(diary.read(agent.user, date))
        facts["date_plan"] = plan and {**dates.plan_json(plan), "version": version_of(plan)}
    return facts


def period(year, month, calendar):
    """The half-open range of a year or month in either calendar."""
    months = (month, month) if month else (1, 12)
    if calendar == "jalali":
        if not 1349 <= year <= 1478:
            raise Problem("Pick a Jalali year between 1349 and 1478.")
        last = jalali.to_gregorian(year, months[1], jalali.month_length(year, months[1]))
        return jalali.to_gregorian(year, months[0], 1), last + DAY
    if not 1970 <= year <= 2100:
        hint = " For a Jalali year, also send `calendar`: \"jalali\"." if year < 1970 else ""
        raise Problem(f"Pick a year between 1970 and 2100.{hint}")
    return datetime.date(year, months[0], 1), datetime.date(year + months[1] // 12, months[1] % 12 + 1, 1)


CALENDAR = choice("Calendar the year and month are in. Default: gregorian.", "gregorian", "jalali")


@tool("Get a month or year", "read", ["year"],
      year=number("The year."), month=number("The month, 1 to 12. Leave it out for the whole year.", minimum=1, maximum=12),
      mood=choice("Only days with this mood.", *MOODS), calendar=CALENDAR)
def get_calendar(agent, year, month=None, mood=None, calendar="gregorian"):
    """Mood and done hours for each day of a month or year. Days with nothing logged are left out of the list.
    With the Private permission also who each date is with."""
    first, last = period(year, month, calendar)
    days = {day.date: mood_facts(moods.day_json(day)) for day in agent.user.days.filter(date__gte=first, date__lt=last)}
    hours = events.hours(agent.user, first, last)
    people = dates.between(agent.user, first, last) if agent.can("private") else {}
    listed = []
    for number_of_day in range((last - first).days):
        date = first + DAY * number_of_day
        found, done, plan = days.get(date), hours.get(date.isoformat()), people.get(date.isoformat())
        if (mood and (not found or found["mood"] != mood)) or not (found or done or plan):
            continue
        listed.append(without_empty({
            "date": date.isoformat(), "jalali": jalali.key(date), **({"mood": found["mood"], "tags": found["tags"]} if found else {}),
            "done_hours": done and {kind: stats.in_hours(minutes) for kind, minutes in done.items()},
            "date_with": plan and plan["person"],
        }))
    return {"from": first.isoformat(), "to": (last - DAY).isoformat(), "days": listed}


@tool("Get statistics", "read", ["year"],
      year=number("The year."), month=number("The month, 1 to 12. Leave it out for the whole year.", minimum=1, maximum=12), calendar=CALENDAR)
def get_stats(agent, year, month=None, calendar="gregorian"):
    """Days logged, average mood (1 to 5), top tag, days per mood, average hours of sleep, and serious and fun hours done in a
    month or year. Also the current streak of days with a mood."""
    first, last = period(year, month, calendar)
    found, slept = stats.moods_between(agent.user, first, last), stats.sleep_between(agent.user, first, last)
    return {
        "from": first.isoformat(), "to": (last - DAY).isoformat(),
        "days_logged": found["logged"],
        "average_mood": found["average"],
        "top_tag": found["top_tag"] and tag_name(found["top_tag"]),
        "days_per_mood": {MOODS[level - 1]: count for level, count in found["counts"].items()},
        "hours_done": stats.total_hours(agent.user, first, last),
        "average_sleep_hours": slept["average"],
        "nights_with_sleep": slept["nights"],
        "current_streak": stats.streak(agent.user, clock.today(agent.user)),
    }


RANGE = {"from": date("First day."), "to": date("Last day, included.")}
CURSOR = text("Where to go on: the `next_cursor` of the answer before.", pattern=r"^\d{4}-\d{2}-\d{2}$")


def start_at(first, last, cursor):
    try:
        return min(last, max(first, datetime.date.fromisoformat(cursor))) if cursor else first
    except ValueError:
        raise Problem("`cursor` must be the `next_cursor` you were given.")


@tool("List moods", "read", ["from", "to"], **RANGE, cursor=CURSOR)
def list_moods(agent, first, last, cursor=None):
    """Moods, tags and notes for the days in a range, oldest first."""
    first, last = span(first, last)
    rows = list(agent.user.days.filter(date__gte=start_at(first, last, cursor), date__lt=last).order_by("date")[:PAGE + 1])
    return without_empty({
        "days": [{"date": day.date.isoformat(), "jalali": jalali.key(day.date), **mood_facts(moods.day_json(day))} for day in rows[:PAGE]],
        "next_cursor": rows[PAGE].date.isoformat() if len(rows) > PAGE else None,
    })


@tool("List events", "read", ["from", "to"], **RANGE,
      kind=choice("Only this kind.", "serious", "fun"), done={"type": "boolean", "description": "Only events that are done, or not done."},
      part_of_date={"type": "boolean", "description": "Only events that belong to a date, or don't. Needs the Private permission."}, cursor=CURSOR)
def list_events(agent, first, last, kind=None, done=None, part_of_date=None, cursor=None):
    """Events in a range, in order. A repeating event appears once for each time it happens; `occurrence` says which."""
    if part_of_date is not None and not agent.can("private"):
        raise Problem("Filtering by `part_of_date` needs the Private permission.")
    first, last = span(first, last)
    at = start_at(first, last, cursor)
    found = []
    # Long ranges are read in pieces, and end early once there is a full page.
    for _ in range(12):
        until = min(last, at + events.MAX_RANGE)
        for event in events.between(agent.user, at, until):
            began = datetime.date.fromisoformat(event["occurrence"])
            if (began >= at or at == first) and (kind in (None, event["kind"])) and (done in (None, event["done"])) \
                    and part_of_date in (None, event["part_of_date"]):
                found.append(event)
        at = until
        if at >= last or len(found) >= PAGE:
            break
    return without_empty({"events": events_facts(agent, found), "next_cursor": at.isoformat() if at < last else None})


@tool("Get an event", "read", ["event_id"], event_id=number("The event's `id`."))
def get_event(agent, event_id):
    """One event with its whole repeat setting, the dates it skips and the dates it was done.
    Times are those of the first occurrence."""
    row = events.found(agent.user, event_id)
    facts = event_facts(agent, events.event_json(row, row.starts_at), versions(agent.user, [row.pk]))
    return {**facts, "skipped_dates": sorted(day.isoformat() for day in row.skipped_dates),
            "done_dates": sorted(day.isoformat() for day in row.done_dates)}


@tool("Get done hours", "read", ["from", "to"], **RANGE, cursor=CURSOR)
def get_hours(agent, first, last, cursor=None):
    """Hours of events marked as done, per day, serious and fun. Days without any are left out."""
    first, last = span(first, last)
    at = start_at(first, last, cursor)
    until = min(last, at + events.MAX_HOURS_RANGE)
    days = events.hours(agent.user, at, until)
    return without_empty({
        "days": [{"date": key, **{kind: stats.in_hours(minutes) for kind, minutes in days[key].items()}} for key in sorted(days)],
        "next_cursor": until.isoformat() if until < last else None,
    })


@tool("Search", "read", ["query"], query=text("What to look for. Capitals don't matter.", minLength=2, maxLength=100),
      **{"from": date("Only from this day."), "to": date("Only up to this day, included.")})
def search(agent, query, first=None, last=None):
    """Find text in event titles, places and descriptions, and in mood notes and tags. With the Private permission also
    in the diary and dates. Newest first, up to 50 matches."""
    wanted = query.strip().lower()
    if len(wanted) < 2:
        raise Problem("Search for at least 2 characters.")
    found = []

    def look(kind, day, where, value, **more):
        place = value.lower().find(wanted)
        if place < 0 or (first and day < first) or (last and day > last):
            return
        start = max(0, place - 60)
        shown = value[start:place + len(wanted) + 60].strip()
        found.append({"type": kind, "date": day.isoformat(), "field": where, "text": shown, **more})

    for event in agent.user.events.all():
        for where in ("title", "location", "description"):
            look("event", event.starts_at.date(), where, getattr(event, where), event_id=event.pk, repeats=bool(event.repeat))
    for day in agent.user.days.all():
        look("mood", day.date, "note", day.note)
        look("mood", day.date, "tags", ", ".join(map(tag_name, day.tags)))
    if agent.can("private"):
        for entry in agent.user.diary.all():
            look("diary", entry.date, "text", richtext.to_plain(entry.text))
        for plan in agent.user.date_plans.all():
            look("date", plan.date, "person", plan.person)
            look("date", plan.date, "description", plan.description)
    found.sort(key=lambda item: item["date"], reverse=True)
    return {"matches": found[:50], "total": len(found)}


@tool("Convert a date", "read", ["date"], date=date("The day to convert."))
def convert_date(agent, date):
    """The same day in the Gregorian and the Jalali calendar, with its weekday."""
    return {**day_facts(date), "jalali_words": jalali.words(date)}


@tool("Get the year image", "read", ["year"], year=number("A Gregorian year, 1970 to 2100.", minimum=1970, maximum=2100))
def get_year_image(agent, year):
    """The year as a PNG picture: a pixel per day colored by mood, with done hours, hours of sleep and totals. No notes, tags or titles."""
    picture = poster.year_png(agent.user, year, clock.today(agent.user))
    return Images({"year": year}, (base64.b64encode(picture).decode(), "image/png"))
