import json

from django.contrib.auth import get_user_model
from django.test import Client, TestCase

KIA = {"username": "KIA", "name": "", "nickname": "", "avatar": None, "time_zone": "", "main_calendar": "gregorian"}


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
