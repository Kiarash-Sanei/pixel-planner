from django.http import JsonResponse

from ..services import dates
from .http import api, no_content, query_date


@api("GET")
def plans(request):
    """Dates planned for days in [from, to)."""
    return JsonResponse({"dates": dates.between(request.user, query_date(request, "from"), query_date(request, "to"))})


@api("PUT", "DELETE")
def plan(request, date):
    if request.method == "DELETE":
        dates.remove(request.user, date)
        return no_content()
    return JsonResponse(dates.save(request.user, date, request.json))
