"""What every JSON endpoint shares."""

import datetime
import json
from functools import wraps

from django.http import Http404, HttpResponse, JsonResponse
from django.views.decorators.cache import never_cache

from ..services.problem import Problem


def api(*methods, public=False):
    """JSON endpoint: checks method and login, parses the body, reports errors as JSON."""

    def decorate(view):
        @never_cache
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            try:
                if request.method not in methods:
                    raise Problem("Method not allowed.", 405)
                if not public and not request.user.is_authenticated:
                    raise Problem("Log in first.", 401)
                request.json = None
                if request.body:
                    try:
                        request.json = json.loads(request.body)
                    except ValueError:
                        raise Problem("Invalid JSON.")
                if request.method in ("POST", "PUT") and not isinstance(request.json, dict):
                    raise Problem("Send a JSON object.")
                return view(request, *args, **kwargs)
            except Problem as error:
                return JsonResponse({"error": str(error)}, status=error.status)
            except Http404:
                return JsonResponse({"error": "That no longer exists. Reload the page."}, status=404)

        return wrapped

    return decorate


def parse_date(value, name):
    try:
        return datetime.date.fromisoformat(value or "")
    except ValueError:
        raise Problem(f"`{name}` must be a date like 2026-12-31.")


def query_date(request, name):
    return parse_date(request.GET.get(name), name)


def no_content():
    return HttpResponse(status=204)
