import time
from logging import getLogger
from urllib.parse import quote

from django.conf import settings
from django.core.signing import BadSignature, Signer
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.http.response import HttpResponseBase
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods, require_POST

from hexa.databases.api import get_db_server_credentials
from hexa.files import storage
from hexa.pipelines.models import PipelineRun, PipelineRunState
from hexa.security_events.decorators import audit_credentials
from hexa.user_management.utils import is_two_factor_pending
from hexa.workspaces.authentication import WorkspaceToken
from hexa.workspaces.connection_proxy import (
    PROXIED_METHODS,
    authenticate_proxy_token,
    check_rate_limit,
    error_response,
    forward_request,
)
from hexa.workspaces.models import (
    Workspace,
    WorkspaceMembership,
    build_notebooks_server_hash,
)

# ease patching

logger = getLogger(__name__)


@require_POST
@csrf_exempt
# Successful fetches by pipeline runs are routine and already traced by PipelineRun.
@audit_credentials(
    record_success=lambda request: not request.headers.get("Authorization")
)
def credentials(request: HttpRequest, workspace_slug: str = None) -> HttpResponse:
    """This API endpoint is called by the notebooks component to get credentials for Jupyterhub.
    In addition to basic user information, every connector plugin can provide its own set of credentials (environment
    variables for S3 for example).

    workspace_slug is optional, if not provided, the workspace will be extracted from the request body.
    """
    workspace_slug = (
        request.POST.get("workspace", None)
        if workspace_slug is None
        else workspace_slug
    )

    if not workspace_slug:
        return JsonResponse({"error": "No workspace given"}, status=400)

    try:
        workspace = Workspace.objects.get(slug=workspace_slug, archived=False)
    except Workspace.DoesNotExist:
        return JsonResponse({}, status=404)

    # In a pipeline
    if request.headers.get("Authorization"):
        auth_type, token = request.headers.get("Authorization", " ").split(" ")
        if auth_type.lower() != "bearer":
            return JsonResponse(
                {"error": "Authorization header should start with 'bearer'"}, status=401
            )
        try:
            access_token = Signer().unsign_object(token)
            # Validate that the token is valid and matches a run of the given workspace
            pipeline_run = PipelineRun.objects.get(
                pipeline__workspace=workspace,
                access_token=access_token,
                state=PipelineRunState.RUNNING,
            )
            server_hash = str(pipeline_run.id)
            pg_application_name = f"{workspace.slug} - {pipeline_run.pipeline.name} (run {pipeline_run.id})"
        except BadSignature:
            return JsonResponse({"error": "Token signature is invalid"}, status=401)
        except PipelineRun.DoesNotExist:
            return JsonResponse(
                {},
                status=404,
            )
    elif request.user.is_authenticated and not is_two_factor_pending(request):
        if not request.user.has_perm("workspaces.launch_notebooks", workspace):
            return JsonResponse(
                {"error": "User does not have permission to launch notebooks"},
                status=401,
            )

        membership = WorkspaceMembership.objects.filter(
            workspace=workspace, user=request.user
        ).first()
        server_hash = build_notebooks_server_hash(workspace.id, request.user.id)
        token = WorkspaceToken.issue(
            user=request.user, workspace=workspace, membership=membership
        ).sign()
        pg_application_name = f"notebook /user/{request.user.email}/{workspace_slug}"
    else:
        return JsonResponse(
            {},
            status=401,
        )

    # Populate the environment variables with the connections of the workspace
    env = {
        "WORKSPACE_BUCKET_NAME": workspace.bucket_name,
    }

    # Database credentials
    db_credentials = get_db_server_credentials()

    # Add application_name to Postgres connection URL for better connection tracking
    separator = "&" if "?" in workspace.db_url else "?"
    db_url = (
        f"{workspace.db_url}{separator}application_name={quote(pg_application_name)}"
    )

    env.update(
        {
            "WORKSPACE_DATABASE_DB_NAME": workspace.db_name,
            "WORKSPACE_DATABASE_HOST": workspace.db_host,
            "WORKSPACE_DATABASE_PORT": db_credentials["port"],
            "WORKSPACE_DATABASE_USERNAME": workspace.db_name,
            "WORKSPACE_DATABASE_PASSWORD": workspace.db_password,
            "WORKSPACE_DATABASE_URL": db_url,
        }
    )

    # Bucket credentials
    env.update(
        {
            "WORKSPACE_STORAGE_ENGINE": storage.storage_type,
            **storage.get_bucket_mount_config(workspace.bucket_name),
        }
    )

    # Custom Docker image for the workspace if appropriate
    image = (
        workspace.docker_image
        if workspace.docker_image != ""
        else settings.DEFAULT_WORKSPACE_IMAGE
    )

    # SDK Credentials
    env.update({"HEXA_TOKEN": token})

    return JsonResponse(
        {"env": env, "notebooks_server_hash": server_hash, "image": image},
        status=200,
    )


@require_http_methods(PROXIED_METHODS)
@csrf_exempt  # Only the bearer token gives access, and browsers never send it on their own
def connection_proxy(
    request: HttpRequest, connection_id: str, path: str
) -> HttpResponseBase:
    """Forward a request to the API of a connection, see `connection_proxy.py`."""
    scheme, _, raw_token = request.headers.get("Authorization", "").partition(" ")
    access = (
        authenticate_proxy_token(raw_token, connection_id)
        if scheme.lower() == "bearer"
        else None
    )
    if access is None:
        return error_response(
            "INVALID_TOKEN", "The proxy token is missing, expired or revoked.", 401
        )

    user, proxy = access
    start = time.monotonic()
    if retry_after := check_rate_limit(user, proxy):
        response = error_response(
            "RATE_LIMITED", "Too many requests, try again later.", 429
        )
        response["Retry-After"] = str(retry_after)
    else:
        response = forward_request(request, proxy, path)
    logger.info(
        "connection proxy %s %s",
        request.method,
        response.status_code,
        extra={
            "connection_proxy": {
                "workspace": proxy.connection.workspace.slug,
                "connection": proxy.connection.slug,
                "user": str(user.id),
                "method": request.method,
                # Without the query string, which can hold personal data
                "path": path,
                "status": response.status_code,
                "duration_ms": round((time.monotonic() - start) * 1000),
            }
        },
    )
    return response
