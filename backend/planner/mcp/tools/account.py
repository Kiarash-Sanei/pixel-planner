import base64

from ...services import account, clock
from ..registry import Images, tool


@tool("Get the profile", "read")
def get_profile(agent):
    """The user's username, name, nickname, time zone and picture. The nickname is what they like to be called."""
    profile = account.profile_of(agent.user)
    facts = {"username": agent.user.username, "name": profile.name, "nickname": profile.nickname,
             "time_zone": clock.zone_of(agent.user), "has_picture": bool(profile.avatar)}
    pictures = [(base64.b64encode(bytes(profile.avatar)).decode(), "image/jpeg")] if profile.avatar else []
    return Images(facts, *pictures)
