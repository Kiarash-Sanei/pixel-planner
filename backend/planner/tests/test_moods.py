from .base import ApiTest


class MoodsTest(ApiTest):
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
