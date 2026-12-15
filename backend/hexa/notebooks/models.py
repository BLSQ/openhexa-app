import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from hexa.core.models import Base
from hexa.core.models.base import BaseQuerySet


class NotebookSessionManager(models.Manager.from_queryset(BaseQuerySet)):
    def start(self, *, user, workspace) -> "NotebookSession":
        """Open the session of a starting server, which ends the previous one."""
        session, _ = self.update_or_create(
            user=user,
            workspace=workspace,
            defaults={"key": uuid.uuid4(), "started_at": timezone.now()},
        )
        return session


class NotebookSession(Base):
    """The last start of a user's notebook server in a workspace.

    `key` identifies that start: the server's token carries it, so tokens given to
    earlier starts stop working.
    """

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "workspace"],
                name="notebook_session_unique_user_workspace",
            )
        ]

    user = models.ForeignKey(
        "user_management.User", on_delete=models.CASCADE, related_name="+"
    )
    workspace = models.ForeignKey(
        "workspaces.Workspace", on_delete=models.CASCADE, related_name="+"
    )
    key = models.UUIDField(unique=True)
    started_at = models.DateTimeField()

    objects = NotebookSessionManager()

    @property
    def can_still_read_secrets(self) -> bool:
        age = timezone.now() - self.started_at
        return age.total_seconds() < settings.NOTEBOOK_SECRETS_EXPIRE_SECONDS

    def __str__(self):
        return f"{self.user_id} in {self.workspace_id}"
