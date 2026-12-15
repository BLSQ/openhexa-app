import abc
import binascii
import hashlib
import time
from logging import getLogger

import requests
from django.conf import settings
from django.core.signing import BadSignature, Signer
from django.utils.functional import cached_property

from hexa.notebooks.api import server_ready
from hexa.notebooks.models import NotebookSession
from hexa.security_events.api import record
from hexa.security_events.models import SecurityEventType
from hexa.user_management.models import User
from hexa.workspaces.errors import SecretValueUnavailable
from hexa.workspaces.models import Connection, Workspace, WorkspaceMembership

logger = getLogger(__name__)


class WorkspaceToken(abc.ABC):
    """A signed bearer token granting a user access to a single workspace."""

    TYPE: str
    # Whether its holder can generate another workspace token with it
    CAN_GENERATE_TOKENS = True

    def __init__(self, user: User, workspace: Workspace):
        self.user = user
        self.workspace = workspace
        # The signed string this instance stands for
        self.raw: str | None = None

    @abc.abstractmethod
    def payload(self) -> str | dict:
        """The object to sign for this token."""

    @classmethod
    @abc.abstractmethod
    def from_payload(cls, payload) -> "WorkspaceToken | None":
        """Rebuild a token from its payload, or ``None`` if it no longer grants access."""

    def authorize_secret_read(self, connection: Connection) -> None:
        """Raise `SecretValueUnavailable` unless the token can read the secrets of `connection`."""
        raise SecretValueUnavailable(connection.slug)

    def sign(self) -> str:
        if self.raw is None:
            self.raw = Signer().sign_object(self.payload())
        return self.raw

    @property
    def fingerprint(self) -> str:
        """Hash of the signed token, to count and group tokens without storing secrets."""
        return hashlib.sha256(self.sign().encode()).hexdigest()[:32]

    @classmethod
    def issue(
        cls,
        *,
        user: User,
        workspace: Workspace,
        membership: WorkspaceMembership | None,
    ) -> "WorkspaceToken":
        """Mint the right token for ``user`` in ``workspace``.

        Members reuse their revocable membership token; users with implicit
        access get an identity token.
        """
        if membership is not None:
            return MembershipToken(membership)
        return IdentityToken(user, workspace)

    @classmethod
    def authenticate(cls, raw_token: str) -> "WorkspaceToken | None":
        """Resolve a signed token string, or ``None`` if it is invalid or revoked."""
        try:
            payload = Signer().unsign_object(raw_token)
        except (UnicodeDecodeError, binascii.Error, BadSignature):
            return None

        if isinstance(payload, str):
            token = MembershipToken.from_payload(payload)
        elif isinstance(payload, dict) and payload.get("type") == IdentityToken.TYPE:
            token = IdentityToken.from_payload(payload)
        elif isinstance(payload, dict) and payload.get("type") == NotebookToken.TYPE:
            token = NotebookToken.from_payload(payload)
        else:
            return None

        if token is None or not token.user.is_active:
            return None
        token.raw = raw_token
        return token


class MembershipToken(WorkspaceToken):
    TYPE = "membership"

    def __init__(self, membership: WorkspaceMembership):
        self.membership = membership
        super().__init__(membership.user, membership.workspace)

    def payload(self) -> str:
        return str(self.membership.access_token)

    @classmethod
    def from_payload(cls, payload: str) -> "MembershipToken | None":
        try:
            membership = WorkspaceMembership.objects.get(access_token=payload)
        except WorkspaceMembership.DoesNotExist:
            return None
        return cls(membership)


class IdentityToken(WorkspaceToken):
    TYPE = "identity"

    def payload(self) -> dict:
        return {
            "type": self.TYPE,
            "workspace_id": str(self.workspace.id),
            "user_id": str(self.user.id),
            "issued_at": int(time.time()),
        }

    @staticmethod
    def is_expired(issued_at) -> bool:
        if not isinstance(issued_at, int):
            return True
        age = time.time() - issued_at
        return age > settings.WORKSPACE_IDENTITY_TOKEN_EXPIRE_SECONDS

    @classmethod
    def from_payload(cls, payload: dict) -> "IdentityToken | None":
        if cls.is_expired(payload.get("issued_at")):
            return None
        try:
            user = User.objects.get(id=payload["user_id"])
        except (KeyError, User.DoesNotExist):
            return None
        workspace = (
            Workspace.objects.filter_for_user(user)
            .filter(id=payload.get("workspace_id"))
            .first()
        )
        return cls(user, workspace) if workspace else None


class NotebookToken(WorkspaceToken):
    """The token of a notebook server, replaced each time the server starts.

    It acts as the user like the other tokens do, and can also read connection secrets.
    """

    TYPE = "notebook"
    # A copied token could otherwise be exchanged for one that outlives the server.
    CAN_GENERATE_TOKENS = False
    HUB_TIMEOUT = 5

    def __init__(self, session: NotebookSession):
        self.session = session
        self._readable_connections = set()
        super().__init__(session.user, session.workspace)

    def payload(self) -> dict:
        return {"type": self.TYPE, "key": str(self.session.key)}

    @classmethod
    def from_payload(cls, payload: dict) -> "NotebookToken | None":
        session = (
            NotebookSession.objects.select_related("user", "workspace")
            .filter(key=payload.get("key"))
            .first()
        )
        if session is None:
            return None
        has_access = (
            Workspace.objects.filter_for_user(session.user)
            .filter(id=session.workspace_id)
            .exists()
        )
        return cls(session) if has_access else None

    def authorize_secret_read(self, connection: Connection) -> None:
        # Called for each secret field, but checked and recorded once per connection.
        if connection.id in self._readable_connections:
            return
        if connection.workspace_id != self.workspace.id:
            raise SecretValueUnavailable(
                connection.slug, "It belongs to another workspace than this notebook."
            )
        if not self.user.has_perm("workspaces.launch_notebooks", self.workspace):
            raise SecretValueUnavailable(
                connection.slug, "You can no longer use notebooks in this workspace."
            )
        if not self.session.can_still_read_secrets:
            raise SecretValueUnavailable(
                connection.slug,
                "Your notebook server started too long ago: restart it.",
            )
        if not self._server_is_running:
            raise SecretValueUnavailable(
                connection.slug,
                "OpenHEXA could not confirm that your notebook server is running: try "
                "again in a few minutes, then restart it.",
            )
        record(
            SecurityEventType.CONNECTION_SECRET_READ,
            workspace=self.workspace,
            target=connection,
            slug=connection.slug,
            token_fingerprint=self.fingerprint,
        )
        self._readable_connections.add(connection.id)

    @cached_property
    def _server_is_running(self) -> bool:
        """Asked to JupyterHub, so that a copied token is useless once the server stops."""
        try:
            return server_ready(
                self.user.email, self.workspace.slug, timeout=self.HUB_TIMEOUT
            )
        except requests.RequestException:
            logger.exception("could not check a notebook server with JupyterHub")
            return False
