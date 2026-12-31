from django.test import Client

from .base import ApiTest


class CalendarTest(ApiTest):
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
