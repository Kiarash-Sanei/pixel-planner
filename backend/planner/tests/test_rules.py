import datetime
from unittest import mock

from ..models import DatePlan, Event
from ..services import clock, dates, diary, events, moods, stats
from ..services.problem import Problem, version_of
from .base import ApiTest

DAY = datetime.date(2026, 12, 30)
MOOD = {"mood": 4, "tags": ["work"], "note": "hi"}


class ClockTest(ApiTest):
    def at(self, *utc):
        real = datetime.datetime

        class Fixed(real):
            @classmethod
            def now(cls, tz=None):
                return real(*utc, tzinfo=datetime.UTC).astimezone(tz)

        return mock.patch.object(clock.datetime, "datetime", Fixed)

    def test_today_follows_the_browser(self):
        with self.at(2026, 12, 30, 22):
            self.assertEqual(clock.today(self.user), DAY)
            self.assertEqual(self.call("put", "profile/zone/", {"time_zone": "Asia/Tehran"})[1]["time_zone"], "Asia/Tehran")
            self.assertEqual(clock.today(self.user), DAY + datetime.timedelta(days=1))
        self.assertEqual(self.call("put", "profile/zone/", {"time_zone": "Mars"})[0], 400)

    def test_calendar_zone_is_the_fallback(self):
        self.call("post", "calendar/", {"zone": "Asia/Tokyo"})
        self.assertEqual(clock.zone_of(self.user), "Asia/Tokyo")

    def test_no_moods_in_the_future(self):
        far = clock.latest_today() + datetime.timedelta(days=1)
        status, body = self.call("put", f"days/{far}/", {"entry": MOOD, "base": None})
        self.assertEqual((status, "hasn't come yet" in body["error"]), (400, True))
        self.assertEqual(self.call("put", f"days/{far - datetime.timedelta(days=1)}/", {"entry": MOOD, "base": None})[0], 200)


class RulesTest(ApiTest):
    def test_diary_keeps_only_the_editor_formatting(self):
        written = ('<h2 dir="auto">سلام 🎉</h2><p dir="auto"><strong>a</strong> <em>b</em> <u>c</u> <s>d</s>&nbsp;<br>x &amp; y</p>'
                   '<ul><li><p dir="auto">one</p></li></ul><ol start="3"><li><p>two</p></li></ol><blockquote><p>q</p></blockquote>'
                   '<pre><code class="language-js">z</code></pre><hr>')
        self.assertEqual(diary.write(self.user, DAY, written, ""), written)
        bad = '<p onclick="x()">hi<script>alert(1)</script><img src=x onerror=y> <a href="javascript:z">l</a><h1>big</h1></p>'
        kept = diary.write(self.user, DAY, bad, written)
        self.assertEqual(kept, diary.read(self.user, DAY))
        for unsafe in ("script", "alert", "onclick", "img", "javascript", "h1"):
            self.assertNotIn(unsafe, kept)
        self.assertIn("big", kept)

    def test_clear_and_restore(self):
        moods.save_days(self.user, {"2026-12-01": MOOD, "2026-12-02": {"mood": 2}})
        code, count = moods.clear(self.user)
        self.assertEqual((count, moods.all_days(self.user)), (2, {}))
        moods.save_days(self.user, {"2026-12-02": {"mood": 5}})
        with self.assertRaises(Problem):
            moods.restore(self.other, code)
        self.assertEqual(moods.restore(self.user, code), 1)
        self.assertEqual(moods.all_days(self.user), {"2026-12-01": MOOD, "2026-12-02": {"mood": 5, "tags": [], "note": ""}})
        with self.assertRaises(Problem):
            moods.restore(self.user, code)

    def test_edit_keeps_what_is_left_out(self):
        made = self.make(title="Gym", location="Hall", repeat="daily")[1]
        day = datetime.date(2026, 12, 30)
        moved = events.edit(self.user, made["id"], {"starts_at": "2026-12-30T11:00"}, day, only_this=True)
        self.assertEqual((moved["title"], moved["location"], moved["ends_at"], moved["repeat"]),
                         ("Gym", "Hall", "2026-12-30T11:30", ""))
        renamed = events.edit(self.user, made["id"], {"title": "Run"}, datetime.date(2026, 12, 31))
        self.assertEqual((renamed["title"], renamed["starts_at"], renamed["repeat"]), ("Run", "2026-12-28T09:00", "daily"))
        self.assertEqual(self.on("2026-12-30", "2026-12-31"), [("Gym", "2026-12-30T11:00")])

    def test_newer_changes_are_not_overwritten(self):
        made = self.make()[1]
        seen = version_of(Event.objects.get(pk=made["id"]))
        events.edit(self.user, made["id"], {"title": "New"}, version=seen)
        with self.assertRaises(Problem) as caught:
            events.edit(self.user, made["id"], {"title": "Old"}, version=seen)
        self.assertEqual(caught.exception.status, 409)
        dates.save(self.user, DAY, {"person": "Sam"})
        seen = version_of(DatePlan.objects.get(date=DAY))
        dates.save(self.user, DAY, {"person": "Alex"}, seen)
        with self.assertRaises(Problem):
            dates.save(self.user, DAY, {"person": "Sam"}, seen)
