from functools import wraps

from django.http import HttpRequest, HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from hexa.app import get_hexa_app_configs
from hexa.notebooks.api import is_hub_request
from hexa.notebooks.credentials import NotebooksCredentials
from hexa.notebooks.models import NotebookSession
from hexa.security_events.decorators import audit_credentials
from hexa.workspaces.authentication import NotebookToken


def refuse_workspace_tokens(view):
    """Refuse requests made with a workspace token.

    The legacy connectors' credentials are shared with teams, not workspaces.
    """

    @wraps(view)
    def wrapper(request: HttpRequest, *args, **kwargs):
        if getattr(request, "workspace_token", None) is not None:
            return JsonResponse({}, status=403)
        return view(request, *args, **kwargs)

    return wrapper


@require_POST
def authenticate(request: HttpRequest) -> HttpResponse:
    """This API endpoint is called by the notebooks component to authenticate the current user using Django
    session authentication.
    """
    if not request.user.is_authenticated:
        return JsonResponse(
            {},
            status=401,
        )

    return JsonResponse(
        {"username": request.user.email},
        status=200,
    )


@require_POST
@refuse_workspace_tokens
def default_credentials(request: HttpRequest) -> HttpResponse:
    """This API endpoint is called by the notebooks component to get credentials as env variables.
    Every connector plugin can provide its own set of credentials (environment variables for S3 for example).
    """
    if not request.user.is_authenticated:
        return JsonResponse(
            {},
            status=401,
        )

    notebooks_credentials = NotebooksCredentials(request.user)

    # Set "Git in notebooks" feature flag
    notebooks_credentials.update_env(
        {
            "GIT_EXTENSION_ENABLED": "true"
            if notebooks_credentials.user.has_feature_flag("notebooks_git_extension")
            else "false"
        }
    )

    for app_config in get_hexa_app_configs(connector_only=True):
        credentials_functions = app_config.get_notebooks_credentials()
        for credentials_function in credentials_functions:
            credentials_function(notebooks_credentials)

    return JsonResponse(
        notebooks_credentials.to_dict(),
        status=200,
    )


@require_POST
@audit_credentials()
@refuse_workspace_tokens
def credentials(request: HttpRequest) -> HttpResponse:
    """This view is deprecated but is still used by Airflow when running Notebooks using Papermill.
    See https://github.com/BLSQ/openhexa-dags/blob/6fc0f54f95c4f3a6b89b3fff37c91cbeb7c6be1c/dags/papermill.py#L83

    """
    notebooks_credentials = NotebooksCredentials(request.user)

    if request.user.is_authenticated:
        # Set "Git in notebooks" feature flag
        notebooks_credentials.update_env(
            {
                "GIT_EXTENSION_ENABLED": "true"
                if notebooks_credentials.user.has_feature_flag(
                    "notebooks_git_extension"
                )
                else "false"
            }
        )

        for app_config in get_hexa_app_configs(connector_only=True):
            credentials_functions = app_config.get_notebooks_credentials()
            for credentials_function in credentials_functions:
                credentials_function(notebooks_credentials)

    if notebooks_credentials.authenticated:
        return JsonResponse(
            notebooks_credentials.to_dict(),
            status=200,
        )

    return JsonResponse(
        {},
        status=401,
    )


@require_POST
# JupyterHub calls it without the user's cookies, as servers also stop when culled.
@csrf_exempt
def end_session(request: HttpRequest) -> HttpResponse:
    """Called by JupyterHub when a notebook server stops, so that its token stops working.

    Takes the hub username, the workspace slug (the server name) and, when the hub still
    has it, the token it gave the server. Ending a session that is already gone succeeds.
    """
    if not is_hub_request(request, "notebook-session-end"):
        return JsonResponse({}, status=403)

    username = request.POST.get("username")
    workspace_slug = request.POST.get("workspace")
    if not username or not workspace_slug:
        return JsonResponse(
            {"error": "username and workspace are required"}, status=400
        )

    raw_token = request.POST.get("token")
    NotebookSession.objects.end(
        username=username,
        workspace_slug=workspace_slug,
        key=NotebookToken.key_of(raw_token) if raw_token else None,
    )
    return JsonResponse({})
