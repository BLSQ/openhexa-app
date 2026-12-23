import json
import uuid
from urllib.parse import urlencode, urlparse

from django.conf import settings
from django.core.exceptions import DisallowedRedirect
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect
from django.template.loader import render_to_string
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from oauth2_provider.models import Application
from oauth2_provider.settings import oauth2_settings
from oauth2_provider.views import AuthorizationView

from hexa.mcp.server import get_tools_list
from hexa.oauth.scopes import GIT_SCOPE, MCP_SCOPE

# Clients whose callback must be opened in the browser: the Claude desktop app, for
# instance, only finishes once claude.ai's callback page hands control back to it.
# The others get a success page that calls their callback in the background.
NAVIGATE_CALLBACK_HOSTS = {"callback.mistral.ai", "claude.ai"}


def mcp_tools() -> list[dict]:
    """The MCP tool list shown on the consent and success pages."""
    return [
        {"name": t["name"], "description": t.get("description", "")}
        for t in get_tools_list()
    ]


def get_base_url(request: HttpRequest) -> str:
    """Build the base URL from the incoming request so it matches the public-facing host."""
    scheme = "https" if request.is_secure() else request.scheme
    host = request.get_host()
    if request.headers.get("X-Forwarded-Proto") == "https":
        scheme = "https"
    if request.headers.get("X-Forwarded-Host"):
        host = request.headers["X-Forwarded-Host"]
    return f"{scheme}://{host}"


def protected_resource_metadata(request: HttpRequest) -> JsonResponse:
    """RFC 9728 — OAuth Protected Resource Metadata."""
    base_url = get_base_url(request)
    return JsonResponse(
        {
            "resource": f"{base_url}/mcp/",
            "authorization_servers": [base_url],
            "scopes_supported": ["openhexa:mcp"],
            "bearer_methods_supported": ["header"],
        }
    )


def _server_metadata(request: HttpRequest) -> dict:
    base_url = get_base_url(request)
    return {
        "issuer": base_url,
        "authorization_endpoint": f"{base_url}/oauth/authorize/",
        "token_endpoint": f"{base_url}/oauth/token/",
        "registration_endpoint": f"{base_url}/oauth/register/",
        "scopes_supported": ["openhexa:mcp"],
        "response_types_supported": ["code"],
        "grant_types_supported": ["authorization_code", "refresh_token"],
        "code_challenge_methods_supported": ["S256"],
        "token_endpoint_auth_methods_supported": [
            "client_secret_basic",
            "client_secret_post",
            "none",
        ],
    }


def oauth_server_metadata(request: HttpRequest) -> JsonResponse:
    """RFC 8414 — OAuth Authorization Server Metadata."""
    return JsonResponse(_server_metadata(request))


def openid_configuration(request: HttpRequest) -> JsonResponse:
    """OpenID Connect Discovery — same metadata as RFC 8414 for compatibility."""
    return JsonResponse(_server_metadata(request))


def is_unambiguous_redirect_uri(uri) -> bool:
    r"""Whether the host `urlparse` sees is the only host the URI can resolve to.

    The stored redirect URIs are split on whitespace, so whitespace would register
    extra URIs that skipped the host check. Browsers read `\` as `/`, so
    `https://evil.com\@claude.ai` parses as claude.ai but opens evil.com.
    """
    if not isinstance(uri, str):
        return False
    if any(c.isspace() or not c.isprintable() or c == "\\" for c in uri):
        return False
    parsed = urlparse(uri)
    return not (parsed.username or parsed.password or parsed.fragment)


@csrf_exempt
@require_POST
def dynamic_client_registration(request: HttpRequest) -> JsonResponse:
    """RFC 7591 — Dynamic Client Registration."""
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, ValueError):
        return JsonResponse({"error": "invalid_request"}, status=400)

    redirect_uris = data.get("redirect_uris", [])
    client_name = data.get("client_name", "MCP Client")

    if not redirect_uris or not isinstance(redirect_uris, list):
        return JsonResponse(
            {
                "error": "invalid_client_metadata",
                "error_description": "redirect_uris must be a non-empty list",
            },
            status=400,
        )

    loopback_hosts = {"localhost", "127.0.0.1"}
    allowed_hosts = settings.OAUTH2_ALLOWED_REDIRECT_URI_HOSTS
    for uri in redirect_uris:
        if not is_unambiguous_redirect_uri(uri):
            return JsonResponse(
                {
                    "error": "invalid_redirect_uri",
                    "error_description": "Redirect URI is malformed",
                },
                status=400,
            )
        parsed = urlparse(uri)
        host = parsed.hostname
        scheme = parsed.scheme
        if host not in allowed_hosts:
            return JsonResponse(
                {
                    "error": "invalid_redirect_uri",
                    "error_description": f"Redirect URI host '{host}' is not allowed",
                },
                status=400,
            )
        if scheme != "https" and not (scheme == "http" and host in loopback_hosts):
            return JsonResponse(
                {
                    "error": "invalid_redirect_uri",
                    "error_description": "Redirect URI must use https, or http for loopback hosts",
                },
                status=400,
            )

    client_id = uuid.uuid4().hex
    token_endpoint_auth_method = data.get("token_endpoint_auth_method", "none")

    if token_endpoint_auth_method == "none":
        client_type = Application.CLIENT_PUBLIC
        client_secret = ""
    else:
        client_type = Application.CLIENT_CONFIDENTIAL
        client_secret = uuid.uuid4().hex

    application = Application.objects.create(
        name=client_name,
        client_id=client_id,
        client_secret=client_secret,
        client_type=client_type,
        authorization_grant_type=Application.GRANT_AUTHORIZATION_CODE,
        redirect_uris=" ".join(redirect_uris),
        skip_authorization=False,
    )

    response_data = {
        "client_id": application.client_id,
        "client_name": client_name,
        "redirect_uris": redirect_uris,
        "grant_types": ["authorization_code", "refresh_token"],
        "token_endpoint_auth_method": token_endpoint_auth_method,
    }
    if client_secret:
        response_data["client_secret"] = client_secret

    return JsonResponse(response_data, status=201)


MCP_CONSENT_PATH = "/mcp/authorize"

# Forwarded to the consent screen, which hands them straight back to this view.
# An allow list rather than the whole query string: nothing else is needed, and
# reflecting arbitrary caller input into a redirect is worth avoiding even where
# the host is fixed and the values are escaped.
CONSENT_PARAMS = (
    "client_id",
    "redirect_uri",
    "response_type",
    "scope",
    "state",
    "nonce",
    "code_challenge",
    "code_challenge_method",
    "claims",
)


class OAuthAuthorizeView(AuthorizationView):
    login_url = "/login"

    def get(self, request, *args, **kwargs):
        scopes = request.GET.get("scope", "").split()
        # Combined scopes go on to the base view, where the validator refuses them.
        if scopes == [MCP_SCOPE] and request.user.is_authenticated:
            params = urlencode(
                {
                    name: request.GET[name]
                    for name in CONSENT_PARAMS
                    if name in request.GET
                }
            )
            return redirect(
                f"{settings.NEW_FRONTEND_DOMAIN}{MCP_CONSENT_PATH}/?{params}"
            )
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        scopes = self.request.GET.get("scope", "").split()
        if MCP_SCOPE in scopes:
            context["tools"] = mcp_tools()
        context["is_git"] = GIT_SCOPE in scopes
        return context

    def redirect(self, redirect_to, application):
        request = getattr(self, "request", None)
        scope = ""
        if request is not None:
            scope = request.POST.get("scope") or request.GET.get("scope") or ""
        parsed = urlparse(redirect_to)
        if (
            parsed.scheme not in ("http", "https")
            or parsed.hostname in NAVIGATE_CALLBACK_HOSTS
        ):
            return super().redirect(redirect_to, application)
        # The page fetches `redirect_to` from JavaScript, so a `javascript:` URI
        # would run on this origin. The base class checks the scheme in its redirect
        # response, which this page replaces.
        allowed_schemes = (
            oauth2_settings.ALLOWED_REDIRECT_URI_SCHEMES
            if application is None
            else application.get_allowed_schemes()
        )
        if parsed.scheme not in allowed_schemes:
            raise DisallowedRedirect("Redirect URI scheme is not allowed")
        context = {"redirect_uri": redirect_to}
        if MCP_SCOPE in scope.split() and application is not None:
            context["client_name"] = application.name
            context[
                "settings_url"
            ] = f"{settings.NEW_FRONTEND_DOMAIN}/user/account#mcp-connections"
        html = render_to_string("oauth2_provider/authorized.html", context)
        return HttpResponse(html)


def forgejo_authorize(request: HttpRequest) -> HttpResponse:
    if not request.GET.get("scope"):
        params = request.GET.copy()
        params["scope"] = GIT_SCOPE
        return redirect(f"/oauth/authorize/?{params.urlencode()}")
    return OAuthAuthorizeView.as_view()(request)
