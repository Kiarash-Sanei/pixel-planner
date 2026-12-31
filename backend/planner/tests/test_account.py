import base64
import os
from unittest import mock

from django.core.management import call_command
from django.test import Client

from .base import KIA, ApiTest


class AccountTest(ApiTest):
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

    def test_users_are_isolated(self):
        event = self.make()[1]
        self.call("put", "days/2026-12-31/", {"entry": {"mood": 1}, "base": None})
        stranger = Client()
        stranger.force_login(self.other)
        self.assertEqual(self.call("get", "days/", client=stranger)[1], {"days": {}})
        self.assertEqual(self.call("get", "events/?from=2026-12-28&to=2026-12-29", client=stranger)[1], {"events": []})
        self.assertEqual(self.call("put", f"events/{event['id']}/done/?occurrence=2026-12-28", {"done": True}, stranger)[0], 404)
        self.assertEqual(stranger.delete(f"/api/events/{event['id']}/").status_code, 404)
