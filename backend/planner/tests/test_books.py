from django.test import Client

from .test_mcp import McpTest


class BooksTest(McpTest):
    def setUp(self):
        super().setUp()
        self.book = self.call("post", "books/", {"name": "Dune", "pages": 600})[1]
        self.path = f"books/{self.book['id']}/"

    def log(self, date, page):
        return self.call("put", f"{self.path}days/{date}/", {"page": page})

    def test_progress(self):
        self.assertEqual((self.book["page"], self.book["finished"], self.book["days"]), (0, False, []))
        self.log("2026-12-28", 40)
        self.log("2026-12-30", 100)
        self.assertEqual(self.log("2026-12-29", 55)[1]["days"], [
            {"date": "2026-12-28", "page": 40, "read": 40}, {"date": "2026-12-29", "page": 55, "read": 15}, {"date": "2026-12-30", "page": 100, "read": 45}])
        self.assertIn("already on page 40", self.log("2026-12-29", 39)[1]["error"])
        self.assertIn("only on page 100", self.log("2026-12-29", 101)[1]["error"])
        self.assertEqual(self.log("2026-12-30", 90)[1]["page"], 90)
        for bad in (0, 601, "5", None, 1.5, True):
            self.assertEqual(self.log("2026-12-31", bad)[0], 400, bad)
        self.assertEqual(self.log("2100-01-01", 200)[0], 400)
        self.assertTrue(self.log("2026-12-31", 600)[1]["finished"])
        self.assertEqual(self.call("delete", f"{self.path}days/2026-12-31/")[1]["page"], 90)

    def test_changing_a_book(self):
        self.log("2026-12-28", 40)
        self.assertEqual(self.call("put", self.path, {"name": "Dune 2", "pages": 40})[1]["finished"], True)
        self.assertIn("page 40", self.call("put", self.path, {"name": "Dune", "pages": 39})[1]["error"])
        for bad in ({"name": ""}, {"pages": 0}, {"pages": "many"}, {"pages": None}, {"pages": 10**9}):
            self.assertEqual(self.call("post", "books/", {"name": "x", "pages": 5, **bad})[0], 400, bad)
        self.assertEqual(self.call("delete", self.path)[0], 204)
        self.assertEqual(self.call("get", "books/")[1], {"books": []})

    def test_users_are_isolated(self):
        stranger = Client()
        stranger.force_login(self.other)
        self.assertEqual(self.call("get", "books/", client=stranger)[1], {"books": []})
        day = f"{self.path}days/2026-12-28/"
        for method, path, body in (("put", self.path, {"name": "x", "pages": 5}), ("delete", self.path, None), ("put", day, {"page": 5}), ("delete", day, None)):
            self.assertEqual(self.call(method, path, body, stranger)[0], 404)

    def test_agents(self):
        book = self.use("create_book", name="Emma", pages=300)
        logged = self.use("log_reading", book_id=book["id"], date="2026-12-28", page=30)
        self.assertEqual((logged["before"], logged["after"]), (None, {"date": "2026-12-28", "page": 30, "read": 30}))
        self.assertEqual([(b["name"], b["page"], "days" in b) for b in self.use("list_books")["books"]], [("Emma", 30, False), ("Dune", 0, False)])
        changed = self.use("update_book", book_id=book["id"], version=book["version"], pages=320)
        self.assertEqual((changed["before"]["pages"], changed["after"]["pages"], changed["after"]["name"]), (300, 320, "Emma"))
        self.assertIn("changed somewhere else", self.refused("update_book", book_id=book["id"], version=book["version"], pages=1))
        self.assertEqual(self.use("delete_reading", book_id=book["id"], date="2026-12-28")["removed"]["page"], 30)
        self.assertIn("Nothing was read", self.refused("delete_reading", book_id=book["id"], date="2026-12-28"))
        self.assertEqual(self.use("delete_book", book_id=book["id"])["removed"]["name"], "Emma")
        self.assertIn("ID", self.refused("get_book", self.connect(user=self.other), book_id=self.book["id"]))
