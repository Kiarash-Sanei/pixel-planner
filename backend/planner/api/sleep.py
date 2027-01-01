from django.http import JsonResponse

from ..services import sleep
from .http import api, no_content, query_date


@api("GET")
def nights(request):
    """Minutes slept before each day in [from, to). Unknown nights are left out."""
    return JsonResponse({"sleep": sleep.between(request.user, query_date(request, "from"), query_date(request, "to"))})


@api("PUT", "DELETE")
def night(request, date):
    """PUT corrects a night by hand. DELETE goes back to the calculated time."""
    if request.method == "DELETE":
        sleep.reset(request.user, date)
        return no_content()
    return JsonResponse(sleep.correct(request.user, date, request.json.get("minutes")))
