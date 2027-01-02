from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction

from ..forms import ProfileForm
from ..models import Profile
from . import agents, limits
from .problem import Problem, check

MAX_AVATAR_BYTES = 200_000
CALENDARS = ("gregorian", "jalali")


def profile_of(user):
    return Profile.objects.filter(user=user).first() or Profile(user=user)


def user_json(user):
    profile = profile_of(user)
    return {
        "username": user.username,
        "name": profile.name,
        "nickname": profile.nickname,
        "time_zone": profile.time_zone,
        "main_calendar": profile.main_calendar,
        # Changes with every upload, so browsers never show an old picture.
        "avatar": f"/api/profile/avatar/?v={int(profile.updated_at.timestamp() * 1000)}" if profile.avatar else None,
    }


def save_names(user, names):
    check(ProfileForm(names, instance=profile_of(user))).save()


def set_calendar(user, name):
    if name not in CALENDARS:
        raise Problem("The main calendar can be gregorian or jalali.")
    profile = profile_of(user)
    profile.main_calendar = name
    profile.save()


def save_avatar(user, image):
    """Store a small JPEG. Empty bytes remove the picture."""
    if len(image) > MAX_AVATAR_BYTES:
        raise Problem("That picture is too large.")
    if image and not image.startswith(b"\xff\xd8\xff"):
        raise Problem("Send a JPEG picture.")
    profile = profile_of(user)
    profile.avatar = image
    profile.save()


def change_password(user, current, new, keep=None):
    """Also disconnects every agent, except `keep`."""
    if not isinstance(current, str) or not isinstance(new, str):
        raise Problem("Enter your current and new password.")
    attempts = limits.Attempts(f"change:{user.pk}")
    attempts.check()
    if not user.check_password(current):
        attempts.failed()
        raise Problem("Your current password is wrong.")
    try:
        validate_password(new, user)
    except ValidationError as error:
        raise Problem(" ".join(error.messages))
    with transaction.atomic():
        user.set_password(new)
        user.save(update_fields=["password"])
        agents.disconnect_all(user, keep)
