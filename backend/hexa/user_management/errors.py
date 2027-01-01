from django.core.exceptions import PermissionDenied


class AuthenticationError(PermissionDenied):
    extensions = {"code": "UNAUTHENTICATED"}
    message = "Resolver requires an authenticated user"

    def __init__(self, message: str | None = None):
        if message is not None:
            self.message = message
        super().__init__(self.message)


class WorkspaceTokenScopeError(PermissionDenied):
    """A workspace token was used for something outside its workspace.

    Its code is not UNAUTHENTICATED, which the CLI reports as an invalid token.
    """

    extensions = {"code": "WORKSPACE_TOKEN_OUT_OF_SCOPE"}

    def __init__(self, workspace_slug: str, refused_objects=()):
        self.refused_objects = list(refused_objects)
        super().__init__(
            f"This token only gives access to the workspace '{workspace_slug}': it "
            "cannot be used for this action."
        )
