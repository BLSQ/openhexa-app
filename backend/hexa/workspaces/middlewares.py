from logging import getLogger

from django.http import HttpRequest

from hexa.workspaces.authentication import NotebookToken, WorkspaceToken
from hexa.workspaces.models import WorkspaceTokenUser

logger = getLogger(__name__)


def workspace_token_authentication_middleware(get_response):
    """Authenticate API requests that carry a workspace token.

    The caller acts as the token's owner, confined to its workspace. Tokens are only meant
    for the API: elsewhere (ex. the Django admin) they are ignored.
    """

    def middleware(request: HttpRequest):
        if not request.path.startswith("/graphql/"):
            return get_response(request)

        try:
            auth_type, raw_token = request.headers["Authorization"].split(" ")
        except KeyError:
            return get_response(request)  # No Authorization header
        except ValueError:
            logger.exception("workspace authentication error")
            return get_response(request)

        if auth_type.lower() == "bearer":
            token = WorkspaceToken.authenticate(raw_token)
            if token is not None:
                request.user = WorkspaceTokenUser.from_user(token.user, token.workspace)
                request.workspace = token.workspace
                request.workspace_token = token
                request.bypass_two_factor = True
            elif NotebookToken.key_of(raw_token) is not None:
                # SDKs show it to the user, who would not know why their code stopped working
                request.authentication_error = NotebookToken.ENDED_MESSAGE

        return get_response(request)

    return middleware
