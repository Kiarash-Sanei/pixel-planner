from django.http import JsonResponse

from ..services import agents
from .http import api, no_content


@api("GET", "POST")
def collection(request):
    """Connected agents and what they changed. POST creates a token, which is only shown this once."""
    created = {}
    if request.method == "POST":
        _, token = agents.create_token(request.user, request.json.get("name"), request.json.get("permissions"), request.json.get("days"))
        created = {"token": token}
    return JsonResponse({
        **created,
        "permissions": agents.PERMISSIONS,
        "agents": agents.connections(request.user),
        "actions": agents.recent_actions(request.user),
    }, status=201 if created else 200)


@api("DELETE")
def agent(request, agent_id):
    agents.disconnect(agents.find(request.user, agent_id))
    return no_content()
