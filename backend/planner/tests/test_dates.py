from django.test import Client

from .base import ApiTest


class DatesTest(ApiTest):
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
