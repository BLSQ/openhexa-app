import hmac
import typing

import requests
from django.conf import settings
from django.http import HttpRequest
from django.utils.crypto import constant_time_compare

REQUEST_TIMEOUT = 30


def is_hub_request(request: HttpRequest, purpose: str) -> bool:
    """Whether JupyterHub itself sent the request, rather than a user's browser.

    The header is derived from the API token and `purpose`, so that leaking it gives no
    control over the hub, and only allows the action it was made for. Must match
    `hub_proof` in openhexa-notebooks.
    """
    if not settings.HUB_API_TOKEN:
        return False
    expected = hmac.new(
        settings.HUB_API_TOKEN.encode(), purpose.encode(), "sha256"
    ).hexdigest()
    return constant_time_compare(request.headers.get("X-Hub-Token", ""), expected)


def get_user(username: str) -> typing.Optional[typing.Mapping[str, typing.Any]]:
    user_response = requests.get(
        f"{settings.NOTEBOOKS_HUB_URL}/api/users/{username}",
        headers={"Authorization": f"token {settings.HUB_API_TOKEN}"},
        timeout=REQUEST_TIMEOUT,
    )
    if user_response.status_code == 404:
        return None
    user_response.raise_for_status()

    return user_response.json()


def create_user(username: str):
    user_response = requests.post(
        f"{settings.NOTEBOOKS_HUB_URL}/api/users/{username}",
        headers={"Authorization": f"token {settings.HUB_API_TOKEN}"},
        timeout=REQUEST_TIMEOUT,
    )
    user_response.raise_for_status()


def create_server(
    username: str,
    server_name: str,
    cookies: typing.Mapping[str, str],
    profile: str = None,
):
    body = {"profile": profile} if profile else None
    server_response = requests.post(
        f"{settings.NOTEBOOKS_HUB_URL}/api/users/{username}/servers/{server_name}",
        headers={"Authorization": f"token {settings.HUB_API_TOKEN}"},
        cookies=cookies,
        json=body,
        timeout=REQUEST_TIMEOUT,
    )
    server_response.raise_for_status()


def server_ready(
    username: str, server_name: str = "", timeout: int = REQUEST_TIMEOUT
) -> bool:
    r = requests.get(
        f"{settings.NOTEBOOKS_HUB_URL}/api/users/{username}",
        headers={"Authorization": f"token {settings.HUB_API_TOKEN}"},
        timeout=timeout,
    )
    r.raise_for_status()
    user_model = r.json()
    servers = user_model.get("servers", {})
    if server_name not in servers:
        return False

    server = servers[server_name]
    return server["ready"]
