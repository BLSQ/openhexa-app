"""Record security events.

`record` is the single entry point. It reads the actor, IP and user agent from the
request being served (set by `middlewares.request_context_middleware`), so it can be
called from views, resolvers, model methods and signal receivers alike. Each event is
stored in the database, for investigations, and written to the logs.
"""

from contextvars import ContextVar
from ipaddress import ip_address
from logging import getLogger

from django.db import models, transaction
from django.http import HttpRequest

from hexa.user_management.models import ServicePrincipal, User

from .models import SecurityEvent, SecurityEventType

logger = getLogger(__name__)

current_request: ContextVar[HttpRequest | None] = ContextVar(
    "security_events_current_request", default=None
)


def record(
    event_type: SecurityEventType,
    *,
    workspace=None,
    target: models.Model | None = None,
    **details,
) -> None:
    """Record a security event; `details` must be JSON-serializable.

    Never raises: a failure to record must not break the action being recorded.
    """
    try:
        request = current_request.get()
        actor_id, actor = _actor(getattr(request, "user", None))
        # A savepoint, so a failed insert does not abort the caller's transaction.
        with transaction.atomic():
            event = SecurityEvent.objects.create(
                type=event_type,
                actor_id=actor_id,
                actor=actor,
                workspace_id=workspace.id if workspace else None,
                workspace_slug=workspace.slug if workspace else "",
                target_type=target._meta.label if target else "",
                target_id=str(target.pk) if target else "",
                ip=_ip(request),
                user_agent=request.headers.get("User-Agent", "") if request else "",
                details=details,
            )
        logger.info(
            "security event %s",
            event_type,
            extra={
                "security_event": {
                    "id": event.id,
                    "type": event.type,
                    "actor": event.actor,
                    "workspace": event.workspace_slug,
                    "target": f"{event.target_type}:{event.target_id}",
                    "ip": event.ip,
                    "details": details,
                }
            },
        )
    except Exception:
        logger.exception("could not record security event %s", event_type)


def _actor(user) -> tuple:
    """The id of the person behind `user` and a label for `user` itself.

    A pipeline run is labelled as such but attributed to the person who triggered it.
    """
    if user is None or not user.is_authenticated:
        return None, ""
    person = user.real_user if isinstance(user, ServicePrincipal) else user
    return (person.pk if isinstance(person, User) else None), user.get_username()


def _ip(request: HttpRequest | None) -> str | None:
    """The client IP, or None when it is not a valid address.

    REMOTE_ADDR comes from the client-controlled X-Forwarded-For header: anything the
    `inet` column rejects would make the insert fail and the event be lost.
    """
    if request is None:
        return None
    try:
        return str(ip_address(request.META.get("REMOTE_ADDR", "").strip()))
    except ValueError:
        return None
