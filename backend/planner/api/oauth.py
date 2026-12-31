"""Logging in AI agents with OAuth 2.1, so the password only ever goes to this site.

The user approves an agent on the site's /connect/ page. `oauth2_provider`
does the protocol; this adds discovery, registration and the page's data.
https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization
"""

import datetime
import json
import re
from urllib.parse import urlsplit

from django.conf import settings
from django.db.models import Exists, OuterRef
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from oauth2_provider.cimd import SafeMetadataFetcher
from oauth2_provider.exceptions import FatalClientError, OAuthToolkitError
from oauth2_provider.models import Application, Grant
from oauth2_provider.oauth2_backends import get_oauthlib_core
from oauth2_provider.views import RevokeTokenView, TokenView

from ..models import AgentConnection
from ..services import agents, limits
from ..services.problem import Problem
from .http import api

LOOPBACK = {"localhost", "127.0.0.1", "::1"}
UNSAFE_SCHEMES = {"javascript", "data", "vbscript", "file", "blob", "about", "ws", "wss", "ftp"}
UNUSED_FOR = datetime.timedelta(days=1)


def is_safe_redirect(address):
    """Web pages need https. Desktop apps use this computer's own address, or a scheme of their own."""
    try:
        parts = urlsplit(address)
        host = parts.hostname
    except ValueError:
        return False
    if parts.fragment or parts.username or re.search(r"[\s\x00-\x1f]", address):
        return False
    if parts.scheme == "https":
        return bool(host)
    if parts.scheme == "http":
        return host in LOOPBACK
    return bool(re.fullmatch(r"[a-z][a-z0-9+.-]*", parts.scheme)) and parts.scheme not in UNSAFE_SCHEMES


# Discovery


def _document(data):
    return JsonResponse(data, headers={"Access-Control-Allow-Origin": "*", "Cache-Control": "public, max-age=300"})


def resource_metadata(request, path=""):
    """What the MCP address accepts, and who gives out its tokens (RFC 9728)."""
    return _document({
        "resource": settings.MCP_URL,
        "authorization_servers": [settings.SITE_URL],
        "scopes_supported": list(agents.PERMISSIONS),
        "bearer_methods_supported": ["header"],
        "resource_name": "Pixel Planner",
    })


def server_metadata(request):
    """Where agents register, get approval and get tokens (RFC 8414)."""
    here = f"{settings.SITE_URL}/api/oauth"
    methods = ["none", "client_secret_post", "client_secret_basic"]
    return _document({
        "issuer": settings.SITE_URL,
        "authorization_endpoint": f"{settings.SITE_URL}/connect/",
        "token_endpoint": f"{here}/token/",
        "registration_endpoint": f"{here}/register/",
        "revocation_endpoint": f"{here}/revoke/",
        "scopes_supported": list(agents.PERMISSIONS),
        "response_types_supported": ["code"],
        "response_modes_supported": ["query"],
        "grant_types_supported": ["authorization_code", "refresh_token"],
        "code_challenge_methods_supported": ["S256"],
        "token_endpoint_auth_methods_supported": methods,
        "revocation_endpoint_auth_methods_supported": methods,
        "client_id_metadata_document_supported": True,
        "authorization_response_iss_parameter_supported": True,
    })


# Registration


def _refuse(description, error="invalid_client_metadata", status=400):
    return JsonResponse({"error": error, "error_description": description}, status=status)


@csrf_exempt
@never_cache
def register(request):
    """An agent introduces itself (RFC 7591). This gives it no access: the user still has to approve it."""
    if request.method != "POST":
        return _refuse("Use POST.", "invalid_request", 405)
    try:
        limits.allow(f"register:{limits.address_of(request)}", 20, 3600)
    except Problem as problem:
        return _refuse(str(problem), "temporarily_unavailable", 429)
    try:
        data = json.loads(request.body)
    except ValueError:
        data = None
    if not isinstance(data, dict):
        return _refuse("Send a JSON object.")
    redirects, name = data.get("redirect_uris"), data.get("client_name") or "Unnamed agent"
    if not isinstance(redirects, list) or not 1 <= len(redirects) <= 10 or not all(
            isinstance(one, str) and len(one) <= 500 and is_safe_redirect(one) for one in redirects):
        return _refuse("`redirect_uris` must hold 1 to 10 addresses that use https, this computer or an app's own scheme.", "invalid_redirect_uri")
    if not isinstance(name, str) or "\x00" in name:
        return _refuse("`client_name` must be text.")
    if "authorization_code" not in (data.get("grant_types") or ["authorization_code"]):
        return _refuse("Only the authorization_code grant is supported.")
    method = data.get("token_endpoint_auth_method") or "client_secret_basic"
    if method not in ("none", "client_secret_basic", "client_secret_post"):
        return _refuse("This `token_endpoint_auth_method` is not supported.")

    # Agents that registered but were never approved.
    mine = {"application": OuterRef("pk")}
    Application.objects.filter(
        ~Exists(AgentConnection.objects.filter(**mine)), ~Exists(Grant.objects.filter(**mine)),
        registration_source=Application.RegistrationSource.DCR, created__lt=datetime.datetime.now() - UNUSED_FOR).delete()

    application = Application(
        name=name[:100], redirect_uris=" ".join(redirects), registration_source=Application.RegistrationSource.DCR,
        client_type=Application.CLIENT_PUBLIC if method == "none" else Application.CLIENT_CONFIDENTIAL,
        authorization_grant_type=Application.GRANT_AUTHORIZATION_CODE)
    secret = application.client_secret  # Hashed when saved.
    application.save()
    return JsonResponse({
        "client_id": application.client_id,
        "client_id_issued_at": int(application.created.replace(tzinfo=datetime.UTC).timestamp()),
        **({} if method == "none" else {"client_secret": secret, "client_secret_expires_at": 0}),
        "client_name": application.name,
        "redirect_uris": redirects,
        "grant_types": ["authorization_code", "refresh_token"],
        "response_types": ["code"],
        "token_endpoint_auth_method": method,
    }, status=201)


class ClientDocumentFetcher(SafeMetadataFetcher):
    """Reads the page an agent uses as its ID (`CIMD_METADATA_FETCHER` in the settings).

    Agents list every grant they know, and Claude's page has one this site doesn't offer. The library
    refuses such a page, so keep only the grants offered here. The others stay unusable.
    """

    def fetch(self, client_id):
        page, max_age = super().fetch(client_id)
        grants = page.get("grant_types")
        if isinstance(grants, list) and "authorization_code" in grants:
            page = {**page, "grant_types": [name for name in grants if name in ("authorization_code", "refresh_token")]}
        return page, max_age


# Approval


def _read_request(request):
    """The agent asking, the permissions it wants and the details to finish with. Checks all of it."""
    query = request.GET.copy()
    # Agents may ask for scopes of other services, such as `offline_access`. Leave those out.
    wanted = [name for name in agents.PERMISSIONS if name in query.get("scope", "").split()] or list(agents.PERMISSIONS)
    query["scope"] = " ".join(wanted)
    request.GET = query
    request.META["QUERY_STRING"] = query.urlencode()
    try:
        _, credentials = get_oauthlib_core().validate_authorization_request(request)
    except OAuthToolkitError as error:
        reason = error.oauthlib_error.description or error.oauthlib_error.error
        raise Problem(f"This agent sent a wrong request, so it can't be connected. ({reason})")
    # The library accepts an empty challenge here, which would turn this protection off.
    if query.get("code_challenge_method") != "S256" or not re.fullmatch(r"[A-Za-z0-9_-]{43}", query.get("code_challenge", "")):
        raise Problem("This agent sent a wrong request, so it can't be connected. (It needs an S256 code challenge.)")
    if not is_safe_redirect(credentials["redirect_uri"]):
        raise Problem("This agent wants to send you to an unsafe address, so it can't be connected.")
    resources = query.getlist("resource")
    if not all(map(agents.for_this_server, resources)):
        raise Problem("This agent asked for access to a different server.")
    credentials["resource"] = resources or [settings.MCP_URL]
    return Application.objects.get(client_id=credentials["client_id"]), wanted, credentials


@api("GET", "POST")
def approval(request):
    """What the /connect/ page shows, for the query the agent sent there. POST approves or refuses it."""
    application, wanted, credentials = _read_request(request)
    address = urlsplit(credentials["redirect_uri"])
    if request.method == "GET":
        known = application.registration_source == Application.RegistrationSource.CIMD
        return JsonResponse({
            "name": application.name or "Unnamed agent",
            # Only an agent with a client document has proved which site it belongs to.
            "verified_site": urlsplit(application.client_id).hostname if known else None,
            "returns_to": "an app on this device" if address.scheme != "https" else address.hostname,
            "permissions": {name: agents.PERMISSIONS[name] for name in wanted},
        })
    allow = request.json.get("allow") is True
    chosen = agents.in_order(request.json.get("permissions")) if allow else []
    if not set(chosen) <= set(wanted):
        raise Problem("Choose only permissions the agent asked for.")
    try:
        target, *_ = get_oauthlib_core().create_authorization_response(request, chosen, credentials, allow)
    except FatalClientError:
        raise Problem("This agent sent a wrong request, so it can't be connected.")
    except OAuthToolkitError as error:  # Includes refusing: the agent is told, too.
        separator = "&" if address.query else "?"
        target = f"{credentials['redirect_uri']}{separator}{error.oauthlib_error.urlencoded}"
    else:
        agents.connect(request.user, application, chosen)
    return JsonResponse({"redirect": target})


# Tokens


def _limited(view):
    @csrf_exempt
    @never_cache
    def limited(request, *args, **kwargs):
        try:
            limits.allow(f"oauth:{limits.address_of(request)}", 120, 60)
        except Problem as problem:
            return _refuse(str(problem), "temporarily_unavailable", 429)
        return view(request, *args, **kwargs)

    return limited


token = _limited(TokenView.as_view())
revoke = _limited(RevokeTokenView.as_view())
