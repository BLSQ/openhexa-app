from django.core.serializers.json import DjangoJSONEncoder
from django.db import models

from hexa.core.models import Base


class SecurityEventType(models.TextChoices):
    LOGIN_LINK_USED = "LOGIN_LINK_USED"
    LOGIN_LINK_REFUSED = "LOGIN_LINK_REFUSED"
    WORKSPACE_TOKEN_ISSUED = "WORKSPACE_TOKEN_ISSUED"
    TOKEN_OUT_OF_SCOPE = "TOKEN_OUT_OF_SCOPE"
    CREDENTIALS_FETCHED = "CREDENTIALS_FETCHED"
    CREDENTIALS_REFUSED = "CREDENTIALS_REFUSED"
    MEMBERSHIP_CHANGED = "MEMBERSHIP_CHANGED"
    DATABASE_PASSWORD_ROTATED = "DATABASE_PASSWORD_ROTATED"
    PASSWORD_RESET = "PASSWORD_RESET"
    TWO_FACTOR_ENABLED = "TWO_FACTOR_ENABLED"
    TWO_FACTOR_DISABLED = "TWO_FACTOR_DISABLED"
    PRIVILEGES_CHANGED = "PRIVILEGES_CHANGED"
    MCP_CONNECTION_CHANGED = "MCP_CONNECTION_CHANGED"
    CONNECTION_CHANGED = "CONNECTION_CHANGED"
    CONNECTION_SECRET_READ = "CONNECTION_SECRET_READ"
    CONNECTION_SECRET_REFUSED = "CONNECTION_SECRET_REFUSED"


class SecurityEvent(Base):
    """A security-relevant action, kept for investigations.

    Users, workspaces and targets are stored as plain ids and labels rather than foreign
    keys: an event must outlive what it is about, and membership deletions cascading from
    a workspace deletion are recorded after the workspace row is already gone.
    """

    class Meta:
        indexes = [
            models.Index(fields=["created_at"]),
            models.Index(fields=["type", "created_at"]),
            models.Index(fields=["actor_id", "created_at"]),
            models.Index(fields=["workspace_id", "created_at"]),
        ]

    type = models.CharField(max_length=50, choices=SecurityEventType.choices)
    actor_id = models.UUIDField(null=True, blank=True)
    actor = models.CharField(max_length=255, blank=True)
    workspace_id = models.UUIDField(null=True, blank=True)
    workspace_slug = models.CharField(max_length=255, blank=True)
    target_type = models.CharField(max_length=100, blank=True)
    target_id = models.CharField(max_length=100, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    details = models.JSONField(default=dict, encoder=DjangoJSONEncoder)

    def __str__(self):
        return f"{self.type} by {self.actor or '?'}"
