from django.urls import path

from . import converters  # noqa: F401  Registers <date:...>.
from .api import account, agents, calendar, dates, diary, events, moods, oauth
from .mcp.protocol import endpoint

urlpatterns = [
    path("me/", account.me),
    path("login/", account.log_in),
    path("logout/", account.log_out),
    path("profile/", account.profile),
    path("profile/zone/", account.zone),
    path("profile/avatar/", account.avatar),
    path("profile/password/", account.password),
    path("calendar/", calendar.link),
    path("calendar/<str:token>/", calendar.feed),
    path("days/", moods.days),
    path("days/<date:date>/", moods.day),
    path("diary/<date:date>/", diary.day),
    path("dates/", dates.plans),
    path("dates/<date:date>/", dates.plan),
    path("events/", events.collection),
    path("events/<int:event_id>/", events.event),
    path("events/<int:event_id>/done/", events.done),
    path("hours/", events.hours),
    path("agents/", agents.collection),
    path("agents/<int:agent_id>/", agents.agent),
    path("oauth/register/", oauth.register),
    path("oauth/approval/", oauth.approval),
    path("oauth/token/", oauth.token),
    path("oauth/revoke/", oauth.revoke),
    path("mcp/", endpoint),
    path("mcp", endpoint),  # Agents don't follow the redirect to the ending slash.
]
