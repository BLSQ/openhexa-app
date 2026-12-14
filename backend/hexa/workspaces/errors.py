from django.core.exceptions import PermissionDenied


class SecretValueUnavailable(PermissionDenied):
    """A workspace token asked the API for a secret value, which only pipeline runs get.

    Raised rather than returning null: every SDK raises on a GraphQL error with its
    message, so users of an outdated SDK or notebook server learn what to change instead
    of getting a connection with empty fields. Kept out of `models` so the Sentry setup,
    loaded with the settings, can filter it out.
    """

    extensions = {"code": "SECRET_VALUE_UNAVAILABLE"}

    def __init__(self, connection_slug: str, env_name: str):
        super().__init__(
            f"The secret fields of connection '{connection_slug}' are only available "
            "as environment variables. In an OpenHEXA notebook, update openhexa-sdk to "
            "its latest version and restart your notebook server. Elsewhere, set the "
            f"{env_name} environment variable."
        )
