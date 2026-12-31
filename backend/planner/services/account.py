from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from ..forms import ProfileForm
from ..models import Profile
from .problem import Problem, check

MAX_AVATAR_BYTES = 200_000


def profile_of(user):
    return Profile.objects.filter(user=user).first() or Profile(user=user)


def user_json(user):
    profile = profile_of(user)
    return {
        "username": user.username,
        "name": profile.name,
        "nickname": profile.nickname,
        "time_zone": profile.time_zone,
        # Changes with every upload, so browsers never show an old picture.
        "avatar": f"/api/profile/avatar/?v={int(profile.updated_at.timestamp() * 1000)}" if profile.avatar else None,
    }


def save_names(user, names):
    check(ProfileForm(names, instance=profile_of(user))).save()


def save_avatar(user, image):
    """Store a small JPEG. Empty bytes remove the picture."""
    if len(image) > MAX_AVATAR_BYTES:
        raise Problem("That picture is too large.")
    if image and not image.startswith(b"\xff\xd8\xff"):
        raise Problem("Send a JPEG picture.")
    profile = profile_of(user)
    profile.avatar = image
    profile.save()


def change_password(user, current, new):
    if not isinstance(current, str) or not isinstance(new, str):
        raise Problem("Enter your current and new password.")
    if not user.check_password(current):
        raise Problem("Your current password is wrong.")
    try:
        validate_password(new, user)
    except ValidationError as error:
        raise Problem(" ".join(error.messages))
    user.set_password(new)
    user.save(update_fields=["password"])
