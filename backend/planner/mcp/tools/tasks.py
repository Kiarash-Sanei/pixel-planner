from ...services import jalali, tasks
from ...services.problem import Problem, version_of
from ..registry import choice, date, number, text, tool, yes_no
from ..shapes import VERSION

MOST = 200
TASK = number("The task's `id`.")
FIELDS = {
    "name": text("What to do.", maxLength=200),
    "due": {**date("The day it is due. null removes it."), "type": ["string", "null"]},
    "waits_for": {"type": "array", "items": {"type": "integer"}, "maxItems": tasks.MAX_WAITS, "uniqueItems": True,
                  "description": "The `id` of every task that must be done first. Replaces the ones before; an empty list removes them."},
}


def task_facts(task):
    return {**tasks.task_json(task), "due_jalali": jalali.key(task.due) if task.due else None, "version": version_of(task)}


def states(task):
    return ("done",) if task["done"] else ("open", "waiting" if task["waiting"] else "ready")


def shown(agent, task_id):
    return task_facts(tasks.find(agent.user, task_id))


@tool("List tasks", "read", state=choice("Which tasks: `ready` to start, `waiting` for others, `open` for both, `done` or `all`. Default: open.",
                                         "open", "ready", "waiting", "done", "all"))
def list_tasks(agent, state="open"):
    """The task board: tasks that aren't tied to a day, with due dates and which tasks they wait for. Open ones come first,
    by due date. Up to 200; `total` says how many there are."""
    found = [task for task in map(task_facts, tasks.all_tasks(agent.user)) if state == "all" or state in states(task)]
    return {"tasks": found[:MOST], "total": len(found)}


@tool("Create a task", "write", ["name"], **FIELDS)
def create_task(agent, **fields):
    """Add a task to the board. For something at a set time, use create_event instead."""
    return shown(agent, tasks.create(agent.user, fields)["id"])


@tool("Change a task", "write", ["task_id", "version"], task_id=TASK, version=VERSION, **FIELDS)
def update_task(agent, task_id, version, **fields):
    """Rename a task, or change when it is due or what it waits for. Anything left out keeps its value.
    Returns the task before and after."""
    if not fields:
        raise Problem("Say what to change.")
    before = shown(agent, task_id)
    tasks.edit(agent.user, task_id, fields, version)
    return {"before": before, "after": shown(agent, task_id)}


@tool("Mark a task as done", "write", ["task_id", "done"], task_id=TASK, done=yes_no("true for done, false for not done."))
def set_task_done(agent, task_id, done):
    """Mark a task as done or not done. Refused while a task it waits for is still open. Returns the task before and after."""
    before = shown(agent, task_id)
    tasks.set_done(agent.user, task_id, done)
    return {"before": before, "after": shown(agent, task_id)}


@tool("Delete a task", "delete", ["task_id"], task_id=TASK)
def delete_task(agent, task_id):
    """Delete a task. Tasks that waited for it no longer do; `needed_by` lists them. Returns what was removed;
    create_task can bring it back with a new `id`."""
    task = tasks.find(agent.user, task_id)
    removed = {**task_facts(task), "needed_by": sorted(task.needed_by.values_list("pk", flat=True))}
    tasks.remove(agent.user, task_id)
    return {"removed": removed}
