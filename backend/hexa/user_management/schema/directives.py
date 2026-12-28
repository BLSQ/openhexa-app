"""Who may call the fields of Query and Mutation.

Every root field requires a logged-in user. A user who has set up two-factor
authentication, or must (like superusers), must also have entered their code in this
session.
A workspace token acts for a user inside one workspace: fields that act on the user's
account, or on anything else no workspace owns, refuse it with
`@loginRequired(refuseWorkspaceToken: true)`.
A field opens up in its schema definition, with `@public` or with an argument of
`@loginRequired`. `guard_root_fields` enforces this once the schema is built, so a field
added without a directive is closed rather than open.
"""

from dataclasses import dataclass

from ariadne import SchemaDirectiveVisitor
from django.core.exceptions import PermissionDenied
from graphql import GraphQLSchema, OperationType, default_field_resolver

from hexa.webapps.models import PublicWebappUser

from ..errors import AuthenticationError, WorkspaceTokenScopeError
from ..models import WorkspaceTokenPrincipal
from ..utils import (
    is_two_factor_pending,
    restore_two_factor_pending_user,
    set_aside_two_factor_pending_user,
)

ACCESS_EXTENSION = "root_field_access"


@dataclass(frozen=True)
class RootFieldAccess:
    public: bool = False
    without_two_factor: bool = False
    allow_public_webapp: bool = False
    refuse_workspace_token: bool = False


class RootFieldAccessDirective(SchemaDirectiveVisitor):
    def get_access(self) -> RootFieldAccess:
        raise NotImplementedError

    def visit_field_definition(self, field, object_type):
        if ACCESS_EXTENSION in field.extensions:
            raise ValueError("@public and @loginRequired cannot be combined")
        field.extensions[ACCESS_EXTENSION] = self.get_access()
        return field


class LoginRequiredDirective(RootFieldAccessDirective):
    """Without arguments it states the default, and can be left out."""

    def get_access(self):
        return RootFieldAccess(
            without_two_factor=bool(self.args.get("withoutTwoFactor")),
            allow_public_webapp=bool(self.args.get("allowPublicWebapp")),
            refuse_workspace_token=bool(self.args.get("refuseWorkspaceToken")),
        )


class PublicDirective(RootFieldAccessDirective):
    """Opens a field to anonymous callers.

    A session still waiting for its second factor is anonymous to the field and to
    everything resolved after it, so that the resolvers below only have two cases to
    handle: a verified user, or no user at all.
    """

    def get_access(self):
        return RootFieldAccess(public=True)


def get_root_field_access(field) -> RootFieldAccess:
    return field.extensions.get(ACCESS_EXTENSION, RootFieldAccess())


def guard_root_fields(schema: GraphQLSchema):
    """Make every field of Query and Mutation check its caller.

    The directives only record what a field allows. They are rejected on other types,
    where nothing would enforce them.
    """
    root_types = [t for t in (schema.query_type, schema.mutation_type) if t]
    for graphql_type in schema.type_map.values():
        if graphql_type in root_types:
            continue
        for name, field in getattr(graphql_type, "fields", {}).items():
            if ACCESS_EXTENSION in (getattr(field, "extensions", None) or {}):
                raise ValueError(
                    f"{graphql_type.name}.{name}: @public and @loginRequired only "
                    "apply to the fields of Query and Mutation"
                )
    for root_type in root_types:
        for field in root_type.fields.values():
            field.resolve = _guarded_resolver(field, get_root_field_access(field))


def _guarded_resolver(field, access: RootFieldAccess):
    resolver = field.resolve or default_field_resolver

    def resolve(obj, info, **kwargs):
        request = info.context["request"]
        if access.without_two_factor:
            restore_two_factor_pending_user(request)
        elif is_two_factor_pending(request):
            if not access.public:
                raise AuthenticationError
            set_aside_two_factor_pending_user(request)

        principal = request.user
        if not (
            access.public
            or principal.is_authenticated
            or (access.allow_public_webapp and isinstance(principal, PublicWebappUser))
        ):
            # Set by the middleware that recognized the caller's token but refused it
            raise AuthenticationError(getattr(request, "authentication_error", None))

        if isinstance(principal, WorkspaceTokenPrincipal):
            if access.refuse_workspace_token:
                raise WorkspaceTokenScopeError(principal.workspace.slug)
            if info.operation.operation == OperationType.MUTATION:
                return _mutate_with_workspace_token(
                    resolver, principal, obj, info, **kwargs
                )

        return resolver(obj, info, **kwargs)

    return resolve


def _mutate_with_workspace_token(resolver, principal, obj, info, **kwargs):
    """Tell the caller when a mutation failed because of the token's scope.

    Mutations answer PERMISSION_DENIED, which reads as a missing role. Successful ones
    are left alone: they may have checked a permission only to report it.
    """
    principal.refused_objects.clear()
    try:
        result = resolver(obj, info, **kwargs)
    except PermissionDenied as error:
        if principal.refused_objects:
            raise WorkspaceTokenScopeError(
                principal.workspace.slug, principal.refused_objects
            ) from error
        raise
    if (
        principal.refused_objects
        and isinstance(result, dict)
        and not result.get("success", True)
    ):
        raise WorkspaceTokenScopeError(
            principal.workspace.slug, principal.refused_objects
        )
    return result
