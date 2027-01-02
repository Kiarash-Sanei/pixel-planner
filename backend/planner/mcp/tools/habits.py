from ...services import habits
from ...services.problem import version_of
from ..registry import date, number, text, tool, yes_no
from ..shapes import VERSION

HABIT = number("The habit's `id`.")
NAME = text("What to do every day.", maxLength=100)


def shown(agent, habit_id):
    row = habits.find(agent.user, habit_id)
    return {**habits.habit_json(row), "version": version_of(row)}


@tool("List habits", "read")
def list_habits(agent):
    """Every daily habit with its current streak, its longest one and the days it was done."""
    return {"habits": [shown(agent, habit.pk) for habit in habits.all_habits(agent.user)]}


@tool("Add a habit", "write", ["name"], name=NAME)
def create_habit(agent, name):
    """Add something to do every day. Mark it with set_habit_done. Up to 50."""
    return shown(agent, habits.create(agent.user, {"name": name})["id"])


@tool("Rename a habit", "write", ["habit_id", "version", "name"], habit_id=HABIT, version=VERSION, name=NAME)
def update_habit(agent, habit_id, version, name):
    """Change a habit's name. Returns the habit before and after."""
    before = shown(agent, habit_id)
    habits.change(agent.user, habit_id, {"name": name}, version)
    return {"before": before, "after": shown(agent, habit_id)}


@tool("Delete a habit", "delete", ["habit_id"], habit_id=HABIT)
def delete_habit(agent, habit_id):
    """Delete a habit with every day it was done. Returns what was removed; create_habit and set_habit_done can bring it back."""
    removed = shown(agent, habit_id)
    habits.remove(agent.user, habit_id)
    return {"removed": removed}


@tool("Mark a habit as done", "write", ["habit_id", "date", "done"], habit_id=HABIT, date=date("The day."),
      done=yes_no("true for done, false for not done."))
def set_habit_done(agent, habit_id, date, done):
    """Mark a habit as done or not done on a day. Says whether it was done before, and returns the habit."""
    before = date.isoformat() in shown(agent, habit_id)["days"]
    habits.set_done(agent.user, habit_id, date, done)
    return {"before": before, "after": done, "habit": shown(agent, habit_id)}
