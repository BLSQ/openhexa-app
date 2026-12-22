import abc
import binascii
import hashlib
import time
from logging import getLogger

from django.conf import settings
from django.core.signing import BadSignature, Signer
from django.http import HttpRequest
from django.utils import timezone

from hexa.notebooks.models import NotebookSession
from hexa.user_management.models import User
from hexa.workspaces.models import Workspace, WorkspaceMembership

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

    It acts as the user like the other tokens do.
    """

    TYPE = "notebook"
    # A copied token could otherwise be exchanged for one that outlives the server.
    CAN_GENERATE_TOKENS = False

    def __init__(self, session: NotebookSession, key: str):
        self.session = session
        self.key = key
        super().__init__(session.user, session.workspace)

    def payload(self) -> dict:
        return {"type": self.TYPE, "key": self.key}

    @staticmethod
    def key_of(raw_token: str) -> str | None:
        """The session key in a signed notebook token, even if its session has ended."""
        try:
            payload = Signer().unsign_object(raw_token)
        except (UnicodeDecodeError, binascii.Error, BadSignature):
            return None
        if not isinstance(payload, dict) or payload.get("type") != NotebookToken.TYPE:
            return None
        key = payload.get("key")
        return key if isinstance(key, str) else None

    @classmethod
    def from_payload(cls, payload: dict) -> "NotebookToken | None":
        key = payload.get("key")
        session = (
            NotebookSession.objects.get_by_key(key) if isinstance(key, str) else None
        )
        if session is None or cls._has_expired(session):
            return None
        has_access = (
            Workspace.objects.filter_for_user(session.user)
            .filter(id=session.workspace_id)
            .exists()
        )
        return cls(session, key) if has_access else None

    @staticmethod
    def _has_expired(session: NotebookSession) -> bool:
        """Whether the server started too long ago, in case JupyterHub never reported its stop."""
        age = timezone.now() - session.started_at
        return age.total_seconds() >= settings.NOTEBOOK_TOKEN_EXPIRE_SECONDS


def can_generate_tokens(request: HttpRequest) -> bool:
    """Whether the workspace token the request was authenticated with, if any, may mint
    other tokens or credentials.
    """
    current_token = getattr(request, "workspace_token", None)
    return current_token is None or current_token.CAN_GENERATE_TOKENS
