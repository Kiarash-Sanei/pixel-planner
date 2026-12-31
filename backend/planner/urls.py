from django.urls import path

from . import converters  # noqa: F401  Registers <date:...>.
from .api import account, calendar, dates, diary, events, moods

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
]
