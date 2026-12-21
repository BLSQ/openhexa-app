import hashlib
import secrets

from django.conf import settings
from django.db import models
from django.utils import timezone

from hexa.core.models import Base
from hexa.core.models.base import BaseQuerySet


class NotebookSessionManager(models.Manager.from_queryset(BaseQuerySet)):
    def start(self, *, user, workspace) -> tuple["NotebookSession", str]:
        """Open the session of a starting server, which ends the previous one.

        Return the session and its key, which is only stored hashed: this is the only
        time it can be read.
        """
        key = secrets.token_urlsafe(32)
        session, _ = self.update_or_create(
            user=user,
            workspace=workspace,
            defaults={
                "key_hash": NotebookSession.hash_key(key),
                "started_at": timezone.now(),
            },
        )
        return session, key

    def get_by_key(self, key: str) -> "NotebookSession | None":
        return (
            self.select_related("user", "workspace")
            .filter(key_hash=NotebookSession.hash_key(key))
            .first()
        )

    def end(self, *, username: str, workspace_slug: str, key: str | None) -> None:
        """End the session of a stopped server.

        With `key`, only the session it belongs to ends: a stop reported late must not
        end the session of the server that started after it.
        """
        sessions = self.filter(user__email=username, workspace__slug=workspace_slug)
        if key is not None:
            sessions = sessions.filter(key_hash=NotebookSession.hash_key(key))
        sessions.delete()


class NotebookSession(Base):
    """The last start of a user's notebook server in a workspace.

    Its key identifies that start: the server's token carries it, so tokens given to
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
    key_hash = models.CharField(max_length=64, unique=True)
    started_at = models.DateTimeField()

    objects = NotebookSessionManager()

    @property
    def can_still_read_secrets(self) -> bool:
        age = timezone.now() - self.started_at
        return age.total_seconds() < settings.NOTEBOOK_SECRETS_EXPIRE_SECONDS

    @staticmethod
    def hash_key(key: str) -> str:
        # The key is random and long, so a fast unsalted hash cannot be brute-forced.
        return hashlib.sha256(key.encode()).hexdigest()

    def __str__(self):
        return f"{self.user_id} in {self.workspace_id}"
