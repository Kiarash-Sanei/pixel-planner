"""Everything the site can do, an agent can do too. A new route, field or button fails here until it has a tool."""

import json
import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from .. import urls
from ..forms import BookForm, DatePlanForm, EventForm, HabitForm, ProfileForm, TaskForm
from ..mcp import registry
from ..services import agents
from .test_mcp import McpTest

OWN = "agents connect and are approved here"  # Routes about connecting agents, which need no tool.
ROUTES = {
    "me/": "get_profile",
    "login/": OWN,
    "logout/": "disconnect_agent",
    "profile/": "update_profile",
    "profile/zone/": "update_profile",
    "profile/calendar/": "update_profile",
    "profile/avatar/": "get_profile set_avatar remove_avatar",
    "profile/password/": "change_password",
    "calendar/": "get_calendar_link set_calendar_link remove_calendar_link",
    "calendar/<str:token>/": "get_calendar_file",
    "days/": "list_moods save_moods clear_moods",
    "days/<date:date>/": "set_mood delete_mood",
    "diary/<date:date>/": "get_diary write_diary delete_diary",
    "dates/": "list_date_plans",
    "dates/<date:date>/": "set_date_plan delete_date_plan",
    "events/": "list_events create_event",
    "events/<int:event_id>/": "get_event update_event delete_event",
    "events/<int:event_id>/done/": "set_event_done",
    "hours/": "get_hours",
    "tasks/": "list_tasks create_task",
    "tasks/<int:task_id>/": "update_task delete_task",
    "tasks/<int:task_id>/done/": "set_task_done",
    "sleep/": "list_sleep",
    "sleep/<date:date>/": "set_sleep reset_sleep",
    "books/": "list_books create_book",
    "books/<int:book_id>/": "get_book update_book delete_book",
    "books/<int:book_id>/days/<date:date>/": "log_reading delete_reading",
    "habits/": "list_habits create_habit",
    "habits/<int:habit_id>/": "update_habit delete_habit",
    "habits/<int:habit_id>/days/<date:date>/": "set_habit_done",
    "search/": "search",
    "memories/<date:date>/": "get_earlier_years",
    "patterns/": "get_patterns",
    "reviews/<date:date>/": "get_review write_reflection",
    "everything/": "export_everything restore_everything",
    "assistant/": "get_assistant set_assistant",
    "assistant/dismiss/": "dismiss_message",
    "assistant/comment/": "get_comment",
    "agents/": "list_connected_agents",
    "agents/<int:agent_id>/": "disconnect_agent",
    **dict.fromkeys(["oauth/register/", "oauth/approval/", "oauth/token/", "oauth/revoke/", "mcp/", "mcp"], OWN),
}
NEW = {"convert_date"}  # Not on the site.
FROM_SEVERAL = {"get_context", "get_day", "get_calendar", "get_stats", "get_year_image"}  # The site works these out itself.

CONTROLS = {
    "get_calendar": ["Previous year", "Next year", "Year", "Previous month", "Next month", "Month", "Calendar view", "Year in Pixels,",
                     "Monthly mood calendar", "Filter by mood", "Show all"],
    "get_day": ["Open today", "Previous day", "Next day", "Pick date", "Today", "Day timeline"],
    "get_year_image": ["Year PNG"],
    "get_stats": ["Logged", "Day streak", "Average", "Top tag", "Serious done", "Fun done"],
    "get_calendar_link": ["Google Calendar", "Copy link"],
    "set_calendar_link": ["Which events?", "From", "To", "Add to Google Calendar", "Save dates only"],
    "remove_calendar_link": ["Turn off link"],
    "set_mood": ["Mood rating", "Add a short tag", "Add", "One-line note (optional)", "Save"],
    "delete_mood": ["Remove"],
    "get_diary": ["Diary", "Try again"],
    "write_diary": ["Formatting", "Bold", "Italic", "Underline", "Strikethrough", "Heading", "Small heading", "Bulleted list",
                    "Numbered list", "Quote", "Emoji", "Choose an emoji", "Undo", "Redo"],
    "create_event": ["+ New event", "+ Add to the date", "Title", "Kind of event", "Part of the date", "Starts", "Ends", "Repeat",
                     "Until (optional)", "Repeat every", "For task (optional)", "Plan it", "Location", "Description"],
    "update_event": ["This event only", "All events in the series"],
    "delete_event": ["Delete"],
    "set_event_done": ["Done", "Mark as done", "Mark as not done"],
    "set_date_plan": ["Make this a date", "Date with", "About this date", "Save date", "Edit date"],
    "delete_date_plan": ["Remove date"],
    "get_profile": ["Profile"],
    "update_profile": ["Edit profile", "Name", "Nickname", "Switch to Jalali", "Switch to Gregorian"],
    "set_avatar": ["Picture", "Add picture", "Change picture"],
    "remove_avatar": ["Remove picture"],
    "change_password": ["Change password", "Current password", "New password", "New password again"],
    "list_connected_agents": ["Connected agents"],
    "disconnect_agent": ["Disconnect", "Log out"],
    "get_context": ["Help"],
    "clear_moods": ["Clear all moods"],
    "list_tasks": ["Show other tasks", "Show only due tasks"],
    "set_task_done": ["Finish task"],
    "create_habit": ["+ New habit", "Habit name"],
    "update_habit": ["Edit habit"],
    "set_habit_done": ["Habits"],
    "get_review": ["Previous week", "Next week", "This week"],
    "write_reflection": ["Your thoughts on this week", "Save thoughts"],
    "get_earlier_years": ["Read diary", "Hide diary"],
    "search": ["Search", "Search everything"],
    "get_assistant": ["Pixel, your assistant", "Messages from Pixel"],
    "set_assistant": ["Show or hide Pixel"],
    "dismiss_message": ["Dismiss"],
    "export_everything": ["Export and restore", "Export everything"],
    "restore_everything": ["File to restore", "Replace everything"],
    "create_task": ["+ New task", "Task", "Due (optional)", "Waits for"],
    "create_book": ["+ New book", "Book name", "Number of pages", "Finish by (optional)"],
    "update_book": ["Edit book"],
    "log_reading": ["Day", "Page reached", "Save progress"],
    "delete_reading": ["Remove day"],
    "set_sleep": ["Correct sleep", "Add sleep", "Hours slept", "Minutes", "Save sleep"],
    "reset_sleep": ["Calculate from events"],
}
CONNECTING = ["Log in", "Username", "Password", "Copy address", "Create a token", "Agent name", "Works for", "Create token", "Copy token",
              "Connect an agent", "Allow"]
SCREEN_ONLY = ["Pages", "Close", "Cancel", "Logging in…", "Days", "Time", "Hour", "Minute", "Clear"]


class CoverageTest(SimpleTestCase):
    def test_every_route_has_a_tool(self):
        self.assertEqual(sorted({str(route.pattern) for route in urls.urlpatterns}), sorted(ROUTES))
        named = {tool for tools in ROUTES.values() if tools != OWN for tool in tools.split()}
        self.assertEqual(sorted(named | NEW | FROM_SEVERAL), sorted(registry.TOOLS))

    def test_every_form_field_has_an_input(self):
        for form, tools in ((EventForm, ["create_event", "update_event"]), (DatePlanForm, ["set_date_plan"]), (ProfileForm, ["update_profile"]),
                            (TaskForm, ["create_task", "update_task"]), (BookForm, ["create_book", "update_book"]),
                            (HabitForm, ["create_habit", "update_habit"])):
            for tool in tools:
                self.assertLessEqual(set(form.base_fields), set(registry.TOOLS[tool].schema["properties"]), tool)

    def test_every_control_has_a_tool(self):
        self.assertLessEqual(set(CONTROLS), set(registry.TOOLS))
        known = {label for labels in CONTROLS.values() for label in labels} | set(CONNECTING) | set(SCREEN_ONLY)
        folder = Path(settings.BASE_DIR).parent / "frontend/src"
        found = {}
        for file in [*folder.rglob("*.tsx")]:
            for label in labels_in(file.read_text()):
                found.setdefault(label, file.name)
        self.assertGreater(len(found), 60)
        self.assertEqual({label: file for label, file in found.items() if label not in known}, {})

    def test_every_tool_explains_itself(self):
        for name, tool in registry.TOOLS.items():
            self.assertGreater(len(tool.description), 20, name)
            for key, field in tool.schema["properties"].items():
                self.assertTrue(field.get("description"), f"{name}.{key}")


def labels_in(code):
    """Names of the buttons and fields in a component, as far as they are written out."""
    for label in re.findall(r"""(?:aria-label|label)=(?:\{?["'`])([^"'`{}$]+)["'`]""", code):
        yield label.strip()
    yield from re.findall(r"\blabel: '([A-Z][^']*)'", code)
    for label in re.findall(r"<label[^>]*>([A-Z][^<{]*)", code):
        yield label.strip()
    for body in re.findall(r"<button\b(?:=>|[^>])*>(.*?)</button>", code, re.S):
        plain = re.sub(r"<[^>]*>", " ", body)
        written = re.findall(r"'([^']+)'", plain) if "{" in plain else [plain]
        for label in written:
            label = " ".join(label.split())
            if re.match(r"[+A-Z]", label) and "=" not in label:
                yield label


SAMPLE = {
    "date": "2026-12-28", "from": "2026-12-28", "to": "2026-12-29", "year": 2026, "query": "secret", "event_id": 1, "version": "x", "text": "x",
    "title": "x", "starts_at": "2026-12-28T09:00", "done": True, "confirm": True, "events": "all", "image": "x", "current": "x", "new": "x", "agent_id": 1,
    "task_id": 1, "book_id": 1, "name": "x", "pages": 10, "page": 1, "minutes": 420, "habit_id": 1, "key": "x", "action": "profile_changed", "data": {},
}


class PermissionTest(McpTest):
    def test_every_tool_is_refused_without_each_permission(self):
        limited = {need: self.connect(*[name for name in agents.PERMISSIONS if name != need]) for need in agents.PERMISSIONS}
        for name, tool in registry.TOOLS.items():
            arguments = {key: SAMPLE[key] for key in tool.schema["required"]}
            for need in tool.needs:
                self.assertIn(f"{need.title()} permission", self.refused(name, limited[need], **arguments), name)

    def test_private_text_never_leaks(self):
        self.use("write_diary", date="2026-12-28", text="secret diary")
        self.use("set_date_plan", date="2026-12-28", person="secret Sam", description="secret place")
        self.use("create_event", title="Film", starts_at="2026-12-28T19:00", part_of_date=True)
        book = self.use("create_book", name="Dune", pages=10)
        token = self.connect("read", "write", "delete", "account")
        for name, tool in registry.TOOLS.items():
            if not tool.read_only or "private" in tool.needs:
                continue
            arguments = {key: SAMPLE[key] for key in tool.schema["required"]}
            if name == "get_event":
                arguments["event_id"] = self.user.events.get().pk
            if name == "get_book":
                arguments["book_id"] = book["id"]
            status, body = self.send("tools/call", {"name": name, "arguments": arguments}, token)
            answer = json.dumps(body)
            self.assertFalse(body["result"]["isError"], (name, body))
            for hidden in ("secret diary", "secret Sam", "secret place", "part_of_date"):
                if hidden == "part_of_date" and name == "get_context":
                    continue
                self.assertNotIn(hidden, answer, name)

    def test_other_users_things_are_not_found(self):
        event = self.use("create_event", title="Mine", starts_at="2026-12-28T19:00")
        token = self.connect(user=self.other)
        for name, extra in (("get_event", {}), ("update_event", {"version": event["version"], "title": "x"}), ("delete_event", {}), ("set_event_done", {"done": True})):
            self.assertIn("nothing with that ID", self.refused(name, token, event_id=event["id"], **extra))
        self.assertEqual(self.use("search", token, query="Mine")["total"], 0)
