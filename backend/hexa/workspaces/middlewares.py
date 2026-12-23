from logging import getLogger

from django.http import HttpRequest

from hexa.workspaces.authentication import NotebookToken, WorkspaceToken

logger = getLogger(__name__)


# FIXME: This needs to be changed as it allows the user to query everything with just a simple workspace token.
#        We need to restrict the user's actions to only the workspace he is part of.
#        https://bluesquare.atlassian.net/browse/HEXA-1775
def workspace_token_authentication_middleware(get_response):
    """This middleware allows an user to be authenticated through a simple token linked to a workspace"""

    def middleware(request: HttpRequest):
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
                request.user = token.user
                request.workspace = token.workspace
                request.workspace_token = token
                request.bypass_two_factor = True
            elif NotebookToken.key_of(raw_token) is not None:
                # SDKs show it to the user, who would not know why their code stopped working
                request.authentication_error = NotebookToken.ENDED_MESSAGE

        return get_response(request)

    return middleware
