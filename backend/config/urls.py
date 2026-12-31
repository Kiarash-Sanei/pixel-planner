from django.urls import include, path, re_path

from planner.api import oauth

urlpatterns = [
    path("api/", include("planner.urls")),
    # Agents look for these at the site's root.
    re_path(r"^\.well-known/oauth-protected-resource(?:/api/mcp)?/?$", oauth.resource_metadata),
    re_path(r"^\.well-known/oauth-authorization-server/?$", oauth.server_metadata),
]
