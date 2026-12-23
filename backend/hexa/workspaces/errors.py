from django.core.exceptions import PermissionDenied


class SecretValueUnavailable(PermissionDenied):
    """A workspace token asked the API for a secret value it may not read.

    Raised rather than returning null: every SDK raises on a GraphQL error with its
    message, so users learn what to change instead of getting a connection with empty
    fields. Kept out of `models` so the Sentry setup, loaded with the settings, can
    filter it out.
    """

    extensions = {"code": "SECRET_VALUE_UNAVAILABLE"}
    DEFAULT_HINT = (
        "In an OpenHEXA notebook, restart your notebook server. Outside OpenHEXA, "
        "define the connection in workspace.yaml or as environment variables."
    )

    def __init__(self, connection_slug: str, reason: str, hint: str | None = None):
        # Recorded in the security event of the refusal, never shown to the user
        self.reason = reason
        super().__init__(
            f"The secret fields of connection '{connection_slug}' cannot be read with "
            f"this token. {hint or self.DEFAULT_HINT}"
        )
