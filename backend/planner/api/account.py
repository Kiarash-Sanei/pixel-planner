import base64
import binascii

from django.contrib.auth import authenticate, get_user_model, login, logout, update_session_auth_hash
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie

from ..services import account, clock, limits
from ..services.problem import Problem
from .http import api, no_content


@ensure_csrf_cookie
@api("GET", public=True)
def me(request):
    return JsonResponse(account.user_json(request.user) if request.user.is_authenticated else {"username": None})


@api("POST", public=True)
def log_in(request):
    username, password = request.json.get("username"), request.json.get("password")
    if not isinstance(username, str) or not isinstance(password, str) or "\x00" in username:
        raise Problem("Enter your username and password.")
    attempts = limits.Attempts(limits.address_of(request))
    attempts.check()
    # Phones like to change capitalization, so usernames ignore it.
    match = get_user_model().objects.filter(username__iexact=username.strip()).first()
    user = authenticate(request, username=match.username if match else username, password=password)
    if user is None:
        attempts.failed()
        raise Problem("Wrong username or password.", 401)
    login(request, user)
    return JsonResponse(account.user_json(user))


@api("POST", public=True)
def log_out(request):
    logout(request)
    return no_content()


@api("PUT")
def profile(request):
    account.save_names(request.user, request.json)
    return JsonResponse(account.user_json(request.user))


@api("PUT")
def zone(request):
    """The browser's time zone, which decides what today is."""
    clock.set_zone(request.user, request.json.get("time_zone"))
    return JsonResponse(account.user_json(request.user))


@api("PUT")
def main_calendar(request):
    """The calendar the site shows first."""
    account.set_calendar(request.user, request.json.get("main_calendar"))
    return JsonResponse(account.user_json(request.user))


@api("GET", "PUT", "DELETE")
def avatar(request):
    """The picture itself on GET. PUT takes `image`, a base64 JPEG."""
    if request.method == "GET":
        found = account.profile_of(request.user).avatar
        if not found:
            raise Problem("There is no picture.", 404)
        return HttpResponse(bytes(found), content_type="image/jpeg")
    image = b""
    if request.method == "PUT":
        try:
            image = base64.b64decode(request.json.get("image") or "", validate=True)
        except (TypeError, ValueError, binascii.Error):
            image = b""
        if not image:
            raise Problem("Send a JPEG picture.")
    account.save_avatar(request.user, image)
    return JsonResponse(account.user_json(request.user))


@api("PUT")
def password(request):
    """Change the password. Other devices are logged out; this one stays in."""
    account.change_password(request.user, request.json.get("current"), request.json.get("new"))
    update_session_auth_hash(request, request.user)
    return no_content()
