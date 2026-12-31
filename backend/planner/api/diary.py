from django.http import JsonResponse

from ..services import diary
from .http import api


@api("GET", "PUT")
def day(request, date):
    """Read or write one day's diary, as the editor's HTML. `base` is the text the edit started from."""
    if request.method == "GET":
        return JsonResponse({"text": diary.read(request.user, date)})
    return JsonResponse({"text": diary.write(request.user, date, request.json.get("text"), request.json.get("base"))})
