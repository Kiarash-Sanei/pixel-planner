import base64
import json
import os
from importlib import import_module
from unittest import mock

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase


KIA = {"username": "KIA", "name": "", "nickname": "", "avatar": None}


class ApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("KIA", password="secret-pass")
        cls.other = get_user_model().objects.create_user("other", password="other-pass")

    def setUp(self):
        self.client.force_login(self.user)

    def call(self, method, path, body=None, client=None):
        response = (client or self.client).generic(
            method.upper(), f"/api/{path}", "" if body is None else json.dumps(body), content_type="application/json")
        return response.status_code, response.json() if response.content else None

    def make(self, **fields):
        body = {"title": "Standup", "kind": "serious", "repeat": "", "repeat_until": None,
                "starts_at": "2026-12-28T09:00", "ends_at": "2026-12-28T09:30", **fields}
        return self.call("post", "events/", body)

    def on(self, first, last):
        status, body = self.call("get", f"events/?from={first}&to={last}")
        self.assertEqual(status, 200)
        return [(e["title"], e["starts_at"]) for e in body["events"]]

    # Login

    def test_login_required_everywhere(self):
        guest = Client()
        for method, path in [("get", "days/"), ("put", "days/"), ("put", "days/2026-12-31/"), ("get", "events/"),
                             ("post", "events/"), ("put", "events/1/"), ("delete", "events/1/"), ("put", "events/1/done/"),
                             ("get", "hours/"), ("get", "dates/"), ("put", "dates/2026-12-31/"), ("put", "profile/"),
                             ("get", "profile/avatar/"), ("put", "profile/avatar/"), ("put", "profile/password/"),
                             ("get", "calendar/"), ("post", "calendar/"), ("delete", "calendar/")]:
            self.assertEqual(self.call(method, path, client=guest)[0], 401)

    def test_login_logout(self):
        guest = Client()
        self.assertEqual(self.call("get", "me/", client=guest), (200, {"username": None}))
        self.assertEqual(self.call("post", "login/", {"username": "KIA", "password": "no"}, guest)[0], 401)
        self.assertEqual(self.call("post", "login/", {"username": " kia ", "password": "secret-pass"}, guest), (200, KIA))
        self.assertEqual(self.call("get", "me/", client=guest)[1], KIA)
        self.assertEqual(self.call("post", "logout/", {}, guest)[0], 204)
        self.assertEqual(self.call("get", "days/", client=guest)[0], 401)

    def test_csrf_is_enforced(self):
        strict = Client(enforce_csrf_checks=True)
        self.assertEqual(strict.post("/api/login/", "{}", content_type="application/json").status_code, 403)

    # Moods

    def test_day_lifecycle_and_conflicts(self):
        entry = {"mood": 4, "tags": ["work"], "note": "hi"}
        self.assertEqual(self.call("put", "days/2026-12-31/", {"entry": entry, "base": None}), (200, entry))
        self.assertEqual(self.call("put", "days/2026-12-31/", {"entry": entry, "base": None})[0], 409)
        self.assertEqual(self.call("get", "days/")[1], {"days": {"2026-12-31": entry}})
        self.assertEqual(self.call("delete", "days/2026-12-31/", {"base": entry})[0], 204)
        self.assertEqual(self.call("get", "days/")[1], {"days": {}})

    def test_merge_and_replace(self):
        self.call("post", "days/", {"days": {"2026-12-01": {"mood": 1}, "2026-12-02": {"mood": 2}}})
        merged = self.call("post", "days/", {"days": {"2026-12-02": {"mood": 5}}})[1]["days"]
        self.assertEqual({k: v["mood"] for k, v in merged.items()}, {"2026-12-01": 1, "2026-12-02": 5})
        self.assertEqual(self.call("put", "days/", {"days": {}})[1], {"days": {}})

    def test_bad_days_rejected(self):
        for entry in [None, {"mood": 6}, {"mood": True}, {"mood": 1, "tags": ["x"] * 6}, {"mood": 1, "note": "x" * 141}]:
            self.assertEqual(self.call("put", "days/2026-12-31/", {"entry": entry, "base": None})[0], 400, entry)
        self.assertEqual(self.client.get("/api/days/2026-02-30/").status_code, 404)

    # Profile

    def test_profile(self):
        names = {"name": "Kia", "nickname": "کیا"}
        self.assertEqual(self.call("put", "profile/", names), (200, {**KIA, **names}))
        self.assertEqual(self.call("put", "profile/", {"name": "x" * 101, "nickname": ""})[0], 400)
        jpeg = b"\xff\xd8\xff" + b"0" * 100
        for bad in (None, 5, "%%", base64.b64encode(b"<svg>").decode(), base64.b64encode(jpeg * 2000).decode()):
            self.assertEqual(self.call("put", "profile/avatar/", {"image": bad})[0], 400, bad)
        self.assertEqual(self.client.get("/api/profile/avatar/").status_code, 404)
        saved = self.call("put", "profile/avatar/", {"image": base64.b64encode(jpeg).decode()})[1]
        response = self.client.get(saved["avatar"])
        self.assertEqual((response.content, response["Content-Type"]), (jpeg, "image/jpeg"))
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertEqual(self.call("get", "me/")[1]["name"], "Kia")
        stranger = Client()
        stranger.force_login(self.other)
        self.assertEqual(stranger.get("/api/profile/avatar/").status_code, 404)
        self.assertIsNone(self.call("delete", "profile/avatar/")[1]["avatar"])

    def test_change_password(self):
        other_device = Client()
        other_device.force_login(self.user)
        change = {"current": "secret-pass", "new": "a-better-secret"}
        self.assertEqual(self.call("put", "profile/password/", {**change, "current": "wrong"})[0], 400)
        for weak in ("short", "1234567890", "password123", None):
            self.assertEqual(self.call("put", "profile/password/", {**change, "new": weak})[0], 400, weak)
        self.assertEqual(self.call("put", "profile/password/", change)[0], 204)
        self.assertEqual(self.call("get", "days/")[0], 200)
        self.assertEqual(self.call("get", "days/", client=other_device)[0], 401)

    def test_deploys_keep_a_changed_password(self):
        with mock.patch.dict(os.environ, {"APP_USERNAME": "KIA", "APP_PASSWORD": "from-the-server"}), open(os.devnull, "w") as quiet:
            call_command("ensure_user", stdout=quiet)
            self.user.refresh_from_db()
            self.assertTrue(self.user.check_password("secret-pass"))
            call_command("ensure_user", "--reset-password", stdout=quiet)
            self.user.refresh_from_db()
            self.assertTrue(self.user.check_password("from-the-server"))

    # Diary

    def test_diary(self):
        path = "diary/2026-12-31/"
        self.assertEqual(self.call("get", path), (200, {"text": ""}))
        self.assertEqual(self.call("put", path, {"text": "روز خوب\n", "base": ""}), (200, {"text": "روز خوب\n"}))
        self.assertEqual(self.call("put", path, {"text": "stale", "base": ""})[0], 409)
        self.assertEqual(self.call("put", path, {"text": "x" * 100_001, "base": "روز خوب\n"})[0], 400)
        stranger = Client()
        stranger.force_login(self.other)
        self.assertEqual(self.call("get", path, client=stranger)[1], {"text": ""})
        self.assertEqual(self.call("put", path, {"text": "  ", "base": "روز خوب\n"}), (200, {"text": ""}))
        self.assertFalse(self.user.diary.exists())
        self.assertEqual(self.call("get", path, client=Client())[0], 401)

    def test_plain_diary_becomes_html(self):
        entry = self.user.diary.create(date="2026-12-31", text="a < b\n\nسلام\n")
        import_module("planner.migrations.0006_diary_html").to_html(apps, None)
        entry.refresh_from_db()
        self.assertEqual(entry.text, "<p>a &lt; b</p><p></p><p>سلام</p>")

    # Dates

    def test_date_plans(self):
        path = "dates/2026-12-31/"
        self.assertEqual(self.call("put", path, {"person": " ", "description": ""}), (400, {"error": "Who is the date with?"}))
        self.assertEqual(self.call("put", path, {"person": "Sara", "description": ""})[0], 200)
        plan = {"person": "سارا", "description": "Dinner"}
        self.assertEqual(self.call("put", path, plan), (200, plan))
        listing = "dates/?from=2026-12-01&to=2027-01-01"
        self.assertEqual(self.call("get", listing)[1], {"dates": {"2026-12-31": plan}})
        self.assertEqual(self.call("get", "dates/?from=2027-01-01&to=2028-01-01")[1], {"dates": {}})
        stranger = Client()
        stranger.force_login(self.other)
        self.assertEqual(self.call("get", listing, client=stranger)[1], {"dates": {}})
        self.assertEqual(self.call("delete", path, client=stranger)[0], 204)
        self.assertEqual(self.call("get", "dates/?from=bad&to=2027-01-01")[0], 400)
        self.assertTrue(self.make(part_of_date=True)[1]["part_of_date"])
        self.assertEqual(self.call("delete", path)[0], 204)
        self.assertEqual(self.call("get", listing)[1], {"dates": {}})

    # Events

    def test_event_crosses_midnight_and_ends_at_24(self):
        self.make(title="late", starts_at="2026-12-30T23:00", ends_at="2026-12-31T01:00")
        self.make(title="day", starts_at="2026-12-30T00:00", ends_at="2026-12-31T00:00")
        self.assertEqual([t for t, _ in self.on("2026-12-30", "2026-12-31")], ["day", "late"])
        self.assertEqual([t for t, _ in self.on("2026-12-31", "2027-01-01")], ["late"])

    def test_invalid_events_rejected(self):
        for fields in [{"ends_at": "2026-12-28T09:00"}, {"starts_at": "nope"}, {"repeat": "hourly"}, {"kind": "dull"},
                       {"ends_at": "2027-03-01T00:00"}, {"repeat": "daily", "repeat_until": "2026-12-01"}]:
            self.assertEqual(self.make(**fields)[0], 400, fields)

    def test_repeats(self):
        self.make(title="d", repeat="daily", repeat_until="2026-12-30")
        self.assertEqual(len(self.on("2026-12-20", "2027-01-20")), 3)
        self.make(title="m", starts_at="2027-01-31T10:00", ends_at="2027-01-31T11:00", repeat="monthly")
        self.assertEqual(self.on("2027-02-01", "2027-04-01"), [("m", "2027-03-31T10:00")])
        self.make(title="w", starts_at="2028-01-03T23:00", ends_at="2028-01-04T01:00", repeat="weekly")
        self.assertEqual(self.on("2028-01-11", "2028-01-12"), [("w", "2028-01-10T23:00")])

    def test_change_one_occurrence(self):
        event = self.make(repeat="daily")[1]
        body = {**event, "title": "Moved", "starts_at": "2026-12-29T12:00", "ends_at": "2026-12-29T13:00"}
        self.assertEqual(self.call("put", f"events/{event['id']}/?scope=this&occurrence=2026-12-29", body)[0], 200)
        self.assertEqual(self.call("delete", f"events/{event['id']}/?scope=this&occurrence=2026-12-30")[0], 204)
        self.assertEqual(self.on("2026-12-28", "2027-01-01"),
                         [("Standup", "2026-12-28T09:00"), ("Moved", "2026-12-29T12:00"), ("Standup", "2026-12-31T09:00")])
        self.assertEqual(self.call("delete", f"events/{event['id']}/?scope=this&occurrence=2026-12-30")[0], 409)

    def test_change_series_from_a_later_occurrence(self):
        event = self.make(repeat="weekly")[1]
        body = {**event, "starts_at": "2027-01-05T10:00", "ends_at": "2027-01-05T11:00"}
        self.call("put", f"events/{event['id']}/?occurrence=2027-01-04", body)
        self.assertEqual([s for _, s in self.on("2026-12-28", "2027-01-13")],
                         ["2026-12-29T10:00", "2027-01-05T10:00", "2027-01-12T10:00"])
        self.call("delete", f"events/{event['id']}/?occurrence=2027-01-05")
        self.assertEqual(self.on("2026-12-28", "2027-01-13"), [])

    def done(self, event_id, date, value=True):
        return self.call("put", f"events/{event_id}/done/?occurrence={date}", {"done": value})[0]

    def hours(self):
        return self.call("get", "hours/?from=2026-12-01&to=2027-02-01")[1]["hours"]

    def test_hours_count_only_done_events_and_split_at_midnight(self):
        self.make()
        late = self.make(kind="fun", starts_at="2026-12-31T23:00", ends_at="2027-01-01T01:30")[1]
        self.assertEqual(self.hours(), {})
        self.assertEqual(self.done(late["id"], "2026-12-31"), 200)
        self.assertEqual(self.hours(), {"2026-12-31": {"serious": 0, "fun": 60}, "2027-01-01": {"serious": 0, "fun": 90}})
        self.done(late["id"], "2026-12-31", False)
        self.assertEqual(self.hours(), {})
        self.assertEqual(self.done(late["id"], "2026-12-30"), 409)

    def test_done_follows_edits(self):
        single = self.make()[1]
        self.done(single["id"], "2026-12-28")
        self.call("put", f"events/{single['id']}/", {**single, "starts_at": "2026-12-29T09:00", "ends_at": "2026-12-29T10:00"})
        self.assertEqual(self.hours(), {"2026-12-29": {"serious": 60, "fun": 0}})
        self.call("delete", f"events/{single['id']}/")
        series = self.make(repeat="daily")[1]
        self.done(series["id"], "2026-12-29")
        self.done(series["id"], "2026-12-30")
        path = f"events/{series['id']}/?occurrence=2026-12-30"
        body = {**series, "kind": "fun", "starts_at": "2026-12-30T12:00", "ends_at": "2026-12-30T13:00"}
        self.call("put", path + "&scope=this", body)
        self.assertEqual(self.hours(), {"2026-12-29": {"serious": 30, "fun": 0}, "2026-12-30": {"serious": 0, "fun": 60}})
        self.call("delete", f"events/{series['id']}/?occurrence=2026-12-29&scope=this")
        self.assertEqual(self.hours(), {"2026-12-30": {"serious": 0, "fun": 60}})

    def test_calendar_link(self):
        self.make(title="A, b; c\\d", description="one\ntwo", location="کافه " * 20)
        self.make(repeat="weekly", repeat_until="2027-01-31")
        series = self.make(title="Gym", repeat="daily")[1]
        self.call("delete", f"events/{series['id']}/?occurrence=2026-12-29&scope=this")
        self.assertEqual(self.call("get", "calendar/")[1]["path"], None)
        self.assertEqual(self.call("post", "calendar/", {"zone": "Mars/Base"})[0], 400)
        path = self.call("post", "calendar/", {"zone": "Asia/Tehran"})[1]["path"]
        self.assertEqual(self.call("post", "calendar/", {"zone": "Asia/Tehran"})[1]["path"], path)
        guest = Client()
        response = guest.get(path)
        self.assertEqual(response["Content-Type"], "text/calendar; charset=utf-8")
        self.assertTrue(all(len(line) <= 75 for line in response.content.split(b"\r\n")))
        text = response.content.decode().replace("\r\n ", "")
        for line in ["SUMMARY:A\\, b\\; c\\\\d", "DESCRIPTION:one\\ntwo", "DTSTART;TZID=Asia/Tehran:20261228T090000",
                     "RRULE:FREQ=WEEKLY;UNTIL=20270131T202959Z", "RRULE:FREQ=DAILY", "EXDATE;TZID=Asia/Tehran:20261229T090000"]:
            self.assertIn(line + "\r\n", text)
        self.assertEqual(guest.get("/api/calendar/None/").status_code, 404)
        self.assertEqual(self.call("delete", "calendar/")[1]["path"], None)
        self.assertEqual(guest.get(path).status_code, 404)
        self.assertNotEqual(self.call("post", "calendar/", {"zone": "UTC"})[1]["path"], path)

    def test_calendar_range(self):
        self.make(title="before", starts_at="2026-12-27T10:00", ends_at="2026-12-27T11:00")
        self.make(title="into", starts_at="2026-12-30T23:00", ends_at="2026-12-31T01:00")
        self.make(title="after", starts_at="2027-01-03T00:00", ends_at="2027-01-03T01:00")
        series = self.make(title="Gym", repeat="daily")[1]
        self.call("delete", f"events/{series['id']}/?occurrence=2027-01-01&scope=this")
        chosen = {"zone": "UTC", "from": "2026-12-31", "to": "2027-01-02"}
        for bad in ({"to": None}, {"to": "2026-12-30"}, {"to": "2040-01-01"}, {"from": "soon"}):
            self.assertEqual(self.call("post", "calendar/", {**chosen, **bad})[0], 400, bad)
        link = self.call("post", "calendar/", chosen)[1]
        self.assertEqual((link["from"], link["to"]), ("2026-12-31", "2027-01-02"))
        text = Client().get(link["path"]).content.decode()
        self.assertEqual([line[8:] for line in text.split("\r\n") if line.startswith("SUMMARY:")], ["into", "Gym", "Gym"])
        self.assertIn(f"UID:event-{series['id']}-20270102@mood-pixels", text)
        self.assertNotIn("RRULE", text)
        self.assertNotIn("EXDATE", text)
        everything = self.call("post", "calendar/", {"zone": "UTC", "from": None, "to": None})[1]
        self.assertEqual((everything["path"], everything["from"]), (link["path"], None))
        self.assertIn("RRULE", Client().get(link["path"]).content.decode())

    def test_users_are_isolated(self):
        event = self.make()[1]
        self.call("put", "days/2026-12-31/", {"entry": {"mood": 1}, "base": None})
        stranger = Client()
        stranger.force_login(self.other)
        self.assertEqual(self.call("get", "days/", client=stranger)[1], {"days": {}})
        self.assertEqual(self.call("get", "events/?from=2026-12-28&to=2026-12-29", client=stranger)[1], {"events": []})
        self.assertEqual(self.call("put", f"events/{event['id']}/done/?occurrence=2026-12-28", {"done": True}, stranger)[0], 404)
        self.assertEqual(stranger.delete(f"/api/events/{event['id']}/").status_code, 404)
