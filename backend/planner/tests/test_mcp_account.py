import base64
import io

from PIL import Image

from ..models import Profile
from ..services import agents, clock
from .test_mcp import McpTest


def picture(size=(600, 300), kind="PNG", color=(200, 30, 30, 255)):
    out = io.BytesIO()
    Image.new("RGBA", size, color).convert("RGB" if kind == "JPEG" else "RGBA").save(out, kind)
    return base64.b64encode(out.getvalue()).decode()


class AccountToolsTest(McpTest):
    def test_profile(self):
        self.use("update_profile", name="Kia S", nickname="Kia")
        changed = self.use("update_profile", nickname="", time_zone="Asia/Tehran")
        self.assertEqual((changed["before"]["nickname"], changed["after"]["name"], changed["after"]["nickname"]), ("Kia", "Kia S", ""))
        me = self.call("get", "me/")[1]
        self.assertEqual((me["name"], me["nickname"], me["time_zone"]), ("Kia S", "", "Asia/Tehran"))
        self.assertIn("time zone", self.refused("update_profile", time_zone="Mars/Base"))
        self.assertIn("what to change", self.refused("update_profile"))

    def test_picture(self):
        for kind in ("PNG", "JPEG", "WEBP", "GIF"):
            self.use("set_avatar", image=picture(kind=kind))
        self.use("set_avatar", image="data:image/png;base64," + picture(color=(0, 0, 0, 0)))
        stored = Image.open(io.BytesIO(self.client.get("/api/profile/avatar/").content))
        self.assertEqual((stored.format, stored.size), ("JPEG", (256, 256)))
        self.assertTrue(all(abs(a - b) < 4 for a, b in zip(stored.getpixel((9, 9)), (20, 35, 61))))  # Transparent becomes dark, not black.
        content = self.send("tools/call", {"name": "get_profile", "arguments": {}})[1]["result"]["content"]
        self.assertEqual(content[1]["mimeType"], "image/jpeg")
        self.assertIn("base64", self.refused("set_avatar", image="https://example.com/me.png"))
        self.assertIn("Send a JPEG", self.refused("set_avatar", image=base64.b64encode(b"<svg/>").decode()))
        self.assertIn("too large", self.refused("set_avatar", image=base64.b64encode(b"x" * 3_100_000).decode()))
        self.assertIn("pixels", self.refused("set_avatar", image=picture((9000, 9000))))
        self.assertEqual(self.send("tools/call", {"name": "set_avatar", "arguments": {"image": "x" * 4_600_000}})[0], 413)
        self.use("remove_avatar")
        self.assertIsNone(self.call("get", "me/")[1]["avatar"])

    def test_password(self):
        other = self.connect("read")
        self.assertIn("wrong", self.refused("change_password", current="nope", new="a-Long-new-1"))
        self.assertIn("too common", self.refused("change_password", current="secret-pass", new="password1"))
        self.use("change_password", current="secret-pass", new="a-Long-new-1")
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("a-Long-new-1"))
        self.assertEqual(self.call("get", "me/")[1]["username"], None)  # Devices are logged out.
        self.assertEqual(self.send("tools/list", token=other)[0], 401)
        self.use("get_context")  # The agent that did it stays.

    def test_password_guessing(self):
        for _ in range(10):
            self.refused("change_password", current="nope", new="a-Long-new-1")
        self.assertIn("15 minutes", self.refused("change_password", current="secret-pass", new="a-Long-new-1"))
        self.assertEqual(self.call("put", "profile/password/", {"current": "secret-pass", "new": "a-Long-new-1"})[0], 429)

    def test_password_change_on_the_site_disconnects_agents(self):
        self.assertEqual(self.call("put", "profile/password/", {"current": "secret-pass", "new": "a-Long-new-1"})[0], 204)
        self.assertEqual(self.send("tools/list")[0], 401)
        self.assertEqual(self.call("get", "me/")[1]["username"], self.user.username)

    def test_agents(self):
        self.connect("read")
        listed = self.use("list_connected_agents")["agents"]
        self.assertEqual([row["is_you"] for row in listed], [False, True])
        theirs = agents.connections(self.other) or [agents.create_token(self.other, "Theirs", ["read"], 1)[0]]
        self.assertIn("nothing with that ID", self.refused("disconnect_agent", agent_id=theirs[0].pk))
        self.use("disconnect_agent", agent_id=listed[0]["id"])
        self.assertEqual(self.use("disconnect_agent", agent_id=listed[1]["id"]), {"disconnected": "Test agent"})
        self.assertEqual(self.send("tools/list")[0], 401)
        self.assertEqual(self.call("get", "agents/")[1]["agents"], [])

    def test_calendar_link(self):
        clock.set_zone(self.user, "Asia/Tehran")
        self.assertEqual(self.use("get_calendar_link"), {"on": False})
        everything = self.use("set_calendar_link", events="all")
        self.assertEqual((everything["from"], everything["time_zone"]), (None, "Asia/Tehran"))
        self.assertTrue(everything["add_to_google"].startswith("https://calendar.google.com/calendar/r?cid=webcal%3A%2F%2F"))
        self.make(title="Focus")
        self.assertIn(b"Focus", self.client.get("/api/calendar/" + everything["address"].split("/calendar/")[1]).content)
        some = self.use("set_calendar_link", events="days", from_="1405-10-01", to="1405-10-30", calendar="jalali")
        self.assertEqual((some["from"], some["to"], some["address"]), ("2026-12-22", "2027-01-20", everything["address"]))
        today = clock.today(self.user)
        self.assertEqual(self.use("set_calendar_link", events="this_year")["to"], f"{today.year}-12-31")
        self.assertEqual(self.use("set_calendar_link", events="this_month")["from"], f"{today:%Y-%m}-01")
        self.assertIn("`from` and `to`", self.refused("set_calendar_link", events="days"))
        self.assertIn("`from` and `to`", self.refused("set_calendar_link", events="all", from_="2026-12-01", to="2026-12-02"))
        self.assertEqual(self.use("remove_calendar_link"), {"on": False})
        self.assertIsNone(Profile.objects.get(user=self.user).calendar_token)

    def test_calendar_file(self):
        self.make(title="Focus")
        self.assertIn("SUMMARY:Focus", self.use("get_calendar_file")["text"])
        self.assertNotIn("Focus", self.use("get_calendar_file", from_="2027-06-01", to="2027-06-30")["text"])
        self.assertIn("both", self.refused("get_calendar_file", from_="2027-06-01"))

    def test_year_image(self):
        self.use("save_moods", days=[{"date": "2026-01-01", "mood": "Great"}, {"date": "2026-12-28", "mood": "Rough", "note": "x"}])
        content = self.send("tools/call", {"name": "get_year_image", "arguments": {"year": 2026}})[1]["result"]["content"]
        drawn = Image.open(io.BytesIO(base64.b64decode(content[1]["data"]))).convert("RGB")
        self.assertEqual((drawn.size, drawn.getpixel((179, 240))), ((1080, 1888), (0xE6, 0xF6, 0xFF)))
        self.assertEqual(drawn.getpixel((150 + 11 * 69 + 29, 236 + 27 * 45 + 4)), (0x33, 0x47, 0x6A))
