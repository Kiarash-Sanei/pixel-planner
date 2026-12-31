from django.urls import path

from planner import converters  # noqa: F401  Registers <date:...>.
from planner import views

urlpatterns = [
    path("api/me/", views.me),
    path("api/login/", views.log_in),
    path("api/logout/", views.log_out),
    path("api/profile/", views.profile),
    path("api/profile/avatar/", views.avatar),
    path("api/profile/password/", views.password),
    path("api/calendar/", views.calendar_link),
    path("api/calendar/<str:token>/", views.calendar_feed),
    path("api/days/", views.days),
    path("api/days/<date:date>/", views.day),
    path("api/diary/<date:date>/", views.diary),
    path("api/dates/", views.date_plans),
    path("api/dates/<date:date>/", views.date_plan),
    path("api/events/", views.events),
    path("api/events/<int:event_id>/", views.event),
    path("api/events/<int:event_id>/done/", views.event_done),
    path("api/hours/", views.hours),
]
