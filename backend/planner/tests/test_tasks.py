from django.test import Client

from .test_mcp import McpTest


class TasksTest(McpTest):
    def add(self, name, **fields):
        status, body = self.call("post", "tasks/", {"name": name, "due": None, "waits_for": [], **fields})
        self.assertEqual(status, 201, body)
        return body["id"]

    def names(self):
        return [(task["name"], task["waiting"], task["done"]) for task in self.call("get", "tasks/")[1]["tasks"]]

    def test_order_and_waiting(self):
        plan = self.add("Plan", due="2027-03-01")
        self.add("Someday")
        build = self.add("Build", due="2027-02-01", waits_for=[plan])
        self.assertEqual(self.names(), [("Build", True, False), ("Plan", False, False), ("Someday", False, False)])
        status, body = self.call("put", f"tasks/{build}/done/", {"done": True})
        self.assertEqual((status, body["error"]), (409, "First finish what it waits for: Plan."))
        self.assertEqual(self.call("put", f"tasks/{plan}/done/", {"done": True})[0], 200)
        self.assertEqual(self.names(), [("Build", False, False), ("Someday", False, False), ("Plan", False, True)])
        self.assertTrue(self.call("put", f"tasks/{build}/done/", {"done": True})[1]["done"])
        self.assertFalse(self.call("put", f"tasks/{plan}/done/", {"done": False})[1]["done"])
        self.assertEqual(self.call("put", f"tasks/{plan}/done/", {"done": "yes"})[0], 400)

    def test_no_circles(self):
        first = self.add("First")
        second = self.add("Second", waits_for=[first])
        third = self.add("Third", waits_for=[second])
        for waits_for in ([first], [second], [third]):
            status, body = self.call("put", f"tasks/{first}/", {"name": "First", "due": None, "waits_for": waits_for})
            self.assertEqual((status, "wait for itself" in body["error"]), (400, True))
        self.assertEqual(self.call("put", f"tasks/{third}/", {"name": "Third", "due": None, "waits_for": [first, second]})[0], 200)
        self.assertEqual(self.call("delete", f"tasks/{second}/")[0], 204)
        self.assertEqual(self.call("get", "tasks/")[1]["tasks"][1]["waits_for"], [first])

    def test_bad_input(self):
        for bad in ({"name": " "}, {"name": "x" * 201}, {"due": "soon"}, {"due": "1800-01-01"}, {"waits_for": "1"}, {"waits_for": [True]}):
            self.assertEqual(self.call("post", "tasks/", {"name": "x", "due": None, "waits_for": [], **bad})[0], 400, bad)
        self.assertEqual(self.names(), [])

    def test_users_are_isolated(self):
        mine = self.add("Mine")
        stranger = Client()
        stranger.force_login(self.other)
        self.assertEqual(self.call("get", "tasks/", client=stranger)[1], {"tasks": []})
        self.assertEqual(self.call("post", "tasks/", {"name": "x", "waits_for": [mine]}, stranger)[0], 409)
        for method, path, body in (("put", "", {"name": "x"}), ("delete", "", None), ("put", "done/", {"done": True})):
            self.assertEqual(self.call(method, f"tasks/{mine}/{path}", body, stranger)[0], 404)

    def test_agents(self):
        first = self.use("create_task", name="Book flights", due="1405-12-10", calendar="jalali")
        self.assertEqual((first["due"], first["due_jalali"]), ("2027-03-01", "1405-12-10"))
        second = self.use("create_task", name="Pack", waits_for=[first["id"]])
        self.assertEqual([t["name"] for t in self.use("list_tasks", state="ready")["tasks"]], ["Book flights"])
        self.assertEqual([t["name"] for t in self.use("list_tasks", state="waiting")["tasks"]], ["Pack"])
        self.assertIn("Book flights", self.refused("set_task_done", task_id=second["id"], done=True))
        self.assertTrue(self.use("set_task_done", task_id=first["id"], done=True)["after"]["done"])
        self.assertEqual(self.use("list_tasks")["total"], 1)
        changed = self.use("update_task", task_id=second["id"], version=second["version"], due="2027-03-02")
        self.assertEqual((changed["before"]["due"], changed["after"]["due"], changed["after"]["waits_for"]), (None, "2027-03-02", [first["id"]]))
        self.assertIn("changed somewhere else", self.refused("update_task", task_id=second["id"], version=second["version"], name="Old"))
        self.assertIsNone(self.use("update_task", task_id=second["id"], version=changed["after"]["version"], due=None)["after"]["due"])
        self.assertEqual(self.use("delete_task", task_id=first["id"])["removed"]["needed_by"], [second["id"]])
        self.assertIn("ID", self.refused("delete_task", self.connect(user=self.other), task_id=second["id"]))
