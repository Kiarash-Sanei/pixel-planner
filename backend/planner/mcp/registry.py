"""How tools are declared, checked and called."""

import contextlib
import datetime
import json
import re
from dataclasses import dataclass, field
from typing import Callable

from django.db import transaction
from django.http import Http404
from jsonschema import Draft202012Validator
from jsonschema.exceptions import best_match

from ..services import agents, jalali
from ..services.problem import Problem

TOOLS = {}
PERMISSION_HELP = agents.PERMISSIONS
NAMES = {name: name.title() for name in PERMISSION_HELP}
CALENDAR = {"enum": ["gregorian", "jalali"], "description": "Calendar of the dates you send. Default: gregorian."}


@dataclass
class Tool:
    name: str
    title: str
    description: str
    needs: tuple
    schema: dict
    dates: tuple
    run: Callable
    read_only: bool
    atomic: bool
    validator: Draft202012Validator = field(repr=False)

    def listed(self):
        return {
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "inputSchema": self.schema,
            "annotations": {"title": self.title, "readOnlyHint": self.read_only, "openWorldHint": False,
                            "destructiveHint": not self.read_only and ("delete" in self.needs or "account" in self.needs),
                            "idempotentHint": self.read_only},
        }


class Images:
    """A result with pictures: base64 strings with their type, and the facts beside them."""

    def __init__(self, facts, *pictures):
        self.facts, self.pictures = facts, pictures


# Parameters


def text(description, **limits):
    return {"type": "string", "description": description, **limits}


def date(description):
    return {"type": "string", "description": f"{description} Like 2026-12-31.", "pattern": r"^\d{4}-\d{2}-\d{2}$", "is": "date"}


def time(description):
    return {"type": "string", "description": f"{description} Local time without a zone, like 2026-12-31T09:00.",
            "pattern": r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$", "is": "time"}


def number(description, **limits):
    return {"type": "integer", "description": description, **limits}


def yes_no(description):
    return {"type": "boolean", "description": description}


def choice(description, *values):
    return {"enum": list(values), "description": description}


def tool(title, needs, required=(), /, read_only=None, atomic=True, **params):
    """Declare a tool. Its name and description come from the function. Atomic ones change nothing if they fail."""
    needs = tuple(needs.split())
    dates = tuple((name, param["is"]) for name, param in params.items() if "is" in param)
    params = {name: {key: value for key, value in param.items() if key != "is"} for name, param in params.items()}

    def declare(function):
        properties = {**params, **({"calendar": CALENDAR} if dates and "calendar" not in params else {})}
        schema = {"type": "object", "properties": properties, "required": list(required), "additionalProperties": False}
        Draft202012Validator.check_schema(schema)
        TOOLS[function.__name__] = Tool(
            function.__name__, title, " ".join(function.__doc__.split()), needs, schema, dates, function,
            read_only if read_only is not None else not {"write", "delete", "account"} & set(needs), atomic, Draft202012Validator(schema))
        return function

    return declare


def allowed(agent):
    return [found for _, found in sorted(TOOLS.items()) if set(found.needs) <= agent.permissions]


def _explain(error):
    where = ".".join(str(part) for part in error.absolute_path)
    if error.validator == "pattern":
        return f"`{where}` must look like {'2026-12-31T09:00' if 'T' in error.validator_value else '2026-12-31'}."
    return f"`{where}`: {error.message}." if where else f"{error.message}."


def read_date(value, calendar):
    try:
        if calendar == "jalali":
            found = jalali.to_gregorian(*map(int, value.split("-")))
        else:
            found = datetime.date.fromisoformat(value)
    except ValueError:
        raise Problem(f"{value} is not a day in the {calendar.title()} calendar.")
    if not 1970 <= found.year <= 2100:
        hint = " For a Jalali date, also send `calendar`: \"jalali\"." if found.year < 1970 and calendar == "gregorian" else ""
        raise Problem(f"Pick a year between 1970 and 2100.{hint}")
    return found


def call(agent, name, arguments):
    """Run a tool for an agent. Returns its answer, or raises a Problem that says what to fix."""
    found = TOOLS[name]
    missing = [NAMES[need] for need in found.needs if not agent.can(need)]
    if missing:
        raise Problem(f"This agent doesn't have the {' and '.join(missing)} permission. "
                      "The user can allow it by connecting the agent again.", 403)
    if error := best_match(found.validator.iter_errors(arguments)):
        raise Problem(_explain(error))
    if "\\u0000" in json.dumps(arguments):
        raise Problem("Text contains an invalid character.")
    given = dict(arguments)
    if found.dates:
        calendar = given.get("calendar", "gregorian") if "calendar" in found.schema["properties"] else "gregorian"
        for key, kind in found.dates:
            if given.get(key) is None:
                continue
            day = read_date(given[key][:10], calendar)
            given[key] = day if kind == "date" else f"{day.isoformat()}{given[key][10:]}"
        if "calendar" not in found.run.__code__.co_varnames[:found.run.__code__.co_argcount]:
            given.pop("calendar", None)
    given = {re.sub("^from$", "first", re.sub("^to$", "last", key)): value for key, value in given.items()}
    try:
        with transaction.atomic() if found.atomic else contextlib.nullcontext():
            answer = found.run(agent, **given)
            if not found.read_only:
                target = next((given[key] for key in ("date", "occurrence", "starts_at", "event_id", "task_id", "book_id", "habit_id", "agent_id") if given.get(key)), "")
                agents.record(agent, name, target)
            return answer
    except Http404:
        raise Problem("There is nothing with that ID.", 404)
