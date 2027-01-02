"""Pixel, the character on the site. Fixed rules turn the user's own records into short messages and comments. No AI.

It never quotes the diary, dates or reflections.
"""

import datetime

from . import account, books, clock, events, habits, insights, jalali, memories, moods, reviews, sleep, stats, tasks
from .problem import Problem

DAY = datetime.timedelta(days=1)
MOST = 3
KINDS = {
    "plan": "Today's plan and due tasks",
    "blockers": "Tasks that hold up others",
    "evening": "How the day went",
    "habits": "Habits with a streak to keep",
    "review": "The week in numbers",
    "agents": "What connected agents changed",
    "reading": "When you'll finish a book",
    "memories": "This day in earlier years",
    "patterns": "What goes together with your mood",
}
MOODS = ["rough", "low", "calm", "good", "great"]
NOON, EVENING = 12, 18
DAY_STARTS, DAY_ENDS = 9 * 60, 21 * 60  # Where it looks for free time.
LEAST_FREE = 60
STREAK_TO_KEEP = 3


# Words


def name(text):
    """The user's own text inside a sentence, which may run from right to left."""
    return f"\u2068{text or '(No title)'}\u2069"


def count(number, one, many=None):
    return f"{number:g} {one if number == 1 else many or one + 's'}"


def in_words(user, date):
    """A date in the user's main calendar."""
    return jalali.words(date) if account.profile_of(user).main_calendar == "jalali" else f"{date.day} {date:%B} {date.year}"


def on(user, date, today):
    if date in (today, today + DAY):
        return "today" if date == today else "tomorrow"
    words, year = in_words(user, date).rsplit(" ", 1)
    return f"{date:%A}, {words}" + ("" if in_words(user, today).endswith(year) else f" {year}")


def clock_time(minutes):
    return f"{minutes // 60:02}:{minutes % 60:02}"


# What the messages are made from


def day_hours(user, date):
    """Hours done and planned on a day, serious and fun together."""
    found = stats.day_hours(events.between(user, date, date + DAY), date)
    return (round(sum(kind[part] for kind in found.values()), 1) for part in ("done", "planned"))


def free_time(user, date, since):
    """The longest stretch without events in the day's usual hours, from `since` on. Minutes, or None."""
    midnight, busy = events.midnight(date), []
    for event, begins in events.occurrences(user, midnight, midnight + DAY):
        start = (begins - midnight).total_seconds() // 60
        busy.append((start, start + (event.ends_at - event.starts_at).total_seconds() // 60))
    at, best = max(DAY_STARTS, since), None
    for start, end in [*sorted(busy), (DAY_ENDS, DAY_ENDS)]:
        start = min(start, DAY_ENDS)
        if start - at >= LEAST_FREE and (not best or start - at > best[1] - best[0]):
            best = int(at), int(start)
        at = max(at, end)
    return best


def _message(kind, key, text, evidence=(), action=None, href=None):
    return {"key": f"{kind}-{key}", "kind": kind, "text": text, "evidence": [{"label": label, "value": str(value)} for label, value in evidence],
            "action": {"label": action, "href": href} if action else None}


# Messages. Each gets the user and their time, and yields what it has to say.


def _plan(user, now):
    today = now.date()
    if now.hour >= EVENING:
        return
    done, planned = day_hours(user, today)
    due = tasks.due_on(user, today, today)
    late = sum(task.due < today for task in due)
    if not planned and not due:
        return
    parts = [f"{count(planned, 'hour')} planned today" if planned else "Nothing is planned today"]
    if due:
        verb = "is" if len(due) == 1 else "are"
        parts.append(f"{count(len(due), 'task')} {verb} late" if late == len(due) else f"{count(len(due), 'task')} {verb} due" + (f", {late} of them late" if late else ""))
    text = " and ".join(parts) + "."
    free = free_time(user, today, (now.hour * 60 + now.minute + 14) // 15 * 15)
    if free:
        text += f" You're free from {clock_time(free[0])} to {clock_time(free[1])}."
    yield _message("plan", today, text, [("Hours planned", f"{planned:g}"), ("Hours done", f"{done:g}"), *(("Due", name(task.name)) for task in due)],
                   "Open today", f"/{today}/")


def _blockers(user, now):
    rows = {row.pk: row for row in tasks.all_tasks(user) if not row.done_at}
    held = {}
    for row in rows.values():
        for other in row.waits_for.all():
            if other.pk in rows:
                held.setdefault(other.pk, []).append(row)
    ready = [(len(waiting), pk) for pk, waiting in held.items() if not any(other.pk in rows for other in rows[pk].waits_for.all())]
    if ready and max(ready)[0] >= 2:
        number, pk = max(ready)
        yield _message("blockers", f"{pk}-{now.date()}", f"{name(rows[pk].name)} is holding up {count(number, 'other task')}. Do it first.",
                       [("Waits for it", name(row.name)) for row in held[pk]], "Open tasks", "/tasks/")


def _evening(user, now):
    today = now.date()
    if now.hour < EVENING:
        return
    done, planned = day_hours(user, today)
    logged = user.days.filter(date=today).exists()
    parts = [f"You did {done:g} of {count(planned, 'planned hour')}."] if planned else []
    if not logged:
        parts.append("Today's mood isn't logged yet.")
    if parts:
        yield _message("evening", today, " ".join(parts), [("Hours done", f"{done:g}"), ("Hours planned", f"{planned:g}")],
                       "Open today" if logged else "Log mood", f"/{today}/")


def _habits(user, now):
    today = now.date()
    if now.hour < EVENING:
        return
    open_ones = [habit for habit in habits.all_json(user) if habit["streak"] >= STREAK_TO_KEEP and today.isoformat() not in habit["days"]]
    if open_ones:
        longest = max(open_ones, key=lambda habit: habit["streak"])
        yield _message("habits", today, f"{name(longest['name'])} is at {longest['streak']} days in a row. Mark it today to keep that going.",
                       [(name(habit["name"]), count(habit["streak"], "day")) for habit in open_ones], "Open habits", "/habits/")


def _review(user, now):
    today = now.date()
    if today.weekday() not in (6, 0):  # On Sunday about this week, on Monday about the last one.
        return
    first = reviews.monday(today - DAY)
    found = reviews.review(user, first, private=False)
    week, before = found["this_week"], found["week_before"]
    parts = []
    if week["average_mood"]:
        change = round(week["average_mood"] - before["average_mood"], 1) if before["average_mood"] else 0
        parts.append(f"mood {week['average_mood']:g}" + (f", {'up' if change > 0 else 'down'} from {before['average_mood']:g}" if change else ""))
    hours = sum(week["hours_done"].values())
    if hours:
        parts.append(f"{count(round(hours, 1), 'hour')} done")
    if week["average_sleep_hours"]:
        parts.append(f"{week['average_sleep_hours']:g} hours of sleep a night")
    if week["tasks_done"]:
        parts.append(f"{count(len(week['tasks_done']), 'task')} finished")
    if week["pages_read"]:
        parts.append(f"{count(week['pages_read'], 'page')} read")
    if parts:
        text = f"{'This' if today.weekday() == 6 else 'Last'} week: {'; '.join(parts)}."
        yield _message("review", first, text, [("Moods logged", week["moods_logged"]), ("Nights with sleep", week["nights_with_sleep"]),
                                               ("Hours planned", f"{week['hours_planned']:g}")], "Open review", f"/review/?week={first}")


def _agents(user, now):
    """Only that something changed and where, like the list of agents does."""
    since = datetime.datetime.now() - DAY
    found = {}
    for row in user.agent_actions.filter(at__gte=since).order_by("pk"):
        found.setdefault(row.agent, []).append(row.tool)
    for agent, used in found.items():
        yield _message("agents", f"{agent[:40]}-{now.date()}", f"{name(agent)} made {count(len(used), 'change')} in the last day.",
                       [(tool.replace("_", " ").capitalize(), count(used.count(tool), "time")) for tool in dict.fromkeys(used)])


def _reading(user, now):
    today = now.date()
    reading = [book for book in books.all_json(user) if not book["finished"] and book["days"] and (book["pace"] or book["needed_per_day"])]
    if not reading:
        return
    book = max(reading, key=lambda found: found["days"][-1]["date"])
    pace, evidence = book["pace"], [("Page", f"{book['page']} of {book['pages']}")]
    parts = []
    if pace:
        parts.append(f"At this pace you'll finish {name(book['name'])} by {on(user, datetime.date.fromisoformat(pace['finish']), today)}.")
        evidence.append(("Pages a day, last two weeks", f"{pace['per_day']:g}"))
    if book["needed_per_day"] and not (pace and pace["finish"] <= book["target"]):
        parts.append(f"Read {count(book['needed_per_day'], 'page')} a day to finish {'it' if pace else name(book['name'])} by your target.")
        evidence.append(("Target", in_words(user, datetime.date.fromisoformat(book["target"]))))
    yield _message("reading", f"{book['id']}-{reviews.monday(today)}", " ".join(parts), evidence, "Open books", "/books/")


def _memories(user, now):
    today = now.date()
    for memory in memories.on_this_day(user, today, private=False)[:1]:
        mood, parts = memory["mood"], []
        if mood:
            parts.append(f"your mood was {MOODS[mood['mood'] - 1]}" + (f", tagged {', '.join(name(moods.tag_name(tag)) for tag in mood['tags'])}" if mood["tags"] else ""))
        if memory["events"]:
            parts.append(f"you had {count(len(memory['events']), 'event')}")
        yield _message("memories", today, f"{count(memory['years_ago'], 'year')} ago today, {' and '.join(parts)}.",
                       [("Event", name(event["title"])) for event in memory["events"]], "Open that day", f"/{memory['date']}/")


def _patterns(user, now):
    clear = [item for item in insights.find(user) if item["clear"]]
    if clear:
        week = reviews.monday(now.date())
        item = clear[week.toordinal() // 7 % len(clear)]  # A different one each week.
        yield _message("patterns", f"{item['key'][:60]}-{week}", insights.sentence(item),
                       [(group["name"], f"{group['value']:g}{'%' if item['unit'] == 'percent' else ''} over {count(group['count'], 'event' if item['unit'] == 'percent' else 'day')}")
                        for group in item["groups"]], "See patterns", "/review/#patterns")


RULES = [_plan, _blockers, _evening, _habits, _review, _agents, _memories, _reading, _patterns]  # Most urgent first.


def messages(user):
    """Up to three things worth saying now. Nothing if there is nothing."""
    profile, now = account.profile_of(user), clock.now(user)
    hidden = set(user.dismissed_messages.values_list("key", flat=True))
    found = []
    for rule in RULES:
        if rule.__name__[1:] in profile.assistant_quiet:
            continue
        for message in rule(user, now):
            if message["key"] not in hidden:
                found.append(message)
            if len(found) == MOST:
                return found
    return found


def state(user):
    """The settings and, unless it is off, what it has to say."""
    profile = account.profile_of(user)
    return {"on": profile.assistant_on, "quiet": profile.assistant_quiet, "kinds": KINDS,
            "messages": messages(user) if profile.assistant_on else []}


def change(user, fields):
    """Turn the character on or off, or choose the kinds of messages it keeps to itself."""
    profile = account.profile_of(user)
    turned_on, quiet = fields.get("on", profile.assistant_on), fields.get("quiet", profile.assistant_quiet)
    if not isinstance(turned_on, bool):
        raise Problem("`on` must be true or false.")
    if not isinstance(quiet, list) or not all(isinstance(kind, str) and kind in KINDS for kind in quiet):
        raise Problem(f"`quiet` can hold {', '.join(KINDS)}.")
    profile.assistant_on, profile.assistant_quiet = turned_on, [kind for kind in KINDS if kind in quiet]
    profile.save()
    return state(user)


def dismiss(user, key):
    """Don't show a message again. Most come back another day with new numbers."""
    if not isinstance(key, str) or not 0 < len(key) <= 100 or "\x00" in key:
        raise Problem("Say which message, by its `key`.")
    user.dismissed_messages.filter(at__lt=datetime.datetime.now() - 60 * DAY).delete()
    user.dismissed_messages.get_or_create(key=key)
    return state(user)


# Comments on what the user just did


def _say(text, face="happy"):
    return {"text": text, "face": face}


def _about_event(user, action, event_id, date, today):
    if date is None:
        return _say("Your plan is up to date.", "calm")
    done, planned = day_hours(user, date)
    when = on(user, date, today)
    if action == "event_done":
        if planned and done >= planned:
            return _say(f"Done! That was everything planned for {when}.", "proud")
        return _say(f"Done! {done:g} of {count(planned, 'planned hour')} finished for {when}.")
    if action == "event_undone":
        return _say(f"OK, not done yet. {done:g} of {count(planned, 'planned hour')} finished for {when}.", "calm")
    if action == "event_removed":
        return _say(f"Removed. {count(planned, 'hour')} still planned for {when}." if planned else f"Removed. Nothing is planned for {when} now.", "calm")
    text = f"{'Planned' if action == 'event_added' else 'Changed'}. That makes {count(planned, 'hour')} for {when}."
    found = events.between(user, date, date + DAY)
    mine = next((event for event in found if event["id"] == event_id), None)
    if mine:
        overlap = [event for event in found if event is not mine and event["starts_at"] < mine["ends_at"] and event["ends_at"] > mine["starts_at"]]
        if overlap:
            return _say(f"{text} It overlaps with {name(overlap[0]['title'])}.", "surprised")
    return _say(f"{text} That's a full day, so leave room for a break.", "surprised") if planned > 12 else _say(text)


def _about_task(user, action, task_id, date, today):
    rows = [row for row in tasks.all_tasks(user) if not row.done_at]
    left = f"{count(len(rows), 'open task')} left." if rows else "No open tasks left."
    if action == "task_done":
        freed = [row for row in rows if any(other.pk == task_id for other in row.waits_for.all()) and not tasks.task_json(row)["waiting"]]
        if freed:
            return _say(f"Done! {name(freed[0].name)} can start now.", "proud")
        return _say(f"Done! {left}", "happy" if rows else "proud")
    if action == "task_added":
        task = next((row for row in rows if row.pk == task_id), None)
        if task and task.due:
            return _say(f"Added, due {on(user, task.due, today)}. You have {count(len(rows), 'open task')}.")
        return _say(f"Added. You have {count(len(rows), 'open task')}.")
    return _say({"task_undone": "OK, it's open again. ", "task_removed": "Removed. ", "task_changed": "Changed. "}[action] + left, "calm")


def _about_mood(user, action, _, date, today):
    if action == "mood_removed":
        return _say("Mood removed.", "calm")
    day = date and user.days.filter(date=date).first()
    if not day:
        return _say("Mood logged.")
    streak = stats.streak(user, today)
    row = f" That's {count(streak, 'day')} in a row with a mood." if streak > 1 and date == today else ""
    if day.mood <= 2:
        return _say(f"Logged as {MOODS[day.mood - 1]}. Thanks for being honest, and go easy on yourself.{row}", "sad")
    average = stats.moods_between(user, date - 7 * DAY, date)
    if average["logged"] >= 3 and day.mood > average["average"]:
        return _say(f"Logged as {MOODS[day.mood - 1]}, above the {average['average']:g} of the week before.{row}", "proud" if day.mood == 5 else "happy")
    return _say(f"Logged as {MOODS[day.mood - 1]}.{row}")


def _about_sleep(user, action, _, date, today):
    night = date and sleep.on(user, date)
    if not night:
        return _say("Sleep updated.", "calm")
    hours, usual = stats.in_hours(night["minutes"]), stats.sleep_between(user, date - 7 * DAY, date)
    if usual["nights"] < 3:
        return _say(f"{count(hours, 'hour')} of sleep saved.", "happy" if hours >= 7 else "calm")
    change = round(hours - usual["average"], 1)
    compared = "the same as" if not change else f"{count(abs(change), 'hour')} {'more' if change > 0 else 'less'} than"
    return _say(f"{count(hours, 'hour')} of sleep, {compared} the week before.", "happy" if hours >= 7 else "sleepy")


def _about_book(user, action, book_id, date, today):
    if action == "book_removed":
        return _say("Book removed.", "calm")
    row = user.books.filter(pk=book_id).first()
    if not row:
        return _say("Your books are up to date.", "calm")
    book = books.book_json(row, today)
    if action == "book_added":
        return _say(f"{name(book['name'])} is on the shelf. {count(book['pages'], 'page')} to go.")
    if action != "reading_saved":
        return _say("Saved.", "calm")
    if book["finished"]:
        return _say(f"You finished {name(book['name'])}! All {count(book['pages'], 'page')} of it.", "proud")
    read = next((day["read"] for day in book["days"] if date and day["date"] == date.isoformat()), 0)
    end = f" At this pace you'll finish by {on(user, datetime.date.fromisoformat(book['pace']['finish']), today)}." if book["pace"] else f" {count(book['pages'] - book['page'], 'page')} to go."
    return _say(f"{count(read, 'page')} read.{end}")


def _about_habit(user, action, habit_id, date, today):
    row = user.habits.filter(pk=habit_id).first()
    if not row:
        return _say("Habit removed.", "calm")
    habit = habits.habit_json(row, today)
    if action == "habit_done":
        if habit["streak"] > 1 and habit["streak"] == habit["best"]:
            return _say(f"{name(habit['name'])}: {habit['streak']} days in a row, your best so far!", "proud")
        return _say(f"{name(habit['name'])}: {count(habit['streak'], 'day')} in a row." if habit["streak"] else f"{name(habit['name'])} is marked.")
    if action == "habit_added":
        return _say(f"{name(habit['name'])} starts today. Mark it once to begin a streak.")
    return _say("OK, not done." if action == "habit_undone" else "Habit changed.", "calm")


def _about_writing(user, action, _, date, today):
    if action == "diary_saved":
        entry = date and user.diary.filter(date=date).exists()
        written = user.diary.count()
        return _say(f"Your diary for {on(user, date, today)} is saved. You've written on {count(written, 'day')}.") if entry else _say("That diary page is empty now.", "calm")
    return _say({"date_saved": "It's a date! It has a heart in the calendar now.", "date_removed": "That day is no longer a date.",
                 "reflection_saved": "Your thoughts on the week are saved."}[action], "calm" if action == "date_removed" else "happy")


ABOUT = {
    **dict.fromkeys(["event_added", "event_changed", "event_removed", "event_done", "event_undone"], _about_event),
    **dict.fromkeys(["task_added", "task_changed", "task_removed", "task_done", "task_undone"], _about_task),
    **dict.fromkeys(["mood_logged", "mood_removed"], _about_mood),
    "sleep_changed": _about_sleep,
    **dict.fromkeys(["book_added", "book_changed", "book_removed", "reading_saved", "reading_removed"], _about_book),
    **dict.fromkeys(["habit_added", "habit_changed", "habit_removed", "habit_done", "habit_undone"], _about_habit),
    **dict.fromkeys(["diary_saved", "date_saved", "date_removed", "reflection_saved"], _about_writing),
}
PRIVATE = {"diary_saved", "date_saved", "date_removed", "reflection_saved"}
SIMPLE = {
    "moods_cleared": _say("All moods are updated.", "surprised"),
    "profile_changed": _say("Looking good!"),
    "calendar_changed": _say("Your Google Calendar link is updated.", "calm"),
    "agents_changed": _say("Your connected agents are updated.", "calm"),
    "restored": _say("Everything from your file is back.", "proud"),
}
ACTIONS = [*ABOUT, *SIMPLE]


def comment(user, action, item=None, date=None):
    """What the character says right after something was done. `item` is the ID of what it was done to, `date` its day."""
    if action in SIMPLE:
        return SIMPLE[action]
    if action not in ABOUT:
        raise Problem("There is nothing to say about that.")
    return ABOUT[action](user, action, item, date, clock.today(user))
