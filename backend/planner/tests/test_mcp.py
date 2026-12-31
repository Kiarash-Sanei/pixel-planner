import datetime
import json

from django.conf import settings
from django.test import Client
from oauth2_provider.models import AccessToken

from ..mcp import registry
from ..models import AgentConnection
from ..services import agents, jalali
from .base import ApiTest

VERSION = "2026-07-28"
META = "io.modelcontextprotocol/"
ALL = list(agents.PERMISSIONS)


class McpTest(ApiTest):
    """Talks to the server the way an agent does."""

    def connect(self, *permissions, user=None):
        return agents.create_token(user or self.user, "Test agent", list(permissions or ALL), 1)[1]

    def setUp(self):
        super().setUp()
        self.token = self.connect()

    def send(self, method, params=None, token=None, headers=None, meta=True, path="/api/mcp/"):
        params = {**(params or {})}
        extra = {"MCP-Protocol-Version": VERSION, "Mcp-Method": method} if meta else {}
        if meta:
            params["_meta"] = {f"{META}protocolVersion": VERSION, f"{META}clientCapabilities": {}}
            if method == "tools/call":
                extra["Mcp-Name"] = params["name"]
        extra = {**extra, **(headers or {})}
        response = Client().post(path, json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}), content_type="application/json",
                                 headers={"Authorization": f"Bearer {token or self.token}", **{k: v for k, v in extra.items() if v is not None}})
        return response.status_code, response.json() if response.content else None

    def use(self, name, token=None, /, **arguments):
        """A tool's answer. Fails the test if the tool refused."""
        arguments = {key.rstrip("_"): value for key, value in arguments.items()}
        status, body = self.send("tools/call", {"name": name, "arguments": arguments}, token)
        self.assertEqual(status, 200, body)
        self.assertFalse(body["result"]["isError"], body["result"]["content"][0]["text"])
        return body["result"]["structuredContent"]

    def refused(self, name, token=None, /, **arguments):
        """Why a tool refused."""
        arguments = {key.rstrip("_"): value for key, value in arguments.items()}
        result = self.send("tools/call", {"name": name, "arguments": arguments}, token)[1]["result"]
        self.assertTrue(result["isError"], result)
        return result["content"][0]["text"]


class ProtocolTest(McpTest):
    def test_only_connected_agents(self):
        for headers in ({"Authorization": None}, {"Authorization": "Bearer wrong"}, {"Authorization": "Basic eDp5"}):
            response = self.client.post("/api/mcp/", "{}", content_type="application/json",
                                        headers={k: v for k, v in headers.items() if v})
            self.assertEqual(response.status_code, 401)
            self.assertIn("/.well-known/oauth-protected-resource/api/mcp/", response["WWW-Authenticate"])
        self.assertEqual(self.client.get("/api/mcp/", headers={"Authorization": f"Bearer {self.token}"}).status_code, 405)
        self.assertEqual(self.send("tools/list", headers={"Origin": "https://evil.example"})[0], 403)
        self.assertEqual(self.send("tools/list", headers={"Origin": settings.SITE_URL})[0], 200)

    def test_tokens_expire_and_are_stored_as_hashes(self):
        row = AccessToken.objects.get()
        self.assertEqual((row.token, self.token in str(row.__dict__)), ("", False))
        row.resource = ["https://other.example/api/mcp/"]
        row.save()
        self.assertEqual(self.send("tools/list")[0], 401)
        row.resource = [settings.MCP_URL]
        row.expires = datetime.datetime.now() - datetime.timedelta(seconds=1)
        row.save()
        self.assertEqual(self.send("tools/list")[0], 401)

    def test_disconnecting_works_at_once(self):
        self.assertEqual(self.send("tools/list")[0], 200)
        found = self.call("get", "agents/")[1]["agents"]
        self.assertEqual((len(found), found[0]["name"], found[0]["permissions"]), (1, "Test agent", ALL))
        self.assertIsNotNone(found[0]["last_used_at"])
        stranger = Client()
        stranger.force_login(self.other)
        self.assertEqual(self.call("delete", f"agents/{found[0]['id']}/", client=stranger)[0], 404)
        self.assertEqual(self.call("delete", f"agents/{found[0]['id']}/")[0], 204)
        self.assertEqual(self.send("tools/list")[0], 401)
        self.assertFalse(AgentConnection.objects.exists() or AccessToken.objects.exists())

    def test_creating_tokens(self):
        status, body = self.call("post", "agents/", {"name": "Script", "permissions": ["read"], "days": 30})
        self.assertEqual(status, 201)
        self.assertEqual(self.send("tools/list", token=body["token"])[0], 200)
        self.assertNotIn(body["token"], json.dumps(self.call("get", "agents/")[1]))
        for bad in ({"name": ""}, {"permissions": []}, {"permissions": ["admin"]}, {"days": 0}, {"days": 9999}):
            self.assertEqual(self.call("post", "agents/", {"name": "x", "permissions": ["read"], "days": 1, **bad})[0], 400, bad)

    def test_current_version(self):
        status, body = self.send("server/discover")
        self.assertEqual((status, body["result"]["resultType"], body["result"]["supportedVersions"][0]), (200, "complete", VERSION))
        self.assertEqual(self.send("server/discover", path="/api/mcp")[0], 200)
        listed = self.send("tools/list")[1]["result"]
        self.assertEqual((listed["cacheScope"], [tool["name"] for tool in listed["tools"]]), ("private", sorted(registry.TOOLS)))
        self.assertNotIn('"is":', json.dumps(listed))
        for headers, status, code in [({"Mcp-Method": "ping"}, 400, -32020), ({"MCP-Protocol-Version": "2025-11-25"}, 400, -32020),
                                      ({"MCP-Protocol-Version": None}, 400, -32020)]:
            answer = self.send("tools/list", headers=headers)
            self.assertEqual((answer[0], answer[1]["error"]["code"]), (status, code), headers)
        self.assertEqual(self.send("tools/call", {"name": "get_context"}, headers={"Mcp-Name": "clear_moods"})[1]["error"]["code"], -32020)
        self.assertEqual(self.send("tools/call", {"name": "get_context"}, headers={"Mcp-Name": "=?base64?Z2V0X2NvbnRleHQ=?="})[0], 200)
        status, body = self.send("tools/list", meta=False, headers={"MCP-Protocol-Version": "2099-01-01"})
        self.assertEqual((status, body["error"]["code"], body["error"]["data"]["requested"]), (400, -32022, "2099-01-01"))
        self.assertEqual(self.send("tools/list", meta=False, headers={"MCP-Protocol-Version": VERSION})[1]["error"]["code"], -32602)
        self.assertEqual(self.send("resources/list")[0], 404)

    def test_earlier_versions(self):
        result = self.send("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {}}, meta=False)[1]["result"]
        self.assertEqual((result["protocolVersion"], result["serverInfo"]["name"]), ("2025-06-18", "pixel-planner"))
        self.assertEqual(self.send("initialize", {"protocolVersion": "1999"}, meta=False)[1]["result"]["protocolVersion"], "2025-11-25")
        old = {"MCP-Protocol-Version": "2025-11-25"}
        self.assertNotIn("resultType", self.send("tools/list", meta=False, headers=old)[1]["result"])
        self.assertEqual(self.send("ping", meta=False)[1]["result"], {})
        note = self.client.post("/api/mcp/", json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
                                content_type="application/json", headers={"Authorization": f"Bearer {self.token}"})
        self.assertEqual((note.status_code, note.content), (202, b""))

    def test_broken_requests(self):
        for body in ("{", "[]", '{"jsonrpc":"2.0"}', '{"jsonrpc":"2.0","id":1,"method":"x","params":[1]}'):
            response = self.client.post("/api/mcp/", body, content_type="application/json", headers={"Authorization": f"Bearer {self.token}"})
            self.assertEqual(response.status_code, 400, body)
        self.assertEqual(self.send("tools/call", {"name": "nope"})[1]["error"]["code"], -32602)
        self.assertIn("extra", self.refused("get_context", extra=1))
        self.assertIn("2026-12-31", self.refused("get_day", date="tomorrow"))
        self.assertIn("not a day", self.refused("get_day", date="2026-02-30"))
        self.assertIn("jalali", self.refused("get_day", date="1405-10-10"))

    def test_too_many_requests(self):
        for _ in range(120):
            last = self.send("server/discover")
        self.assertEqual(last[0], 200)
        self.assertEqual(self.send("server/discover")[0], 429)

    def test_password_guessing_is_slowed(self):
        guest = Client()
        wrong = {"username": "KIA", "password": "no"}
        self.assertEqual({self.call("post", "login/", wrong, guest)[0] for _ in range(10)}, {401})
        self.assertEqual(self.call("post", "login/", {**wrong, "password": "secret-pass"}, guest)[0], 429)


class LookTest(McpTest):
    def setUp(self):
        super().setUp()
        self.day = {"mood": 4, "tags": ["move", "gym"], "note": "Slept well"}
        self.call("put", "days/2026-12-28/", {"entry": self.day, "base": None})
        self.call("put", "diary/2026-12-28/", {"text": "<h2>Snow</h2><p>So <strong>much</strong></p>", "base": ""})
        self.call("put", "dates/2026-12-28/", {"person": "Sam", "description": "Cinema"})
        self.event = self.make(title="Film", part_of_date=True, kind="fun", repeat="weekly")[1]
        self.call("put", f"events/{self.event['id']}/done/?occurrence=2026-12-28", {"done": True})

    def test_context(self):
        facts = self.use("get_context")
        self.assertEqual((facts["moods"]["1"], facts["your_permissions"].keys()), ("Rough", agents.PERMISSIONS.keys()))

    def test_day(self):
        facts = self.use("get_day", date="1405-10-07", calendar="jalali")
        self.assertEqual((facts["date"], facts["weekday"], facts["jalali"]), ("2026-12-28", "Monday", "1405-10-07"))
        self.assertEqual(facts["mood"], {"mood": "Good", "level": 4, "tags": ["Exercise", "gym"], "note": "Slept well"})
        self.assertEqual(facts["diary"], "## Snow\n\nSo **much**")
        self.assertEqual((facts["date_plan"]["person"], facts["events"][0]["part_of_date"]), ("Sam", True))
        self.assertEqual(facts["hours"]["fun"], {"done": 0.5, "planned": 0.5})

    def test_private_stays_private(self):
        """Every tool that works without the Private permission, tried with everything private in the way."""
        token = self.connect("read")
        answers = [
            self.use("get_day", token, date="2026-12-28"), self.use("get_calendar", token, year=2026), self.use("get_context", token),
            self.use("get_stats", token, year=2026), self.use("list_moods", token, from_="2026-01-01", to="2026-12-31"),
            self.use("list_events", token, from_="2026-12-01", to="2026-12-31"), self.use("get_event", token, event_id=self.event["id"]),
            self.use("get_hours", token, from_="2026-01-01", to="2026-12-31"), self.use("get_profile", token),
            *(self.use("search", token, query=word) for word in ("snow", "sam", "cinema", "film"))]
        for secret in ("Snow", "Sam", "Cinema", "part_of_date"):
            self.assertNotIn(secret, json.dumps(answers))
        self.assertIn("Private", self.refused("list_events", token, from_="2026-12-01", to="2026-12-31", part_of_date=True))
        self.assertIn("Private", self.refused("get_diary", token, date="2026-12-28"))
        self.assertIn("Private", self.refused("list_date_plans", token, from_="2026-12-01", to="2026-12-31"))

    def test_calendar_and_statistics(self):
        self.call("put", "dates/2026-12-30/", {"person": "Alex"})
        days = self.use("get_calendar", year=2026, month=12)["days"]
        self.assertEqual([(d["date"], d.get("mood"), d["date_with"]) for d in days], [("2026-12-28", "Good", "Sam"), ("2026-12-30", None, "Alex")])
        self.assertEqual(len(self.use("get_calendar", year=1405, month=10, calendar="jalali", mood="Good")["days"]), 1)
        self.assertEqual(self.use("get_calendar", year=2026, mood="Low")["days"], [])
        facts = self.use("get_stats", year=2026)
        self.assertEqual((facts["days_logged"], facts["average_mood"], facts["top_tag"], facts["hours_done"]),
                         (1, 4.0, "Exercise", {"serious": 0, "fun": 0.5}))
        self.assertIsNone(self.use("get_stats", year=2020)["average_mood"])

    def test_events(self):
        found = self.use("list_events", from_="2026-12-01", to="2027-01-31")["events"]
        self.assertEqual([e["occurrence"] for e in found], ["2026-12-28", "2027-01-04", "2027-01-11", "2027-01-18", "2027-01-25"])
        self.assertEqual(len(self.use("list_events", from_="2026-12-01", to="2027-01-31", done=True)["events"]), 1)
        self.assertEqual(self.use("get_event", event_id=self.event["id"])["done_dates"], ["2026-12-28"])
        self.assertIn("ID", self.refused("get_event", event_id=999999))

    def test_long_ranges_come_in_pages(self):
        self.make(title="Daily", repeat="daily", starts_at="2020-01-01T23:30", ends_at="2020-01-02T00:30")
        seen, cursor = [], None
        while True:
            page = self.use("list_events", from_="2024-01-01", to="2025-12-31", **({"cursor": cursor} if cursor else {}))
            seen += [e["occurrence"] for e in page["events"]]
            if not (cursor := page.get("next_cursor")):
                break
        days = [(datetime.date(2023, 12, 31) + datetime.timedelta(days=i)).isoformat() for i in range(732)]
        self.assertEqual(seen, days)

    def test_search(self):
        self.assertEqual({m["type"] for m in self.use("search", query="SNOW")["matches"]}, {"diary"})
        self.assertEqual(self.use("search", query="exercise")["matches"][0]["field"], "tags")
        self.assertEqual(self.use("search", query="strong")["matches"], [])
        self.assertEqual(self.use("search", query="film", to="2026-01-01")["total"], 0)

    def test_dates_and_diary(self):
        self.assertEqual(self.use("list_date_plans", from_="2026-12-01", to="2026-12-31")["dates"][0]["events"][0]["title"], "Film")
        self.assertEqual(self.use("get_diary", from_="2026-12-01", to="2026-12-31", format="html")["entries"],
                         [{"date": "2026-12-28", "text": "<h2>Snow</h2><p>So <strong>much</strong></p>"}])
        self.assertIn("either", self.refused("get_diary"))

    def test_users_are_isolated(self):
        token = self.connect(user=self.other)
        self.assertIn("ID", self.refused("get_event", token, event_id=self.event["id"]))
        self.assertEqual(self.use("search", token, query="film")["total"], 0)
        self.assertIsNone(self.use("get_day", token, date="2026-12-28")["mood"])


class JalaliTest(ApiTest):
    def test_known_days(self):
        for ours, theirs in [("2026-12-31", "1405-10-10"), ("2025-03-20", "1403-12-30"), ("2025-03-21", "1404-01-01"), ("1979-02-11", "1357-11-22")]:
            day = datetime.date.fromisoformat(ours)
            self.assertEqual(jalali.key(day), theirs)
            self.assertEqual(jalali.to_gregorian(*map(int, theirs.split("-"))), day)
        with self.assertRaises(ValueError):
            jalali.to_gregorian(1404, 12, 30)
