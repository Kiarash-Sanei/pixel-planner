from .base import ApiTest


class EventsTest(ApiTest):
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
