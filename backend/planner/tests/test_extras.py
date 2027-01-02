import copy
import datetime
from unittest import mock

from ..forms import WEEKDAYS
from ..ics import calendar_text
from ..models import Event, Task
from ..services import assistant, books, clock, insights, moods, tasks
from .test_mcp import McpTest

DAY = datetime.timedelta(days=1)


def at(*when):
    """Pretend it is this local time."""
    now = datetime.datetime(*when)
    return mock.patch.multiple(clock, now=lambda user: now, latest_today=lambda: now.date())


class RepeatsTest(McpTest):
    def days(self, first, last):
        return [start[:10] for _, start in self.on(first, last)]

    def test_several_weekdays_and_every_other_week(self):
        self.make(repeat="weekly", weekdays=[4, 0, 2, 0])  # 2026-12-28 is a Monday.
        self.assertEqual(self.days("2026-12-28", "2027-01-05"), ["2026-12-28", "2026-12-30", "2027-01-01", "2027-01-04"])
        Event.objects.all().delete()
        self.make(repeat="weekly", every=2, weekdays=[0, 2], starts_at="2026-12-30T09:00", ends_at="2026-12-30T10:00")
        self.assertEqual(self.days("2026-12-28", "2027-01-28"), ["2026-12-30", "2027-01-11", "2027-01-13", "2027-01-25", "2027-01-27"])

    def test_every_few_days_months_and_years(self):
        for repeat, every, last, wanted in (("daily", 3, "2027-01-05", ["2026-12-28", "2026-12-31", "2027-01-03"]),
                                            ("monthly", 2, "2027-02-27", ["2026-12-28"]), ("yearly", 2, "2026-12-29", ["2026-12-28"])):
            Event.objects.all().delete()
            self.make(repeat=repeat, every=every)
            self.assertEqual(self.days("2026-12-28", last), wanted, repeat)
        self.assertEqual(self.days("2027-12-20", "2027-12-31"), [])
        self.assertEqual(self.days("2028-12-20", "2028-12-31"), ["2028-12-28"])

    def test_bad_repeats(self):
        for bad in ({"every": 0}, {"every": 100}, {"every": "x"}, {"weekdays": [7]}, {"weekdays": ["x"]}, {"weekdays": [1]}):
            self.assertEqual(self.make(repeat="weekly", **bad)[0], 400, bad)
        made = self.make(every=5, weekdays=[0, 1])[1]
        self.assertEqual((made["every"], made["weekdays"]), (1, []))

    def test_moving_a_series_moves_its_weekdays(self):
        event = self.make(repeat="weekly", weekdays=[0, 2])[1]
        path = f"events/{event['id']}/?occurrence=2026-12-30"
        self.call("put", f"events/{event['id']}/done/?occurrence=2026-12-30", {"done": True})
        moved = self.call("put", path, {**event, "starts_at": "2026-12-31T09:00", "ends_at": "2026-12-31T09:30"})[1]
        self.assertEqual((moved["weekdays"], self.days("2026-12-28", "2027-01-08")), ([1, 3], ["2026-12-29", "2026-12-31", "2027-01-05", "2027-01-07"]))
        self.assertEqual(Event.objects.get().done_dates, [datetime.date(2026, 12, 31)])

    def test_removing_the_first_weekday(self):
        event = self.make(repeat="weekly", weekdays=[0, 2])[1]
        status, _ = self.call("put", f"events/{event['id']}/?occurrence=2026-12-30",
                              {**event, "weekdays": [2, 3], "starts_at": "2026-12-30T09:00", "ends_at": "2026-12-30T09:30"})
        self.assertEqual((status, self.days("2026-12-28", "2027-01-08")), (200, ["2026-12-30", "2026-12-31", "2027-01-06", "2027-01-07"]))

    def test_calendar_file(self):
        self.make(repeat="weekly", every=2, weekdays=[0, 2])
        self.assertIn("RRULE:FREQ=WEEKLY;INTERVAL=2;WKST=MO;BYDAY=MO,WE\r\n", calendar_text(Event.objects.all(), "UTC"))

    def test_agents(self):
        made = self.use("create_event", title="Gym", starts_at="2026-12-28T18:00", repeat="weekly", weekdays=["Monday", "Friday"])
        self.assertEqual((made["weekdays"], made["every"]), (["Monday", "Friday"], 1))
        daily = self.use("update_event", event_id=made["id"], version=made["version"], occurrence="2027-01-01", scope="all", repeat="daily")["after"]
        self.assertEqual((daily["weekdays"], daily["repeat"]), ([], "daily"))
        self.assertEqual(len(WEEKDAYS), 7)


class LinkedTaskTest(McpTest):
    def test_link(self):
        task = self.call("post", "tasks/", {"name": "Report", "due": "2026-12-28"})[1]
        event = self.make(task=task["id"])[1]
        self.assertEqual((event["task"], event["task_name"], event["task_done"]), (task["id"], "Report", False))
        self.assertEqual([one["name"] for one in self.use("get_day", date="2026-12-28")["tasks_due"]], ["Report"])
        theirs = Task.objects.create(user=self.other, name="x")
        self.assertEqual(self.make(task=theirs.pk)[0], 400)
        self.call("delete", f"tasks/{task['id']}/")
        self.assertIsNone(self.call("get", "events/?from=2026-12-28&to=2026-12-29")[1]["events"][0]["task"])

    def test_due(self):
        for name, due in (("late", "2026-12-20"), ("now", "2026-12-28"), ("later", "2026-12-29"), ("none", None)):
            self.call("post", "tasks/", {"name": name, "due": due})
        today = datetime.date(2026, 12, 28)
        self.assertEqual([task.name for task in tasks.due_on(self.user, today, today)], ["late", "now"])
        self.assertEqual([task.name for task in tasks.due_on(self.user, today + DAY, today)], ["later"])


class HabitsTest(McpTest):
    def test_streaks(self):
        habit = self.call("post", "habits/", {"name": "Walk"})[1]
        path = f"habits/{habit['id']}/"
        with at(2027, 1, 2, 10):
            for day in ("2026-12-20", "2026-12-21", "2026-12-22", "2026-12-31", "2027-01-01"):
                found = self.call("put", f"{path}days/{day}/", {"done": True})[1]
            self.assertEqual((found["streak"], found["best"]), (2, 3))
            self.assertEqual(self.call("put", f"{path}days/2027-01-01/", {"done": False})[1]["streak"], 0)
            self.assertEqual(self.call("put", f"{path}days/2027-01-03/", {"done": True})[0], 400)
        self.assertEqual(self.call("put", f"{path}days/2026-12-20/", {"done": "x"})[0], 400)
        self.assertEqual(self.call("put", path, {"name": ""})[0], 400)
        self.assertEqual(self.call("put", path, {"name": "Run"})[1]["name"], "Run")
        self.client.force_login(self.other)
        for method, where, body in (("put", path, {"name": "x"}), ("delete", path, None), ("put", f"{path}days/2026-12-20/", {"done": True})):
            self.assertEqual(self.call(method, where, body)[0], 404)
        self.assertEqual(self.call("get", "habits/")[1], {"habits": []})

    def test_agents(self):
        made = self.use("create_habit", name="Walk")
        marked = self.use("set_habit_done", habit_id=made["id"], date="2026-12-28", done=True)
        self.assertEqual((marked["before"], marked["after"], marked["habit"]["days"]), (False, True, ["2026-12-28"]))
        self.assertEqual(self.use("update_habit", habit_id=made["id"], version=made["version"], name="Run")["after"]["name"], "Run")
        self.assertEqual(self.use("delete_habit", habit_id=made["id"])["removed"]["days"], ["2026-12-28"])


class PaceTest(McpTest):
    def test_pace_and_target(self):
        book = self.call("post", "books/", {"name": "Dune", "pages": 300, "target": "2027-01-11"})[1]
        for day, page in (("2026-12-28", 100), ("2026-12-30", 120), ("2027-01-02", 150)):
            self.call("put", f"books/{book['id']}/days/{day}/", {"page": page})
        with at(2027, 1, 2, 10):
            found = books.all_json(self.user)[0]
        self.assertEqual(found["pace"], {"per_day": 10.0, "finish": "2027-01-17"})
        self.assertEqual(found["needed_per_day"], 15)
        with at(2027, 3, 1, 10):
            found = books.all_json(self.user)[0]
        self.assertEqual((found["pace"], found["needed_per_day"]), (None, None))


class LookingBackTest(McpTest):
    def test_search(self):
        self.make(title="Dentist")
        self.call("post", "tasks/", {"name": "Call dentist"})
        self.use("write_diary", date="2026-12-29", text="The dentist was kind")
        self.use("write_reflection", date="2026-12-30", text="Less dentist")
        found = self.call("post", "search/", {"query": "DENTIST"})[1]
        self.assertEqual([match["type"] for match in found["matches"]], ["diary", "event", "reflection", "task"])
        self.assertEqual(self.use("search", self.connect("read"), query="dentist")["total"], 2)
        self.assertEqual(self.use("search", query="dentist", **{"from": "2026-12-29"})["total"], 1)
        for bad in ("x", None, 5, "x" * 101):
            self.assertEqual(self.call("post", "search/", {"query": bad})[0], 400)
        self.client.force_login(self.other)
        self.assertEqual(self.call("post", "search/", {"query": "dentist"})[1]["total"], 0)

    def test_earlier_years(self):
        moods.save_days(self.user, {"2025-01-02": {"mood": 5, "tags": ["work"]}, "2025-01-03": {"mood": 1}})
        self.make(title="Birthday", repeat="yearly", starts_at="2024-01-02T10:00", ends_at="2024-01-02T11:00")
        self.use("write_diary", date="2024-01-02", text="secret page")
        found = self.call("get", "memories/2027-01-02/")[1]["years"]
        self.assertEqual([(year["years_ago"], len(year["events"]), year["mood"] and year["mood"]["mood"]) for year in found], [(1, 1, None), (2, 1, 5), (3, 1, None)])
        self.assertIn("secret", found[2]["diary"])
        self.assertNotIn("secret", str(self.use("get_earlier_years", self.connect("read"), date="2027-01-02")))
        self.assertEqual(self.call("get", "memories/2028-02-29/")[0], 200)

    def test_review(self):
        self.call("put", "profile/zone/", {"time_zone": "Asia/Tehran"})
        moods.save_days(self.user, {"2026-12-28": {"mood": 4}, "2027-01-03": {"mood": 2}, "2026-12-27": {"mood": 5}})
        for done_at, name in ((datetime.datetime(2026, 12, 27, 21), "in"), (datetime.datetime(2026, 12, 27, 20), "before")):
            Task.objects.create(user=self.user, name=name, done_at=done_at)  # Monday starts at 20:30 UTC in Tehran.
        with at(2027, 1, 3, 12):
            found = self.call("get", "reviews/2026-12-31/")[1]
            self.assertEqual((found["from"], found["to"], found["this_week"]["average_mood"], found["week_before"]["average_mood"]), ("2026-12-28", "2027-01-03", 3.0, 5.0))
            self.assertEqual((found["this_week"]["tasks_done"], found["week_before"]["tasks_done"]), (["in"], ["before"]))
        self.assertEqual(self.call("put", "reviews/2026-12-31/", {"text": "Good", "base": ""})[1], {"text": "Good"})
        self.assertEqual(self.call("put", "reviews/2026-12-28/", {"text": "x", "base": ""})[0], 409)
        self.assertNotIn("reflection", self.use("get_review", self.connect("read"), date="2026-12-31"))
        self.assertEqual(self.use("write_reflection", date="2027-01-03", text="")["before"], "Good")

    def test_patterns_wait_for_enough_days(self):
        today = datetime.date(2027, 1, 2)
        with at(2027, 1, 2, 12):
            moods.save_days(self.user, {str(today - DAY * n): {"mood": 5 if n % 2 else 2, "tags": ["sun"] if n % 2 else []} for n in range(18)})
            self.assertNotIn("tag-sun", [item["key"] for item in insights.find(self.user)])
            moods.save_days(self.user, {str(today - DAY * n): {"mood": 5 if n % 2 else 2, "tags": ["sun"] if n % 2 else []} for n in range(20)})
            found = next(item for item in insights.find(self.user) if item["key"] == "tag-sun")
        self.assertEqual((found["ready"], found["clear"], [(group["count"], group["value"]) for group in found["groups"]]), (True, True, [(10, 5.0), (10, 2.0)]))
        self.assertIn("5", insights.sentence(found))


class BackupTest(McpTest):
    def fill(self):
        first = self.call("post", "tasks/", {"name": "First"})[1]["id"]
        second = self.call("post", "tasks/", {"name": "Second", "waits_for": [first], "due": "2027-01-05"})[1]["id"]
        self.call("put", f"tasks/{first}/done/", {"done": True})
        series = self.make(repeat="weekly", weekdays=[0, 2], every=2, task=second, part_of_date=True)[1]
        self.call("put", f"events/{series['id']}/done/?occurrence=2026-12-28", {"done": True})
        self.call("delete", f"events/{series['id']}/?scope=this&occurrence=2026-12-30")
        moods.save_days(self.user, {"2026-12-28": {"mood": 4, "tags": ["work"], "note": "سلام"}})
        self.use("write_diary", date="2026-12-28", text="**hi**")
        self.use("set_date_plan", date="2026-12-28", person="Sam", description="Cinema")
        self.call("put", "sleep/2026-12-28/", {"minutes": 400})
        self.call("put", "reviews/2026-12-28/", {"text": "Fine", "base": ""})
        book = self.call("post", "books/", {"name": "Dune", "pages": 300, "target": "2027-02-01"})[1]["id"]
        self.call("put", f"books/{book}/days/2026-12-28/", {"page": 30})
        habit = self.call("post", "habits/", {"name": "Walk"})[1]["id"]
        self.call("put", f"habits/{habit}/days/2026-12-28/", {"done": True})
        self.call("put", "profile/", {"name": "Kia", "nickname": "K"})

    def same(self, data):
        """Without what changes each time: the time and the tasks' IDs."""
        data = copy.deepcopy(data)
        data.pop("exported_at")
        names = {task["id"]: task["name"] for task in data["tasks"]}
        for task in data["tasks"]:
            task["waits_for"] = [names[other] for other in task["waits_for"]]
            del task["id"]
        for event in data["events"]:
            event["task"] = names.get(event["task"])
        return data

    def test_round_trip(self):
        self.fill()
        data = self.call("get", "everything/")[1]
        self.make(title="Later")
        status, body = self.call("put", "everything/", data)
        self.assertEqual((status, set(body["restored"].values())), (200, {1, 2}))
        self.assertEqual(self.same(self.call("get", "everything/")[1]), self.same(data))
        self.client.force_login(self.other)
        self.assertEqual(self.call("put", "everything/", data)[0], 200)
        self.assertEqual(self.same(self.call("get", "everything/")[1]), self.same(data))
        self.assertEqual(Task.objects.filter(user=self.user).count(), 2)

    def test_a_broken_file_changes_nothing(self):
        self.fill()
        data = self.call("get", "everything/")[1]
        for change in ({"app": "x"}, {"version": 2}, {"moods": {"x": {}}}, {"moods": []}, {"diary": {"2026-12-28": 5}}, {"tasks": None}, {"habits": [{}]},
                       {"tasks": [{"id": 1, "name": "a", "due": None, "done_at": None, "waits_for": [1]}]}, {"events": [{"title": "x"}]},
                       {"books": [{"name": "x", "pages": 5, "days": {"2026-12-28": 9}}]}, {"sleep": {"2026-12-28": -1}}, {"profile": {}},
                       {"profile": {"name": "", "nickname": "", "avatar": "!"}}):
            self.assertEqual(self.call("put", "everything/", {**data, **change})[0], 400, change)
            self.assertEqual(self.same(self.call("get", "everything/")[1]), self.same(data))

    def test_agents(self):
        self.fill()
        data = self.use("export_everything")
        self.assertIn("Ask the user", self.refused("restore_everything", data=data, confirm=False))
        self.assertEqual(self.use("restore_everything", data=data, confirm=True)["before"]["moods"], data["moods"])


class AssistantTest(McpTest):
    def kinds(self):
        return {message["kind"]: message["text"] for message in assistant.messages(self.user)}

    def test_morning(self):
        self.make(starts_at="2027-01-05T09:00", ends_at="2027-01-05T14:00")
        self.make(starts_at="2027-01-05T17:00", ends_at="2027-01-05T18:00")
        self.call("post", "tasks/", {"name": "Pay", "due": "2027-01-04"})
        with at(2027, 1, 5, 8):
            self.assertEqual(self.kinds(), {"plan": "6 hours planned today and 1 task is late. You're free from 14:00 to 17:00."})
            shown = assistant.state(self.user)["messages"][0]
            self.assertEqual(assistant.dismiss(self.user, shown["key"])["messages"], [])
        with at(2027, 1, 6, 8):
            self.assertIn("plan", self.kinds())
            assistant.change(self.user, {"quiet": ["plan"]})
            self.assertEqual(self.kinds(), {})
            self.assertEqual(assistant.change(self.user, {"on": False, "quiet": []})["messages"], [])

    def test_evening_blockers_and_memories(self):
        first = self.call("post", "tasks/", {"name": "Plan"})[1]["id"]
        for name in "ab":
            self.call("post", "tasks/", {"name": name, "waits_for": [first]})
        moods.save_days(self.user, {"2026-01-05": {"mood": 5, "tags": ["friends"]}})
        with at(2027, 1, 5, 20):
            found = self.kinds()
        self.assertIn("is holding up 2 other tasks", found["blockers"])
        self.assertEqual(found["evening"], "Today's mood isn't logged yet.")
        self.assertIn("1 year ago today, your mood was great, tagged", found["memories"])

    def test_quiet_when_there_is_nothing(self):
        with at(2027, 1, 5, 9):
            self.assertEqual(self.kinds(), {})

    def test_every_action_gets_a_comment(self):
        self.fill = BackupTest.fill.__get__(self)
        self.fill()
        ids = {"event": Event.objects.first().pk, "task": Task.objects.last().pk, "book": self.user.books.get().pk, "readi": self.user.books.get().pk,
               "habit": self.user.habits.get().pk}
        with at(2026, 12, 28, 12):
            for action in assistant.ACTIONS:
                item = next((pk for kind, pk in ids.items() if action.startswith(kind)), None)
                for query in (f"action={action}", f"action={action}&id={item or 1}&date=2026-12-28", f"action={action}&id=999999&date=2026-12-28"):
                    status, body = self.call("get", f"assistant/comment/?{query}")
                    self.assertEqual((status, set(body)), (200, {"text", "face"}), query)
                    for private in ("Sam", "Cinema", "Fine", "hi<"):
                        self.assertNotIn(private, body["text"])
            self.assertEqual(self.call("get", "assistant/comment/?action=x")[0], 400)
            self.assertIn("Done!", assistant.comment(self.user, "event_done", ids["event"], datetime.date(2026, 12, 28))["text"])
        self.assertIn("Private", self.refused("get_comment", self.connect("read"), action="diary_saved"))

    def test_settings(self):
        self.assertEqual(self.call("put", "assistant/", {"quiet": ["nope"]})[0], 400)
        self.assertEqual(self.call("put", "assistant/", {"on": "x"})[0], 400)
        changed = self.use("set_assistant", on=False)
        self.assertEqual((changed["before"]["on"], changed["after"]["on"]), (True, False))
        self.assertEqual(self.use("dismiss_message", key="a")["dismissed"], "a")
        self.client.force_login(self.other)
        self.assertTrue(self.call("get", "assistant/")[1]["on"])


class MainCalendarTest(McpTest):
    def test_switch_and_back(self):
        self.assertEqual(self.call("put", "profile/calendar/", {"main_calendar": "jalali"})[1]["main_calendar"], "jalali")
        self.assertEqual(self.call("get", "me/")[1]["main_calendar"], "jalali")
        self.assertEqual(self.call("put", "profile/calendar/", {"main_calendar": "lunar"})[0], 400)
        changed = self.use("update_profile", main_calendar="gregorian")
        self.assertEqual((changed["before"]["main_calendar"], changed["after"]["main_calendar"]), ("jalali", "gregorian"))

    def test_this_day_follows_it(self):
        # 1 Farvardin was 20 March in 2024 (1403) and 21 March in 2025 (1404).
        for day in ("2024-03-20", "2024-03-21"):
            self.assertLess(self.call("put", f"days/{day}/", {"entry": {"mood": 4, "tags": [], "note": ""}, "base": None})[0], 300)
        years = lambda: [year["date"] for year in self.call("get", "memories/2025-03-21/")[1]["years"]]
        self.assertEqual(years(), ["2024-03-21"])
        self.call("put", "profile/calendar/", {"main_calendar": "jalali"})
        self.assertEqual(years(), ["2024-03-20"])

    def test_pixel_says_dates_in_it(self):
        task = self.call("post", "tasks/", {"name": "Report", "due": "2030-01-05", "waits_for": []})[1]
        said = lambda: self.call("get", f"assistant/comment/?action=task_added&id={task['id']}")[1]["text"]
        self.assertIn("Saturday, 5 January 2030", said())
        self.call("put", "profile/calendar/", {"main_calendar": "jalali"})
        self.assertIn("Saturday, 16 Dey 1408", said())

    def test_year_image_of_a_jalali_year(self):
        self.assertEqual(self.use("get_year_image", year=1405, calendar="jalali")["calendar"], "jalali")
        self.assertIn("out of range", self.refused("get_year_image", year=1405))
