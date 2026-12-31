from importlib import import_module

from django.apps import apps
from django.test import Client

from .base import ApiTest


class DiaryTest(ApiTest):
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
