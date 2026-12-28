"""The Ariadne extension that watches a token-authenticated request go by."""

from logging import getLogger

from ariadne.types import Extension, Resolver
from graphql import GraphQLResolveInfo

from hexa.security_events.api import record
from hexa.security_events.models import SecurityEventType
from hexa.user_management.errors import WorkspaceTokenScopeError
from hexa.workspaces.models import TokenScopeVerdict, Workspace, WorkspaceTokenUsage
from hexa.workspaces.ownership import (
    INDIRECT_OWNERS,
    resolve_indirect_owners,
    tracking_plan,
    workspace_id_of,
)

from .blocked import came_back_empty, foreign_workspaces_of, references
from .classification import classify

logger = getLogger(__name__)

_NOTHING = object()


def audit_extensions(request, context) -> list:
    """Install the audit only on requests that carry a workspace token.

    Ariadne turns an extension into GraphQL middleware for the whole request,
    so we avoid adding it to every request that doesn't need it.
    """
    if getattr(request, "workspace_token", None) is None:
        return []
    return [WorkspaceScopeAudit]


class WorkspaceScopeAudit(Extension):
    """Records how far each workspace-token-authenticated request reached."""

    def __init__(self):
        self.token = None
        # A dict, not a set, to keep the fields in the order the query asked for them.
        self.root_fields: dict[str, None] = {}
        self.models_by_workspace = {}
        self.dataset_ids = set()
        self.pending = {model: set() for model in INDIRECT_OWNERS}
        # GraphQL resolves all the selected fields of one object back to back, so the
        # object of the previous call is nearly always the object of this one.
        self.last_obj = _NOTHING
        # Whether something was refused because of the token's scope, the workspaces it
        # belongs to, and what was named by the root fields that came back empty.
        self.refused = False
        self.refused_workspaces = set()
        self.named = set()

    def request_started(self, context) -> None:
        self.token = context["request"].workspace_token

    def resolve(self, next_: Resolver, obj, info: GraphQLResolveInfo, **kwargs):
        if info.path.prev is None:
            self.root_fields.setdefault(info.field_name, None)
        if obj is not self.last_obj:
            self.last_obj = obj
            self._observe(obj)
        if info.path.prev is not None:
            return next_(obj, info, **kwargs)
        return self._resolve_root_field(next_, obj, info, **kwargs)

    def _resolve_root_field(self, next_: Resolver, obj, info, **kwargs):
        # Read first: some resolvers pop what they use from their input.
        named = set(references(info.field_name, kwargs))
        try:
            result = next_(obj, info, **kwargs)
        except Exception as error:
            if isinstance(error, WorkspaceTokenScopeError):
                self.refused = True
                self.refused_workspaces.update(
                    workspace_id_of(refused) for refused in error.refused_objects
                )
            self.named |= named
            raise
        if came_back_empty(result):
            self.named |= named
        return result

    def request_finished(self, context) -> None:
        try:
            self._record(context["request"])
        except Exception:  # never let instrumentation break a request
            logger.exception("workspace token audit failed")

    def _observe(self, obj) -> None:
        """Called once per object rather than once per field, and kept allocation-free.

        Every accumulator is a set, so re-observing an object is harmless; nothing here
        needs to remember which objects it has already seen.
        """
        plan = tracking_plan(type(obj))
        if plan is None:
            return

        if plan.owner is not None:
            parent_id = getattr(obj, plan.owner.fk, None)
            if parent_id is not None:
                self.pending[plan.tracked_as].add(parent_id)
            return

        workspace_id = getattr(obj, plan.workspace_attr, None)
        if workspace_id is None:
            return
        self._attribute(workspace_id, plan.name)
        if plan.dataset_attr is not None:
            dataset_id = getattr(obj, plan.dataset_attr, None)
            if dataset_id is not None:
                self.dataset_ids.add(dataset_id)

    def _attribute(self, workspace_id, model_name: str) -> None:
        self.models_by_workspace.setdefault(workspace_id, set()).add(model_name)

    def _record(self, request) -> None:
        for workspace_id, model_name, dataset_id in resolve_indirect_owners(
            self.pending
        ):
            self._attribute(workspace_id, model_name)
            if dataset_id is not None:
                self.dataset_ids.add(dataset_id)

        verdict, foreign_workspaces = classify(
            self.token.workspace, self.models_by_workspace, self.dataset_ids
        )
        blocked = foreign_workspaces_of(self.token.workspace, self.named) | (
            self.refused_workspaces - {self.token.workspace.id, None}
        )
        if verdict != TokenScopeVerdict.OUT_OF_SCOPE and (self.refused or blocked):
            verdict = TokenScopeVerdict.BLOCKED
        foreign_workspaces |= {
            str(workspace_id): "blocked"
            for workspace_id in blocked
            if str(workspace_id) not in foreign_workspaces
        }

        usage = WorkspaceTokenUsage.objects.create(
            token_fingerprint=self.token.fingerprint,
            token_type=self.token.TYPE,
            user=self.token.user,
            workspace=self.token.workspace,
            verdict=verdict,
            root_fields=list(self.root_fields),
            foreign_workspaces=foreign_workspaces,
            owner_has_access=(
                Workspace.objects.filter_for_user(self.token.user)
                .filter(pk__in=blocked)
                .exists()
                if blocked
                else None
            ),
            client=request.headers.get("User-Agent", ""),
            ip=request.META.get("REMOTE_ADDR"),
        )

        if verdict in (TokenScopeVerdict.OUT_OF_SCOPE, TokenScopeVerdict.BLOCKED):
            record(
                SecurityEventType.TOKEN_OUT_OF_SCOPE,
                workspace=self.token.workspace,
                target=usage,
                verdict=verdict,
                token_fingerprint=self.token.fingerprint,
                root_fields=list(self.root_fields),
                foreign_workspaces=foreign_workspaces,
            )
