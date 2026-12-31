import datetime
import json

from ..models import AgentAction
from ..services import clock
from .test_mcp import McpTest


class WriteTest(McpTest):
    def test_moods(self):
        made = self.use("set_mood", date="2026-12-28", mood="Good", tags=["exercise", "Gym"], note="hi")
        self.assertIsNone(made["before"])
        self.assertEqual(self.call("get", "days/")[1]["days"], {"2026-12-28": {"mood": 4, "tags": ["move", "Gym"], "note": "hi"}})
        changed = self.use("set_mood", date="1405-10-07", calendar="jalali", mood="Great")
        self.assertEqual((changed["after"]["mood"], changed["after"]["note"], changed["before"]["mood"]), ("Great", "hi", "Good"))
        self.assertIn("mood", self.refused("set_mood", date="2026-12-27", note="no mood yet"))
        self.assertIn("twice", self.refused("set_mood", date="2026-12-28", tags=["Exercise", "move"]))
        tomorrow = clock.today(self.user) + datetime.timedelta(days=1)
        self.assertIn("hasn't come yet", self.refused("set_mood", date=str(tomorrow), mood="Good"))
        removed = self.use("delete_mood", date="2026-12-28")["removed"]
        self.assertEqual((removed["mood"], removed["tags"]), ("Great", ["Exercise", "Gym"]))
        self.assertIn("no mood", self.refused("delete_mood", date="2026-12-28"))

    def test_many_moods(self):
        self.assertEqual(self.use("save_moods", days=[{"date": "2026-12-01", "mood": "Low"}, {"date": "2026-12-02", "mood": "Calm", "tags": ["Rest"]}]), {"saved": 2})
        self.assertIn("true", self.refused("clear_moods", confirm=False).lower())
        cleared = self.use("clear_moods", confirm=True)
        self.assertEqual((cleared["cleared"], self.call("get", "days/")[1]["days"]), (2, {}))
        self.assertEqual(self.use("save_moods", restore_code=cleared["restore_code"]), {"restored": 2})
        self.assertEqual(self.call("get", "days/")[1]["days"]["2026-12-02"], {"mood": 3, "tags": ["rest"], "note": ""})
        self.assertIn("either", self.refused("save_moods"))
        self.assertIn("twice", self.refused("save_moods", days=[{"date": "2026-12-01", "mood": "Low"}] * 2))

    def test_diary(self):
        first = self.use("write_diary", date="2026-12-28", text="# Snow 🎉\n\nSo **much** <u>of</u> it\n\n- one\n- two")
        self.assertEqual(first["after"], "<h2>Snow 🎉</h2><p>So <strong>much</strong> <u>of</u> it</p><ul><li>one</li><li>two</li></ul>")
        self.assertEqual(self.call("get", "diary/2026-12-28/")[1]["text"], first["after"])
        second = self.use("write_diary", date="2026-12-28", text="1 < 2\nsame\n\nnew", format="plain")
        self.assertEqual(second["after"], first["after"] + "<p>1 &lt; 2<br>same</p><p>new</p>")
        third = self.use("write_diary", date="2026-12-28", text='<p>x</p><script>alert(1)</script>', format="html", mode="replace")
        self.assertEqual(third["after"], "<p>x</p>")
        undone = self.use("write_diary", date="2026-12-28", text=third["before"], format="html", mode="replace")
        self.assertEqual(undone["after"], second["after"])
        self.assertIn("nothing", self.refused("write_diary", date="2026-12-28", text="  "))
        self.assertEqual(self.use("delete_diary", date="2026-12-28")["removed"], second["after"])
        self.assertIn("no diary", self.refused("delete_diary", date="2026-12-28"))

    def test_single_event(self):
        made = self.use("create_event", title="Review", starts_at="2026-12-28T09:00", kind="serious", location="Room 2")
        self.assertEqual((made["ends_at"], made["repeat"]), ("2026-12-28T10:00", "none"))
        moved = self.use("update_event", event_id=made["id"], version=made["version"], starts_at="2026-12-28T12:00")
        self.assertEqual((moved["after"]["ends_at"], moved["after"]["title"], moved["after"]["location"]), ("2026-12-28T13:00", "Review", "Room 2"))
        self.assertIn("changed somewhere else", self.refused("update_event", event_id=made["id"], version=made["version"], title="Old"))
        done = self.use("set_event_done", event_id=made["id"], done=True)
        self.assertEqual((done["done"], self.call("get", "hours/?from=2026-12-28&to=2026-12-29")[1]["hours"]), (True, {"2026-12-28": {"serious": 60, "fun": 0}}))
        self.assertIn("end after", self.refused("update_event", event_id=made["id"], version=done["version"], ends_at="2026-12-28T08:00"))
        removed = self.use("delete_event", event_id=made["id"])["removed"]
        self.assertEqual((removed["title"], self.on("2026-12-01", "2026-12-31")), ("Review", []))

    def test_jalali_times(self):
        made = self.use("create_event", title="Nowruz", starts_at="1406-01-01T10:00", repeat="yearly", repeat_until="1409-01-01", calendar="jalali")
        self.assertEqual((made["starts_at"], made["repeat_until"]), ("2027-03-21T10:00", "2030-03-21"))

    def test_series_needs_a_scope(self):
        made = self.use("create_event", title="Gym", starts_at="2026-12-28T18:00", ends_at="2026-12-28T19:00", repeat="daily", kind="fun")
        for tool, extra in [("update_event", {"version": made["version"], "title": "Run"}), ("delete_event", {})]:
            self.assertIn("scope", self.refused(tool, event_id=made["id"], **extra))
            self.assertIn("scope", self.refused(tool, event_id=made["id"], occurrence="2026-12-29", **extra))
            self.assertIn("no longer exists", self.refused(tool, event_id=made["id"], occurrence="2026-12-01", scope="all", **extra))
        one = self.use("update_event", event_id=made["id"], version=made["version"], occurrence="2026-12-29", scope="this", title="Run")
        self.assertEqual((one["before"]["starts_at"], one["after"]["repeat"], one["after"]["id"] != made["id"]), ("2026-12-29T18:00", "none", True))
        self.assertIn("scope", self.refused("update_event", event_id=made["id"], version=self.use("get_event", event_id=made["id"])["version"],
                                            occurrence="2026-12-30", scope="this", repeat="weekly"))
        self.assertIn("occurrence", self.refused("set_event_done", event_id=made["id"], done=True))
        self.use("set_event_done", event_id=made["id"], occurrence="2026-12-30", done=True)
        self.use("delete_event", event_id=made["id"], occurrence="2026-12-31", scope="this")
        self.assertEqual(self.on("2026-12-28", "2027-01-02"),
                         [("Gym", "2026-12-28T18:00"), ("Run", "2026-12-29T18:00"), ("Gym", "2026-12-30T18:00"), ("Gym", "2027-01-01T18:00")])
        version = self.use("get_event", event_id=made["id"])["version"]
        stopped = self.use("update_event", event_id=made["id"], version=version, occurrence="2026-12-30", scope="all", repeat_until="2026-12-30")
        self.assertEqual(stopped["after"]["repeat_until"], "2026-12-30")
        self.assertEqual(self.use("delete_event", event_id=made["id"], occurrence="2026-12-28", scope="all")["removed"]["done_dates"], ["2026-12-30"])
        self.assertEqual(self.on("2026-12-01", "2027-01-31"), [("Run", "2026-12-29T18:00")])

    def test_dates(self):
        self.assertIn("with", self.refused("set_date_plan", date="2026-12-31"))
        made = self.use("set_date_plan", date="2026-12-31", person="Sam", description="Cinema")["after"]
        self.use("create_event", title="Film", starts_at="2026-12-31T19:00", kind="fun", part_of_date=True)
        self.assertIn("version", self.refused("set_date_plan", date="2026-12-31", person="Alex"))
        changed = self.use("set_date_plan", date="2026-12-31", description="Dinner", version=made["version"])["after"]
        self.assertEqual((changed["person"], changed["description"], changed["events"][0]["title"]), ("Sam", "Dinner", "Film"))
        self.assertIn("changed somewhere else", self.refused("set_date_plan", date="2026-12-31", person="Alex", version=made["version"]))
        self.assertEqual(self.use("delete_date_plan", date="2026-12-31")["removed"]["person"], "Sam")
        self.assertEqual(self.on("2026-12-31", "2027-01-01"), [("Film", "2026-12-31T19:00")])

    def test_part_of_date_needs_private(self):
        token = self.connect("read", "write", "delete")
        self.assertIn("Private", self.refused("create_event", token, title="x", starts_at="2026-12-31T19:00", part_of_date=True))
        self.assertNotIn("part_of_date", self.use("create_event", token, title="x", starts_at="2026-12-31T19:00"))
        for name in ("write_diary", "delete_diary", "set_date_plan", "delete_date_plan"):
            extra = {"text": "x"} if name == "write_diary" else {}
            self.assertIn("Private", self.refused(name, token, date="2026-12-31", **extra))

    def test_activity_names_no_text(self):
        self.use("write_diary", date="2026-12-28", text="My secret")
        self.use("set_mood", date="2026-12-28", mood="Good", note="Secret note")
        self.use("get_day", date="2026-12-28")
        self.refused("delete_mood", date="2026-12-01")
        actions = self.call("get", "agents/")[1]["actions"]
        self.assertEqual([(a["agent"], a["tool"], a["target"]) for a in actions],
                         [("Test agent", "set_mood", "2026-12-28"), ("Test agent", "write_diary", "2026-12-28")])
        self.assertNotIn("ecret", json.dumps(list(AgentAction.objects.values()), default=str))

    def test_same_result_as_the_site(self):
        """Do each thing on the site as one user and with tools as another, then compare what was stored."""
        self.make(title="A", repeat="daily", kind="fun")
        theirs = self.on("2026-12-28", "2026-12-29")
        event = self.call("get", "events/?from=2026-12-28&to=2026-12-29")[1]["events"][0]
        body = {key: event[key] for key in ("description", "location", "kind", "part_of_date", "repeat", "repeat_until")}
        self.call("put", f"events/{event['id']}/?occurrence=2026-12-29&scope=this", {**body, "title": "B", "starts_at": "2026-12-29T10:00", "ends_at": "2026-12-29T10:30"})
        self.call("put", f"events/{event['id']}/done/?occurrence=2026-12-30", {"done": True})
        self.call("put", f"events/{event['id']}/?occurrence=2026-12-30&scope=all", {**body, "title": "C", "starts_at": "2026-12-30T11:00", "ends_at": "2026-12-30T11:30"})
        self.call("delete", f"events/{event['id']}/?occurrence=2026-12-31&scope=this")
        self.call("put", "days/2026-12-28/", {"entry": {"mood": 2, "tags": ["work"], "note": "n"}, "base": None})
        self.call("put", "diary/2026-12-28/", {"text": "<p>x</p>", "base": ""})
        self.call("put", "dates/2026-12-28/", {"person": "Sam", "description": "d"})

        token = self.connect(user=self.other)
        made = self.use("create_event", token, title="A", starts_at="2026-12-28T09:00", ends_at="2026-12-28T09:30", repeat="daily", kind="fun")
        number, version = made["id"], lambda: self.use("get_event", token, event_id=made["id"])["version"]
        self.use("update_event", token, event_id=number, version=version(), occurrence="2026-12-29", scope="this", title="B", starts_at="2026-12-29T10:00")
        self.use("set_event_done", token, event_id=number, occurrence="2026-12-30", done=True)
        self.use("update_event", token, event_id=number, version=version(), occurrence="2026-12-30", scope="all", title="C", starts_at="2026-12-30T11:00")
        self.use("delete_event", token, event_id=number, occurrence="2026-12-31", scope="this")
        self.use("set_mood", token, date="2026-12-28", mood="Low", tags=["Work"], note="n")
        self.use("write_diary", token, date="2026-12-28", text="x")
        self.use("set_date_plan", token, date="2026-12-28", person="Sam", description="d")

        self.assertEqual(theirs, [("A", "2026-12-28T09:00")])
        for rows in ("events", "days", "diary", "date_plans"):
            site, tools = ([{k: v for k, v in row.items() if k not in ("id", "user_id", "created_at", "updated_at")}
                            for row in getattr(user, rows).order_by("pk").values()] for user in (self.user, self.other))
            self.assertTrue(site)
            self.assertEqual(site, tools, rows)
