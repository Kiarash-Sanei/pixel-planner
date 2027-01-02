"""Habits, search, earlier years, the weekly review, patterns, the assistant, and the file with everything."""

from django.http import JsonResponse

from ..services import assistant, backup, habits, insights, memories, reviews, search
from .http import api, no_content, parse_date


@api("GET", "POST")
def habit_collection(request):
    """GET every habit with the days it was done. POST adds one."""
    if request.method == "POST":
        return JsonResponse(habits.create(request.user, request.json), status=201)
    return JsonResponse({"habits": habits.all_json(request.user)})


@api("PUT", "DELETE")
def habit(request, habit_id):
    if request.method == "DELETE":
        habits.remove(request.user, habit_id)
        return no_content()
    return JsonResponse(habits.change(request.user, habit_id, request.json))


@api("PUT")
def habit_day(request, habit_id, date):
    """Mark a habit as done or not done on a day."""
    return JsonResponse(habits.set_done(request.user, habit_id, date, request.json.get("done")))


@api("POST")
def search_all(request):
    """Search everything. The text is in the body, so it never ends up in an address or a log."""
    return JsonResponse(search.find(request.user, request.json.get("query")))


@api("GET")
def earlier_years(request, date):
    return JsonResponse({"years": memories.on_this_day(request.user, date)})


@api("GET")
def patterns(request):
    return JsonResponse({"patterns": insights.find(request.user)})


@api("GET", "PUT")
def review(request, date):
    """The week a day is in. PUT saves what the user wrote about it; `base` is the text the edit started from."""
    if request.method == "PUT":
        return JsonResponse({"text": reviews.write(request.user, date, request.json.get("text"), request.json.get("base"))})
    return JsonResponse(reviews.review(request.user, date))


@api("GET", "PUT")
def everything(request):
    """GET all data as one file. PUT replaces all data with such a file."""
    if request.method == "PUT":
        return JsonResponse({"restored": backup.restore(request.user, request.json)})
    return JsonResponse(backup.export(request.user))


@api("GET", "PUT")
def assistant_state(request):
    """What the character has to say. PUT changes its settings."""
    return JsonResponse(assistant.change(request.user, request.json) if request.method == "PUT" else assistant.state(request.user))


@api("POST")
def assistant_dismiss(request):
    return JsonResponse(assistant.dismiss(request.user, request.json.get("key")))


@api("GET")
def assistant_comment(request):
    """A comment on something that was just done."""
    item, date = request.GET.get("id", ""), request.GET.get("date")
    return JsonResponse(assistant.comment(request.user, request.GET.get("action"), int(item) if item.isdecimal() and len(item) < 19 else None,
                                          parse_date(date, "date") if date else None))
