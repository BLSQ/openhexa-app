from typing import Any

from ariadne import MutationType
from django.db import transaction
from django.http import HttpRequest
from oauth2_provider.models import AccessToken, Application, Grant, RefreshToken

from hexa.mcp.models import MCPConnection
from hexa.mcp.protocol import get_tools_catalogue
from hexa.security_events.api import record
from hexa.security_events.models import SecurityEventType
from hexa.user_management.models import Organization, User
from hexa.workspaces.models import Workspace

mcp_mutations = MutationType()

GrantScope = tuple[list[Workspace] | None, list[Organization] | None]


def unknown_tool_names(input: dict[str, Any]) -> bool:
    names = input.get("tools")
    if names is None:
        return False
    return bool(set(names) - {tool["name"] for tool in get_tools_catalogue()})


def resolve_workspaces(user: User, input: dict[str, Any]) -> list[Workspace] | None:
    """The workspaces named by the input, or None when it names none.

    Filtered for the user, so a grant can never name a workspace they have no
    access to themselves. Raises LookupError when a slug does not resolve.
    """
    slugs = input.get("workspace_slugs")
    if slugs is None:
        return None
    workspaces = list(Workspace.objects.filter_for_user(user).filter(slug__in=slugs))
    if len(workspaces) != len(set(slugs)):
        raise LookupError
    return workspaces


def resolve_organizations(
    user: User, input: dict[str, Any]
) -> list[Organization] | None:
    ids = input.get("organization_ids")
    if ids is None:
        return None
    organizations = list(Organization.objects.filter_for_user(user).filter(id__in=ids))
    if len(organizations) != len(set(ids)):
        raise LookupError
    return organizations


def validate_grant(
    user: User, grant_input: dict[str, Any]
) -> tuple[GrantScope, None] | tuple[None, str]:
    if unknown_tool_names(grant_input):
        return None, "TOOL_NOT_FOUND"
    try:
        workspaces = resolve_workspaces(user, grant_input)
    except LookupError:
        return None, "WORKSPACE_NOT_FOUND"
    if workspaces and any(not workspace.ai_enabled for workspace in workspaces):
        return None, "WORKSPACE_AI_DISABLED"
    try:
        organizations = resolve_organizations(user, grant_input)
    except LookupError:
        return None, "ORGANIZATION_NOT_FOUND"
    return (workspaces, organizations), None


def apply_grant(
    connection: MCPConnection, input: dict[str, Any], scope: GrantScope
) -> MCPConnection:
    workspaces, organizations = scope
    with transaction.atomic():
        if "tools" in input:
            connection.tools = sorted(set(input["tools"]))
        connection.save()
        if organizations is not None:
            connection.organizations.set(organizations)
        if workspaces is not None or organizations is not None:
            if workspaces is None:
                workspaces = list(connection.workspaces.all())
            else:
                # The permission page cannot show these, so its grant leaves them
                # out; keeping them lets access come back once AI is allowed again.
                workspaces = [
                    *workspaces,
                    *connection.workspaces.filter(ai_enabled=False),
                ]
            connection.workspaces.set(uncovered_workspaces(connection, workspaces))
    return connection


def uncovered_workspaces(
    connection: MCPConnection, workspaces: list[Workspace]
) -> list[Workspace]:
    """The workspaces not already granted through the connection's organizations.

    Mirrors the permission page, which drops a workspace once its whole organization
    is granted, so a grant is stored the same way whichever client wrote it.
    """
    organization_ids = set(connection.organizations.values_list("id", flat=True))
    return [
        workspace
        for workspace in workspaces
        if workspace.organization_id not in organization_ids
    ]


def record_grant(connection: MCPConnection, action: str) -> None:
    record(
        SecurityEventType.MCP_CONNECTION_CHANGED,
        target=connection,
        action=action,
        application=connection.application.name,
        workspaces=sorted(connection.workspaces.values_list("slug", flat=True)),
        organizations=sorted(
            str(pk) for pk in connection.organizations.values_list("id", flat=True)
        ),
        tools=connection.tools,
    )


@mcp_mutations.field("authorizeMCPConnection")
def resolve_authorize_mcp_connection(_, info, **kwargs):
    request: HttpRequest = info.context["request"]
    input = kwargs["input"]

    application = Application.objects.filter(client_id=input["client_id"]).first()
    if application is None:
        return {
            "success": False,
            "errors": ["CLIENT_NOT_FOUND"],
            "mcp_connection": None,
        }
    scope, error = validate_grant(request.user, input)
    if error:
        return {"success": False, "errors": [error], "mcp_connection": None}

    connection, created = MCPConnection.objects.get_or_create(
        user=request.user, application=application
    )
    if created:
        connection.supersede_earlier_registrations()
    connection = apply_grant(connection, input, scope)
    record_grant(connection, "authorized")
    return {"success": True, "errors": [], "mcp_connection": connection}


@mcp_mutations.field("updateMCPConnection")
def resolve_update_mcp_connection(_, info, **kwargs):
    request: HttpRequest = info.context["request"]
    input = kwargs["input"]

    connection = MCPConnection.objects.filter(user=request.user, id=input["id"]).first()
    if connection is None:
        return {"success": False, "errors": ["NOT_FOUND"], "mcp_connection": None}

    scope, error = validate_grant(request.user, input)
    if error:
        return {"success": False, "errors": [error], "mcp_connection": None}

    connection = apply_grant(connection, input, scope)
    record_grant(connection, "updated")
    return {"success": True, "errors": [], "mcp_connection": connection}


@mcp_mutations.field("revokeMCPConnection")
def resolve_revoke_mcp_connection(_, info, **kwargs):
    request: HttpRequest = info.context["request"]

    connection = MCPConnection.objects.filter(
        user=request.user, id=kwargs["input"]["id"]
    ).first()
    if connection is None:
        return {"success": False, "errors": ["NOT_FOUND"]}

    with transaction.atomic():
        token_filter = {"user": connection.user, "application": connection.application}
        RefreshToken.objects.filter(**token_filter).delete()
        AccessToken.objects.filter(**token_filter).delete()
        Grant.objects.filter(**token_filter).delete()
        record_grant(connection, "revoked")
        connection.delete()

    return {"success": True, "errors": []}


bindables = [mcp_mutations]
