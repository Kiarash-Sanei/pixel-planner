"""Finding text anywhere in the planner."""

from . import richtext
from .moods import tag_name
from .problem import Problem

MOST = 50
AROUND = 60  # Characters shown on both sides of a match.


def find(user, query, first=None, last=None, private=True):
    """Matches, newest first, and how many there are. `private` also looks in the diary, dates and weekly reflections.

    Tasks without a due date, books and habits have no day, so they come last and a range leaves them out.
    """
    wanted = query.strip().lower() if isinstance(query, str) else ""
    if not 2 <= len(wanted) <= 100:
        raise Problem("Search for 2 to 100 characters.")
    found = []

    def look(kind, day, where, value, **more):
        place = value.lower().find(wanted)
        if place < 0 or ((first or last) and not day) or (first and day < first) or (last and day > last):
            return
        start = max(0, place - AROUND)
        shown = value[start:place + len(wanted) + AROUND].strip()
        found.append({"type": kind, "date": day.isoformat() if day else None, "field": where, "text": shown, **more})

    for event in user.events.all():
        for where in ("title", "location", "description"):
            look("event", event.starts_at.date(), where, getattr(event, where), event_id=event.pk, repeats=bool(event.repeat))
    for day in user.days.all():
        look("mood", day.date, "note", day.note)
        look("mood", day.date, "tags", ", ".join(map(tag_name, day.tags)))
    for task in user.tasks.all():
        look("task", task.due, "name", task.name, task_id=task.pk, done=task.done_at is not None)
    for book in user.books.all():
        look("book", None, "name", book.name, book_id=book.pk)
    for habit in user.habits.all():
        look("habit", None, "name", habit.name, habit_id=habit.pk)
    if private:
        for entry in user.diary.all():
            look("diary", entry.date, "text", richtext.to_plain(entry.text))
        for plan in user.date_plans.all():
            look("date", plan.date, "person", plan.person)
            look("date", plan.date, "description", plan.description)
        for reflection in user.reflections.all():
            look("reflection", reflection.week, "text", reflection.text)
    found.sort(key=lambda item: item["date"] or "", reverse=True)
    return {"matches": found[:MOST], "total": len(found)}
