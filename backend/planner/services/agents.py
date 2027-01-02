"""AI agents that may act for the user: who is connected, what they may do, and what they did."""

import datetime
import hashlib
import secrets
from dataclasses import dataclass

from django.conf import settings
from django.db import transaction
from django.shortcuts import get_object_or_404
from oauth2_provider.models import AccessToken, Application, Grant, RefreshToken, set_token_value

from ..models import AgentAction, AgentConnection
from .problem import Problem

PERMISSIONS = {
    "read": "See moods, notes, tags, events, tasks, sleep, books, habits, hours and your name",
    "private": "See the diary, dates and weekly reflections, and change them if it may also write",
    "write": "Add and change moods, events, tasks, sleep, books, habits, diary text and dates",
    "delete": "Delete moods, events, tasks, sleep corrections, books, habits, diary text and dates",
    "account": "Change your profile and password, your Google Calendar link and connected agents",
}
MAX_TOKEN_DAYS = 365
TOKEN_PREFIX = "pixel_"


@dataclass
class Agent:
    """A connected agent during one request."""

    connection: AgentConnection
    permissions: set

    @property
    def user(self):
        return self.connection.user

    def can(self, permission):
        return permission in self.permissions


def in_order(names):
    if not isinstance(names, list) or not names or not all(isinstance(name, str) and name in PERMISSIONS for name in names):
        raise Problem("Choose at least one permission.")
    return [name for name in PERMISSIONS if name in names]


def for_this_server(resource):
    """Whether a token's audience is this server. The ending slash doesn't matter."""
    return resource.rstrip("/") == settings.MCP_URL.rstrip("/")


def identify(raw):
    """The agent a token belongs to, or None."""
    token = (AccessToken.objects.select_related("user", "application")
             .filter(token_checksum=hashlib.sha256(raw.encode()).hexdigest()).first())
    if not token or token.is_expired() or not token.user or not token.user.is_active:
        return None
    if not token.resource or not all(map(for_this_server, token.resource)):
        return None
    connection = AgentConnection.objects.select_related("user", "application").filter(user=token.user, application=token.application).first()
    if not connection:
        return None
    now = datetime.datetime.now()
    if not connection.last_used_at or now - connection.last_used_at > datetime.timedelta(minutes=1):
        connection.last_used_at = now
        connection.save(update_fields=["last_used_at"])
    return Agent(connection, set(token.scope.split()) & set(connection.permissions))


def connect(user, application, permissions):
    """Remember an approved agent. Approving it again replaces what it may do."""
    return AgentConnection.objects.update_or_create(
        user=user, application=application, defaults={"permissions": in_order(permissions)})[0]


@transaction.atomic
def create_token(user, name, permissions, days):
    """A token for agents that can't log in through the browser. Returns it once; only a hash is kept."""
    if not isinstance(name, str) or not name.strip() or len(name) > 100 or "\x00" in name:
        raise Problem("Name the agent, with up to 100 characters.")
    if type(days) is not int or not 1 <= days <= MAX_TOKEN_DAYS:
        raise Problem("Choose between 1 and 365 days.")
    permissions = in_order(permissions)
    application = Application.objects.create(
        name=name.strip(), client_type=Application.CLIENT_CONFIDENTIAL,
        authorization_grant_type=Application.GRANT_CLIENT_CREDENTIALS)  # Its secret is never shown, so only the token works.
    raw = TOKEN_PREFIX + secrets.token_urlsafe(32)
    token = AccessToken(user=user, application=application, scope=" ".join(permissions), resource=[settings.MCP_URL],
                        expires=datetime.datetime.now() + datetime.timedelta(days=days))
    set_token_value(token, raw)
    token.save()
    return connect(user, application, permissions), raw


def find(user, agent_id):
    return get_object_or_404(user.agent_connections.select_related("application", "user"), pk=agent_id)


@transaction.atomic
def disconnect(connection):
    """Its tokens stop working at once."""
    mine = {"user": connection.user, "application": connection.application}
    application = connection.application
    connection.delete()
    Grant.objects.filter(**mine).delete()
    RefreshToken.objects.filter(**mine).delete()
    AccessToken.objects.filter(**mine).delete()
    if application.registration_source == Application.RegistrationSource.MANUAL:
        application.delete()


def disconnect_all(user, keep=None):
    for connection in user.agent_connections.exclude(pk=keep.pk if keep else None):
        disconnect(connection)


def connection_json(connection):
    by_token = connection.application.authorization_grant_type == Application.GRANT_CLIENT_CREDENTIALS
    token = AccessToken.objects.filter(application=connection.application, user=connection.user).first() if by_token else None
    return {
        "id": connection.pk,
        "name": connection.application.name or "Unnamed agent",
        "permissions": connection.permissions,
        "connected_at": connection.created_at.isoformat(timespec="minutes") + "Z",
        "last_used_at": connection.last_used_at.isoformat(timespec="minutes") + "Z" if connection.last_used_at else None,
        "expires_at": token.expires.date().isoformat() if token else None,
    }


def connections(user):
    return [connection_json(row) for row in user.agent_connections.select_related("application", "user").order_by("-created_at")]


def record(agent, tool, target):
    """What was changed and when, but never the text itself."""
    AgentAction.objects.create(user=agent.user, agent=agent.connection.application.name or "Unnamed agent",
                               tool=tool, target=str(target)[:100])


def recent_actions(user):
    return [{"agent": row.agent, "tool": row.tool, "target": row.target, "at": row.at.isoformat(timespec="minutes") + "Z"}
            for row in user.agent_actions.order_by("-pk")[:50]]
