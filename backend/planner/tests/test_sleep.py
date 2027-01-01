import datetime
from unittest import mock

from django.test import Client

from ..services import clock, sleep, stats
from .test_mcp import McpTest

NIGHT = "sleep/2026-12-29/"


class SleepTest(McpTest):
    def nights(self, first="2026-12-01", last="2027-01-01"):
        status, body = self.call("get", f"sleep/?from={first}&to={last}")
        self.assertEqual(status, 200, body)
        return {day: night["minutes"] for day, night in body["sleep"].items()}

    def setUp(self):
        super().setUp()
        # Keeps the days below in the past, whenever the tests run.
        today = mock.patch.object(clock, "today", return_value=datetime.date(2026, 12, 31))
        today.start()
        self.addCleanup(today.stop)

    def evening(self, ends="2026-12-28T23:00", starts="2026-12-28T20:00"):
        return self.make(starts_at=starts, ends_at=ends)[1]

    def morning(self, starts="2026-12-29T07:30"):
        return self.make(starts_at=starts, ends_at=starts[:11] + "19:00")[1]

    def test_from_the_last_event_to_the_first(self):
        self.make()
        self.evening()
        self.assertEqual(self.nights(), {})
        self.morning()
        self.make(starts_at="2026-12-29T10:00", ends_at="2026-12-29T11:00")
        self.assertEqual(self.nights(), {"2026-12-29": 510})
        self.assertEqual(self.call("get", "sleep/?from=2026-12-29&to=2026-12-30")[1]["sleep"]["2026-12-29"], {
            "minutes": 510, "corrected": False, "calculated": {"minutes": 510, "from": "2026-12-28T23:00", "to": "2026-12-29T07:30"}})

    def test_past_midnight(self):
        self.evening(ends="2026-12-29T01:00")
        self.morning()
        self.assertEqual(self.nights(), {"2026-12-29": 390})

    def test_until_midnight(self):
        self.evening(ends="2026-12-29T00:00")
        self.morning()
        self.assertEqual(self.nights(), {"2026-12-29": 450})

    def test_gaps_that_are_not_nights(self):
        self.evening(starts="2026-12-28T08:00", ends="2026-12-28T09:00")
        self.morning()  # 22.5 hours later.
        self.assertEqual(self.nights(), {})
        self.make(starts_at="2026-12-28T21:00", ends_at="2026-12-29T12:00")  # Still going when the next day's first event starts.
        self.assertEqual(self.nights(), {})

    def test_repeats_and_days_to_come(self):
        self.make(repeat="daily", starts_at="2026-12-20T08:00", ends_at="2026-12-20T22:00")
        self.make(repeat="daily", starts_at="2026-12-20T12:00", ends_at="2026-12-20T13:00")
        self.assertEqual(self.nights("2026-01-01", "2027-01-01"), {f"2026-12-{day}": 600 for day in range(21, 32)})
        self.assertEqual(self.nights("2026-12-25", "2026-12-26"), {"2026-12-25": 600})
        self.assertEqual(self.nights("2027-01-01", "2028-01-01"), {})

    def test_corrections(self):
        self.evening()
        event = self.morning()
        status, night = self.call("put", NIGHT, {"minutes": 400})
        self.assertEqual((status, night["minutes"], night["corrected"], night["calculated"]["minutes"]), (200, 400, True, 510))
        self.call("delete", f"events/{event['id']}/")
        self.assertEqual(self.nights(), {"2026-12-29": 400})
        stranger = Client()
        stranger.force_login(self.other)
        self.assertEqual(self.call("delete", NIGHT, client=stranger)[0], 204)
        self.assertEqual(self.call("get", "sleep/?from=2026-12-01&to=2027-01-01", client=stranger)[1], {"sleep": {}})
        self.assertEqual(self.nights(), {"2026-12-29": 400})
        self.assertEqual(self.call("delete", NIGHT)[0], 204)
        self.assertEqual(self.nights(), {})
        for bad in (-1, 1441, 7.5, "400", None, True):
            self.assertEqual(self.call("put", NIGHT, {"minutes": bad})[0], 400, bad)
        self.assertEqual(self.call("put", "sleep/2100-01-01/", {"minutes": 400})[0], 400)
        self.assertEqual(self.call("get", "sleep/?from=2026-01-01&to=2028-01-01")[0], 400)

    def test_average(self):
        first, last = datetime.date(2026, 1, 1), datetime.date(2027, 1, 1)
        self.assertEqual(stats.sleep_between(self.user, first, last), {"nights": 0, "average": None})
        sleep.correct(self.user, datetime.date(2026, 5, 1), 420)
        sleep.correct(self.user, datetime.date(2026, 5, 2), 480)
        self.assertEqual(stats.sleep_between(self.user, first, last), {"nights": 2, "average": 7.5})

    def test_agents(self):
        self.evening()
        self.morning()
        changed = self.use("set_sleep", date="2026-12-29", minutes=360)
        self.assertEqual((changed["before"]["hours"], changed["after"]["hours"]), (8.5, 6.0))
        listed = self.use("list_sleep", from_="2024-01-01", to="2025-12-31")
        self.assertEqual((listed["nights"], "next_cursor" in listed), ([], True))
        self.assertEqual(self.use("list_sleep", from_="2026-12-01", to="2026-12-31")["nights"][0]["minutes"], 360)
        self.assertEqual(self.use("get_day", date="2026-12-29")["sleep"]["corrected"], True)
        self.assertEqual(self.use("get_stats", year=2026)["average_sleep_hours"], 6.0)
        self.assertEqual(self.use("reset_sleep", date="2026-12-29")["after"]["minutes"], 510)
        self.assertIn("not corrected", self.refused("reset_sleep", date="2026-12-29"))
