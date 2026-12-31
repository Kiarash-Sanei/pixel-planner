from django.http import JsonResponse

from ..services import events
from ..services.problem import Problem
from .http import api, no_content, parse_date, query_date


@api("GET", "POST")
def collection(request):
    """GET occurrences overlapping [from, to). POST creates an event."""
    if request.method == "POST":
        return JsonResponse(events.create(request.user, request.json), status=201)
    return JsonResponse({"events": events.between(request.user, query_date(request, "from"), query_date(request, "to"))})


@api("PUT", "DELETE")
def event(request, event_id):
    """Change or delete an event.

    A repeating event needs `occurrence`, the date being edited. With `scope=this`
    only that one changes; otherwise the whole series does.
    """
    date = parse_date(request.GET["occurrence"], "occurrence") if request.GET.get("occurrence") else None
    only_this = request.GET.get("scope") == "this"
    if request.method == "DELETE":
        events.remove(request.user, event_id, date, only_this)
        return no_content()
    return JsonResponse(events.change(request.user, event_id, request.json, date, only_this))


@api("PUT")
def done(request, event_id):
    """Mark one occurrence as done or not done."""
    if not isinstance(request.json.get("done"), bool):
        raise Problem("`done` must be true or false.")
    return JsonResponse(events.set_done(request.user, event_id, query_date(request, "occurrence"), request.json["done"]))


@api("GET")
def hours(request):
    """Minutes of done events per day and kind, for days in [from, to)."""
    return JsonResponse({"hours": events.hours(request.user, query_date(request, "from"), query_date(request, "to"))})
