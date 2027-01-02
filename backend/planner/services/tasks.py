"""The task board. Tasks aren't tied to a day, and can wait for each other."""

import datetime

from django.db import transaction
from django.shortcuts import get_object_or_404

from ..forms import TaskForm
from ..models import Task
from .problem import Problem, check, check_version, lock

MAX_WAITS = 50


def task_json(task):
    waits_for = sorted(task.waits_for.all(), key=lambda other: other.pk)
    return {
        "id": task.pk,
        "name": task.name,
        "due": task.due.isoformat() if task.due else None,
        "done": task.done_at is not None,
        "waits_for": [other.pk for other in waits_for],
        # Whether something it waits for is still open.
        "waiting": task.done_at is None and any(other.done_at is None for other in waits_for),
    }


def all_tasks(user):
    """Open tasks by due date, then the done ones, latest first."""
    rows = list(user.tasks.prefetch_related("waits_for"))
    still_open = sorted((row for row in rows if not row.done_at), key=lambda row: (row.due or datetime.date.max, row.pk))
    done = sorted((row for row in rows if row.done_at), key=lambda row: (row.done_at, row.pk), reverse=True)
    return still_open + done


def due_on(user, date, today):
    """Open tasks to show on a day: due that day, and on today also the late ones."""
    return [task for task in all_tasks(user) if not task.done_at and task.due and (task.due == date or (date == today and task.due < today))]


def find(user, task_id):
    return get_object_or_404(user.tasks, pk=task_id)


def _read_waits(user, task, ids):
    """The tasks with these IDs, if this one may wait for them."""
    if not isinstance(ids, list) or len(ids) > MAX_WAITS or not all(type(item) is int for item in ids):
        raise Problem(f"`waits_for` must be a list of up to {MAX_WAITS} task IDs.")
    found = {row.pk: row for row in user.tasks.prefetch_related("waits_for")}
    if not set(ids) <= set(found):
        raise Problem("A task it waits for no longer exists. Reload the page.", 409)
    seen, left = set(), list(ids)
    while left:
        current = left.pop()
        if current == task.pk:
            raise Problem("A task can't wait for itself, directly or through other tasks.")
        if current not in seen:
            seen.add(current)
            left += [other.pk for other in found[current].waits_for.all()]
    return ids


def _save(task, fields):
    waits_for = _read_waits(task.user, task, fields.get("waits_for", []))
    task = check(TaskForm(fields, instance=task))
    task.save()
    task.waits_for.set(waits_for)
    return task_json(task)


@transaction.atomic
def create(user, fields):
    lock(user)
    return _save(Task(user=user), fields)


@transaction.atomic
def change(user, task_id, fields):
    """Replace a task's fields."""
    lock(user)
    return _save(find(user, task_id), fields)


@transaction.atomic
def edit(user, task_id, changes, version=None):
    """Like `change`, but fields left out keep their value."""
    lock(user)
    task = find(user, task_id)
    check_version(task, version)
    shown = task_json(task)
    return _save(task, {**{name: shown[name] for name in ("name", "due", "waits_for")}, **changes})


@transaction.atomic
def set_done(user, task_id, done):
    """Done tasks keep the time they were first marked, and can be opened again at any time."""
    lock(user)
    task = find(user, task_id)
    if done and not task.done_at:
        if names := [other.name for other in task.waits_for.filter(done_at=None).order_by("pk")]:
            raise Problem(f"First finish what it waits for: {', '.join(names)}.", 409)
        task.done_at = datetime.datetime.now()
    elif not done:
        task.done_at = None
    task.save(update_fields=["done_at", "updated_at"])
    return task_json(task)


def remove(user, task_id):
    """Tasks that waited for it no longer do."""
    find(user, task_id).delete()
