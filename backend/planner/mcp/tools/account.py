import base64

from ...services import account, agents, clock, pictures
from ...services.problem import Problem
from ..registry import Images, choice, number, text, tool


def facts_of(user):
    profile = account.profile_of(user)
    return {"username": user.username, "name": profile.name, "nickname": profile.nickname,
            "time_zone": clock.zone_of(user), "main_calendar": profile.main_calendar, "has_picture": bool(profile.avatar)}


@tool("Get the profile", "read")
def get_profile(agent):
    """The user's username, name, nickname, time zone and picture. The nickname is what they like to be called."""
    picture = account.profile_of(agent.user).avatar
    return Images(facts_of(agent.user), *([(base64.b64encode(bytes(picture)).decode(), "image/jpeg")] if picture else []))


@tool("Change the profile", "account", name=text("Full name. Empty removes it.", maxLength=100),
      nickname=text("What the user likes to be called. Empty removes it.", maxLength=50),
      time_zone=text("Like Asia/Tehran. Decides what today is. The site also sets it on every visit."),
      main_calendar=choice("The calendar the site shows first.", *account.CALENDARS))
def update_profile(agent, time_zone=None, main_calendar=None, **names):
    """Change the user's name, nickname, time zone or main calendar. Anything left out keeps its value."""
    before = facts_of(agent.user)
    if names:
        account.save_names(agent.user, {key: names.get(key, before[key]) for key in ("name", "nickname")})
    if time_zone:
        clock.set_zone(agent.user, time_zone)
    if main_calendar:
        account.set_calendar(agent.user, main_calendar)
    if not names and not time_zone and not main_calendar:
        raise Problem("Say what to change.")
    return {"before": before, "after": facts_of(agent.user)}


@tool("Set the picture", "account", ["image"], image=text("The picture itself in base64: JPEG, PNG, WebP or GIF, under 3 MB. Not an address."))
def set_avatar(agent, image):
    """Set the user's profile picture. It is cropped to a small square."""
    account.save_avatar(agent.user, pictures.small_jpeg(image))
    return {"has_picture": True}


@tool("Remove the picture", "account")
def remove_avatar(agent):
    """Remove the user's profile picture."""
    account.save_avatar(agent.user, b"")
    return {"has_picture": False}


@tool("Change the password", "account", ["current", "new"], atomic=False,
      current=text("The current password."), new=text("The new one: at least 8 characters, not common, not only digits."))
def change_password(agent, current, new):
    """Change the user's password. Both passwords stay in this conversation, so suggest doing it on the site instead.
    Logs out every device and disconnects every other agent."""
    account.change_password(agent.user, current, new, keep=agent.connection)
    return {"changed": True}


@tool("List connected agents", "account", read_only=True)
def list_connected_agents(agent):
    """Every connected agent, what it may do, when it was last used, and the latest changes agents made."""
    return {"agents": [{**row, "is_you": row["id"] == agent.connection.pk} for row in agents.connections(agent.user)],
            "recent_changes": agents.recent_actions(agent.user)}


@tool("Disconnect an agent", "account", ["agent_id"], agent_id=number("Its `id` from list_connected_agents. Your own `id` logs you out."))
def disconnect_agent(agent, agent_id):
    """Disconnect an agent at once. It needs the user's approval to connect again."""
    row = agents.find(agent.user, agent_id)
    name = agents.connection_json(row)["name"]
    agents.disconnect(row)
    return {"disconnected": name}
