import base64
import hashlib
import json
from unittest import mock
from urllib.parse import parse_qs, urlencode, urlsplit

from django.conf import settings
from django.test import Client

from ..api.oauth import is_safe_redirect
from ..services import agents
from .test_mcp import McpTest

BACK = "http://127.0.0.1:33418/callback"
VERIFIER = "v" * 64
CHALLENGE = base64.urlsafe_b64encode(hashlib.sha256(VERIFIER.encode()).digest()).rstrip(b"=").decode()


class OAuthTest(McpTest):
    def register(self, **fields):
        response = Client().post("/api/oauth/register/", json.dumps({
            "client_name": "Claude", "redirect_uris": [BACK], "token_endpoint_auth_method": "none", **fields}), content_type="application/json")
        return response.status_code, response.json()

    def query(self, client_id, **fields):
        return urlencode({"client_id": client_id, "redirect_uri": BACK, "response_type": "code", "code_challenge": CHALLENGE,
                          "code_challenge_method": "S256", "state": "abc", "scope": "read private write", "resource": settings.MCP_URL, **fields})

    def approve(self, client_id, permissions=("read", "write"), **fields):
        status, body = self.call("post", f"oauth/approval/?{self.query(client_id, **fields)}", {"allow": True, "permissions": list(permissions)})
        self.assertEqual(status, 200, body)
        return {key: values[0] for key, values in parse_qs(urlsplit(body["redirect"]).query).items()}

    def exchange(self, **fields):
        response = Client().post("/api/oauth/token/", fields)
        return response.status_code, response.json()

    def tokens(self, client_id, code, **fields):
        return self.exchange(grant_type="authorization_code", code=code, redirect_uri=BACK, client_id=client_id,
                             code_verifier=VERIFIER, resource=settings.MCP_URL, **fields)

    def test_discovery(self):
        for path in ("", "/api/mcp", "/api/mcp/"):
            found = self.client.get(f"/.well-known/oauth-protected-resource{path}").json()
            self.assertEqual((found["resource"], found["authorization_servers"]), (settings.MCP_URL, [settings.SITE_URL]))
        found = self.client.get("/.well-known/oauth-authorization-server").json()
        self.assertEqual((found["issuer"], found["code_challenge_methods_supported"]), (settings.SITE_URL, ["S256"]))

    def test_whole_login(self):
        status, client = self.register()
        self.assertEqual((status, "client_secret" in client), (201, False))
        asked = self.call("get", f"oauth/approval/?{self.query(client['client_id'])}")[1]
        self.assertEqual((asked["name"], asked["verified_site"], list(asked["permissions"])), ("Claude", None, ["read", "private", "write"]))
        back = self.approve(client["client_id"])
        self.assertEqual((back["state"], back["iss"]), ("abc", settings.SITE_URL))
        self.assertEqual(self.tokens(client["client_id"], back["code"], resource_="x")[0], 200)
        self.assertEqual(self.tokens(client["client_id"], back["code"])[0], 400)  # A code works once.

        back = self.approve(client["client_id"])
        status, given = self.tokens(client["client_id"], back["code"])
        self.assertEqual((status, given["scope"], given["expires_in"]), (200, "read write", 3600))
        self.assertIn("Private", self.refused("get_diary", given["access_token"], date="2026-12-28"))
        self.use("get_context", given["access_token"])

        status, renewed = self.exchange(grant_type="refresh_token", refresh_token=given["refresh_token"], client_id=client["client_id"])
        self.assertEqual(status, 200)
        self.use("get_context", renewed["access_token"])
        self.assertEqual(self.send("tools/list", token=given["access_token"])[0], 401)

        connection = next(a for a in self.call("get", "agents/")[1]["agents"] if a["name"] == "Claude")
        self.assertEqual(connection["permissions"], ["read", "write"])
        self.call("delete", f"agents/{connection['id']}/")
        self.assertEqual(self.send("tools/list", token=renewed["access_token"])[0], 401)
        self.assertEqual(self.exchange(grant_type="refresh_token", refresh_token=renewed["refresh_token"], client_id=client["client_id"])[0], 400)

    def test_wrong_exchanges(self):
        client = self.register()[1]["client_id"]
        self.assertEqual(self.exchange(grant_type="authorization_code", code=self.approve(client)["code"], redirect_uri=BACK,
                                       client_id=client, code_verifier="w" * 64)[0], 400)
        self.assertEqual(self.exchange(grant_type="password", username="KIA", password="secret-pass", client_id=client)[0], 400)
        self.assertEqual(self.exchange(grant_type="client_credentials", client_id=client)[0], 401)

    def test_confidential_agents(self):
        client = self.register(token_endpoint_auth_method="client_secret_post", redirect_uris=["https://chatgpt.com/cb"])[1]
        back = self.approve(client["client_id"], redirect_uri="https://chatgpt.com/cb")
        fields = {"grant_type": "authorization_code", "code": back["code"], "redirect_uri": "https://chatgpt.com/cb",
                  "client_id": client["client_id"], "code_verifier": VERIFIER}
        self.assertEqual(self.exchange(**fields, client_secret="wrong")[0], 401)
        self.assertEqual(self.exchange(**fields, client_secret=client["client_secret"])[0], 200)

    def test_approval_is_checked(self):
        client = self.register()[1]["client_id"]
        path = f"oauth/approval/?{self.query(client)}"
        self.assertEqual(self.call("get", path, client=Client())[0], 401)
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.user)
        self.assertEqual(strict.post(f"/api/{path}", json.dumps({"allow": True, "permissions": ["read"]}), content_type="application/json").status_code, 403)
        self.assertEqual(self.call("post", path, {"allow": True, "permissions": ["account"]})[0], 400)  # Not asked for.
        self.assertEqual(self.call("post", path, {"allow": True, "permissions": []})[0], 400)
        for wrong in ({"redirect_uri": "https://evil.example/"}, {"client_id": "nope"}, {"code_challenge": ""}, {"code_challenge_method": "plain"},
                      {"response_type": "token"}, {"resource": "https://other.example/mcp"}):
            self.assertEqual(self.call("get", f"oauth/approval/?{self.query(**{'client_id': client, **wrong})}")[0], 400, wrong)
        refused = self.call("post", path, {"allow": False})[1]["redirect"]
        self.assertIn("error=access_denied", refused)
        self.assertIn("state=abc", refused)
        self.assertEqual(len(self.call("get", "agents/")[1]["agents"]), 1)  # Only the one from setUp.

    def test_unknown_scopes_and_missing_resource(self):
        client = self.register()[1]["client_id"]
        self.assertEqual(list(self.call("get", f"oauth/approval/?{self.query(client, scope='read offline_access')}")[1]["permissions"]), ["read"])
        self.assertEqual(list(self.call("get", f"oauth/approval/?{self.query(client, scope='')}")[1]["permissions"]), list(agents.PERMISSIONS))
        bare = settings.MCP_URL.rstrip("/")
        code = self.approve(client, resource=bare)["code"]
        status, given = self.exchange(grant_type="authorization_code", code=code, redirect_uri=BACK, client_id=client, code_verifier=VERIFIER, resource=bare)
        self.assertEqual(status, 200)
        self.use("get_context", given["access_token"])

    def test_approving_again_can_take_permissions_away(self):
        client = self.register()[1]["client_id"]
        given = self.tokens(client, self.approve(client)["code"])[1]
        self.approve(client, ["read"])
        self.assertIn("Write", self.refused("set_mood", given["access_token"], date="2026-12-28", mood="Good"))

    def test_client_documents(self):
        """An agent whose ID is the address of a page about itself."""
        address = "https://claude.ai/oauth/client.json"
        page = {"client_id": address, "client_name": "Claude", "redirect_uris": ["http://localhost/callback"], "token_endpoint_auth_method": "none"}
        with mock.patch("oauth2_provider.cimd.SafeMetadataFetcher.fetch", return_value=(page, 3600)):
            asked = self.call("get", f"oauth/approval/?{self.query(address, redirect_uri='http://localhost:5555/callback')}")
        self.assertEqual((asked[0], asked[1].get("verified_site"), asked[1].get("returns_to")), (200, "claude.ai", "an app on this device"), asked)

    def test_client_documents_with_other_grants(self):
        """Claude's page also lists a way to log in that this site doesn't offer."""
        address, back = "https://claude.ai/oauth/mcp-oauth-client-metadata", "https://claude.ai/api/mcp/auth_callback"
        extra = "urn:ietf:params:oauth:grant-type:jwt-bearer"
        page = {"client_id": address, "client_name": "Claude", "redirect_uris": [back], "token_endpoint_auth_method": "none",
                "grant_types": ["authorization_code", "refresh_token", extra]}
        with mock.patch("oauth2_provider.cimd.SafeMetadataFetcher.fetch", return_value=(page, 3600)):
            status, asked = self.call("get", f"oauth/approval/?{self.query(address, redirect_uri=back)}")
            self.assertEqual((status, asked.get("verified_site"), asked.get("returns_to")), (200, "claude.ai", "claude.ai"), asked)
            code = self.approve(address, redirect_uri=back)["code"]
            status, given = self.exchange(grant_type="authorization_code", code=code, redirect_uri=back, client_id=address,
                                          code_verifier=VERIFIER, resource=settings.MCP_URL)
            self.assertEqual(status, 200, given)
            self.assertEqual(self.exchange(grant_type="refresh_token", refresh_token=given["refresh_token"], client_id=address)[0], 200)
            self.assertEqual(self.exchange(grant_type=extra, assertion="x", client_id=address)[0], 400)

        address = "https://other.example/client.json"
        page = {**page, "client_id": address, "grant_types": [extra]}
        with mock.patch("oauth2_provider.cimd.SafeMetadataFetcher.fetch", return_value=(page, 3600)):
            self.assertEqual(self.call("get", f"oauth/approval/?{self.query(address, redirect_uri=back)}")[0], 400)

    def test_registration_is_checked(self):
        for wrong in ({"redirect_uris": []}, {"redirect_uris": ["http://example.com/"]}, {"redirect_uris": ["javascript:alert(1)"]},
                      {"grant_types": ["client_credentials"]}, {"token_endpoint_auth_method": "private_key_jwt"}):
            self.assertEqual(self.register(**wrong)[0], 400, wrong)
        self.assertTrue(is_safe_redirect("cursor://anysphere.cursor-mcp/oauth/callback"))
        for unsafe in ("data:text/html,x", "https://user@evil.example/", "https://a.example/#x", "//evil.example", "file:///etc/passwd", " javascript:x"):
            self.assertFalse(is_safe_redirect(unsafe), unsafe)
        self.assertEqual({self.register()[0] for _ in range(20)}, {201, 429})

    def test_revoking(self):
        client = self.register()[1]["client_id"]
        given = self.tokens(client, self.approve(client)["code"])[1]
        self.assertEqual(Client().post("/api/oauth/revoke/", {"token": given["access_token"], "client_id": client}).status_code, 200)
        self.assertEqual(self.send("tools/list", token=given["access_token"])[0], 401)
