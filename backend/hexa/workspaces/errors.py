from django.core.exceptions import PermissionDenied


class SecretValueUnavailable(PermissionDenied):
    """A workspace token asked the API for a secret value, which only pipeline runs get.

    Raised rather than returning null: every SDK raises on a GraphQL error with its
    message, so users learn what to change instead of getting a connection with empty
    fields. Kept out of `models` so the Sentry setup, loaded with the settings, can
    filter it out.
    """

    extensions = {"code": "SECRET_VALUE_UNAVAILABLE"}

    def __init__(self, connection_slug: str):
        super().__init__(
            f"The secret fields of connection '{connection_slug}' cannot be read with a "
            "workspace token. To use this connection outside OpenHEXA, define it in "
            "workspace.yaml or as environment variables."
        )
