import logging
import os

import sentry_sdk
from sentry_sdk.integrations.django import DjangoIntegration
from sentry_sdk.integrations.logging import LoggingIntegration, ignore_logger
from sentry_sdk.scrubber import DEFAULT_DENYLIST, EventScrubber

from hexa.user_management.errors import AuthenticationError, WorkspaceTokenScopeError
from hexa.workspaces.errors import SecretValueUnavailable


def setup_sentry(dsn):
    # Ignore "Invalid HTTP_HOST header" errors
    # as crawlers/bots hit the production hundreds of times per day
    # with the IP instead of the host
    ignore_logger("django.security.DisallowedHost")

    # Sampling rate
    traces_sample_rate = float(os.environ.get("SENTRY_TRACES_SAMPLE_RATE", "1.0"))

    def _is_chained_exception(hint, exc_class, max_depth=10):
        exc = (hint.get("exc_info") or (None, None, None))[1]
        for _ in range(max_depth):
            if exc is None:
                return False
            if isinstance(exc, exc_class):
                return True
            exc = exc.__cause__ or exc.__context__
        return False

    def before_send(event, hint):
        # Connection test failures are expected user errors (wrong credentials, unreachable host, etc.)
        # The error is already returned to the UI — no need to report to Sentry
        if event.get("tags", {}).get("connection_test"):
            return None
        # Authentication errors are also expected user errors, and can be caused by various issues (expired token, misconfiguration, etc.)
        if _is_chained_exception(hint, AuthenticationError):
            return None
        # Raised to tell SDK users how to define a connection outside OpenHEXA.
        if _is_chained_exception(hint, SecretValueUnavailable):
            return None
        # The refusal is answered to the caller, and recorded in the workspace token audit.
        if _is_chained_exception(hint, WorkspaceTokenScopeError):
            return None
        # Webapp GraphQL errors are caused by external clients using outdated or incorrect API queries.
        # They are expected and do not warrant a Sentry report.
        if event.get("tags", {}).get("webapp_graphql"):
            return None
        return event

    # Exclude /ready from sentry
    def sentry_tracer_sampler(sampling_context):
        transaction_context = sampling_context.get("transaction_context")
        if transaction_context is None:
            return 0

        op = transaction_context.get("op")

        if op == "http.server":
            asgi_scope = sampling_context.get("asgi_scope", {})
            wsgi_environ = sampling_context.get("wsgi_environ", {})
            path = asgi_scope.get("path") or wsgi_environ.get("PATH_INFO")
            # Monitoring endpoints
            if path.startswith("/ready"):
                return 0

        # Default sample rate for everything else
        return traces_sample_rate

    # Inject sentry into logging config. set level to ERROR, we don't really want the rest?
    sentry_logging = LoggingIntegration(level=logging.ERROR, event_level=logging.ERROR)

    sentry_sdk.init(
        dsn=dsn,
        integrations=[DjangoIntegration(), sentry_logging],
        traces_sample_rate=traces_sample_rate,
        traces_sampler=sentry_tracer_sampler,
        before_send=before_send,
        send_default_pii=True,
        event_scrubber=EventScrubber(
            denylist=[*DEFAULT_DENYLIST, "x-hub-token"], send_default_pii=True
        ),
        environment=os.environ.get("SENTRY_ENVIRONMENT"),
    )
