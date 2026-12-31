from django.http import JsonResponse

from ..services import moods
from ..services.problem import Problem
from .http import api, no_content


@api("GET", "POST", "PUT")
def days(request):
    """GET everything. POST merges days in; PUT replaces everything."""
    if request.method != "GET":
        moods.save_days(request.user, request.json.get("days"), replace=request.method == "PUT")
    return JsonResponse({"days": moods.all_days(request.user)})


@api("PUT", "DELETE")
def day(request, date):
    """Change one day. `base` is the entry the edit started from; a mismatch means someone else changed it."""
    body = request.json if isinstance(request.json, dict) else {}
    if request.method == "DELETE":
        moods.change_day(request.user, date, body.get("base"), None)
        return no_content()
    if body.get("entry") is None:
        raise Problem("Each entry must be an object.")
    return JsonResponse(moods.change_day(request.user, date, body.get("base"), body["entry"]))
