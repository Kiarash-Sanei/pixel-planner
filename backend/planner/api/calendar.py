from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404

from ..models import Profile
from ..services import account, calendar
from .http import api, parse_date


@api("GET", "POST", "DELETE")
def link(request):
    """The secret address other calendars can read. POST turns it on, DELETE makes the old address stop working."""
    if request.method == "POST":
        first, last = request.json.get("from"), request.json.get("to")
        if first is not None or last is not None:
            first, last = parse_date(first, "from"), parse_date(last, "to")
        profile = calendar.turn_on(request.user, request.json.get("zone"), first, last)
    elif request.method == "DELETE":
        profile = calendar.turn_off(request.user)
    else:
        profile = account.profile_of(request.user)
    return JsonResponse(calendar.link_json(profile))


@api("GET", "HEAD", public=True)
def feed(request, token):
    """The events in the chosen range as iCalendar. Google can't log in, so knowing the token is the permission."""
    profile = get_object_or_404(Profile.objects.select_related("user"), calendar_token=token)
    return HttpResponse(calendar.feed(profile), content_type="text/calendar; charset=utf-8")
