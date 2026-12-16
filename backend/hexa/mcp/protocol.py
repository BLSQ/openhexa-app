import enum
import inspect
import json
import logging
import types
import typing
from dataclasses import dataclass

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured, PermissionDenied
from django.http import HttpRequest

from hexa.analytics.api import track
from hexa.mcp.models import MCPConnection, MCPResource, MCPUser, ToolCall
from hexa.workspaces.models import Workspace

logger = logging.getLogger(__name__)

MCP_SERVER_NAME = "OpenHEXA"
MCP_SERVER_VERSION = "1.0.0"
PROTOCOL_VERSION = "2025-03-26"

TYPE_MAP = {str: "string", int: "integer", float: "number", bool: "boolean"}

_TOOLS = {}


@dataclass(frozen=True)
class RegisteredTool:
    func: typing.Callable
    resource: str | None
    write: bool


def _group_of(func, ungated: bool) -> str | None:
    if ungated:
        return None
    module = func.__module__.rsplit(".", 1)[-1].upper()
    if module not in MCPResource.values:
        raise ImproperlyConfigured(
            f"{func.__name__} is defined in {func.__module__}, which matches no "
            f"MCPResource group. Add one, move the tool, or pass ungated=True."
        )
    return module


def tool(func=None, *, write: bool = False, ungated: bool = False):
    def register(func):
        _TOOLS[func.__name__] = RegisteredTool(
            func=func, resource=_group_of(func, ungated), write=write
        )
        return func

    return register(func) if func is not None else register


def _client_label(connection: MCPConnection | None) -> str:
    if connection is None:
        return "This OpenHEXA connection"
    return f"The OpenHEXA connection for {connection.application.name}"


def _permissions_page() -> str:
    return f"{settings.NEW_FRONTEND_DOMAIN}/user/account#mcp-connections"


def scope_refusal_message(connection: MCPConnection | None, action: str) -> str:
    """The message for anything the connection's grant keeps out, `action` saying what.

    Shared by a disabled tool, an ungranted workspace and a search that only
    ungranted workspaces match.
    """
    return (
        f"{_client_label(connection)} is not authorized to {action}. The person who "
        f"authorized it can grant tools and workspaces at {_permissions_page()} — the "
        f"change takes effect on the next call, with no need to authorize the client "
        f"again."
    )


def ai_disabled_message(workspace_slug: str) -> str:
    """The message for content of a workspace whose admins blocked AI."""
    return (
        f'The administrators of the workspace "{workspace_slug}" have disabled AI on '
        f"it, so its content cannot be accessed by an AI assistant."
    )


def _workspace_refusal_message(user: MCPUser, slug: str) -> str:
    # A workspace blocked by its admins cannot be fixed by granting it, so the
    # person is not sent to the permissions page for it.
    if (
        Workspace.objects.filter_for_user(user.real_user)
        .filter(slug=slug, ai_enabled=False)
        .exists()
    ):
        return ai_disabled_message(slug)
    return scope_refusal_message(
        user.connection, f'access workspace "{slug}" (or it does not exist)'
    )


def _workspace_slug(entry: RegisteredTool, arguments: dict) -> str | None:
    """The workspace a call targets: `slug` in workspace tools, else `workspace_slug`."""
    if entry.resource == MCPResource.WORKSPACES:
        return arguments.get("slug")
    return arguments.get("workspace_slug")


def _is_granted(
    name: str, entry: RegisteredTool, connection: MCPConnection | None
) -> bool:
    if entry.resource is None:
        return True
    if connection is None:
        return False
    return connection.allows_tool(name)


def _base_type(annotation):
    """Unwrap Optional/Union annotations (e.g. `int | None`) to the underlying type."""
    if typing.get_origin(annotation) not in (typing.Union, types.UnionType):
        return annotation
    args = [a for a in typing.get_args(annotation) if a is not type(None)]
    if len(args) == 1:
        return args[0]
    return annotation


def _choices_schema(values):
    value_type = type(values[0]) if values else str
    return {"type": TYPE_MAP.get(value_type, "string"), "enum": values}


def _property_schema(annotation):
    """Build the JSON Schema for a single tool argument from its annotation."""
    base = _base_type(annotation)
    if base is typing.Any:
        return {}
    if isinstance(base, type) and issubclass(base, enum.Enum):
        return _choices_schema([member.value for member in base])
    if typing.get_origin(base) is typing.Literal:
        return _choices_schema(list(typing.get_args(base)))
    if typing.is_typeddict(base):
        hints = typing.get_type_hints(base)
        return {
            "type": "object",
            "properties": {key: _property_schema(hint) for key, hint in hints.items()},
            "required": [key for key in hints if key in base.__required_keys__],
        }
    if base is dict or typing.get_origin(base) is dict:
        return {"type": "object"}
    if typing.get_origin(base) is list:
        (item,) = typing.get_args(base) or (str,)
        return {"type": "array", "items": _property_schema(item)}
    # Map scalar types directly; any unrecognized type defaults to string.
    return {"type": TYPE_MAP.get(base, "string")}


def _get_tool_schema(func):
    sig = inspect.signature(func)
    properties = {}
    required = []

    for name, param in sig.parameters.items():
        if name == "user":
            continue
        properties[name] = _property_schema(param.annotation)
        if param.default is inspect.Parameter.empty:
            required.append(name)

    return {"type": "object", "properties": properties, "required": required}


def get_tools_list(connection: MCPConnection | None = None):
    """The tools to advertise. Passing no connection returns the full catalogue,
    which is what the public tool list and the consent screen show.
    """
    return [
        {
            "name": name,
            "description": entry.func.__doc__ or "",
            "inputSchema": _get_tool_schema(entry.func),
        }
        for name, entry in _TOOLS.items()
        if connection is None or _is_granted(name, entry, connection)
    ]


def get_tools_catalogue():
    """Every tool with the grant it needs, for the permission editor."""
    return [
        {
            "name": name,
            "description": entry.func.__doc__ or "",
            "resource": entry.resource,
            "write": entry.write,
        }
        for name, entry in _TOOLS.items()
    ]


def _track_tool_call(
    request: HttpRequest | None,
    user,
    connection: MCPConnection | None,
    *,
    tool_name: str,
    entry: RegisteredTool,
    slug: str | None,
    status: typing.Literal["success", "refused", "error"],
) -> None:
    properties = {
        "tool_name": tool_name,
        "resource": entry.resource,
        "write": entry.write,
        "status": status,
    }
    if slug is not None:
        properties["workspace"] = slug
    if connection is not None:
        properties["client"] = connection.application.name
    tracked_user = getattr(user, "real_user", None) or user
    track(request, "mcp.tool_called", properties, user=tracked_user)


def _refuse(
    user,
    name: str,
    arguments: dict,
    message: str,
    *,
    request: HttpRequest | None,
    connection: MCPConnection | None,
    entry: RegisteredTool,
    slug: str | None,
) -> typing.NoReturn:
    ToolCall.objects.create(
        user=user, tool_name=name, arguments=arguments, success=False, error=message
    )
    _track_tool_call(
        request,
        user,
        connection,
        tool_name=name,
        entry=entry,
        slug=slug,
        status="refused",
    )
    raise PermissionDenied(message)


class UnknownTool(ValueError):
    """A call names a tool the server does not have, e.g. one removed since the client listed them."""


def call_tool(
    name,
    arguments,
    user,
    connection: MCPConnection | None,
    request: HttpRequest | None = None,
):
    entry = _TOOLS.get(name)
    if not entry:
        raise UnknownTool(
            f"Unknown tool: {name}. It may have been removed: list the available "
            "tools again."
        )
    slug = _workspace_slug(entry, arguments)
    if not _is_granted(name, entry, connection):
        _refuse(
            user,
            name,
            arguments,
            scope_refusal_message(connection, f"call {name}"),
            request=request,
            connection=connection,
            entry=entry,
            slug=slug,
        )
    if slug and isinstance(user, MCPUser) and slug not in user.granted_workspaces:
        _refuse(
            user,
            name,
            arguments,
            _workspace_refusal_message(user, slug),
            request=request,
            connection=connection,
            entry=entry,
            slug=slug,
        )
    try:
        result = entry.func(user=user, **arguments)
    except Exception as e:
        ToolCall.objects.create(
            user=user, tool_name=name, arguments=arguments, success=False, error=str(e)
        )
        _track_tool_call(
            request,
            user,
            connection,
            tool_name=name,
            entry=entry,
            slug=slug,
            status="error",
        )
        raise
    ToolCall.objects.create(
        user=user, tool_name=name, arguments=arguments, success=True
    )
    _track_tool_call(
        request,
        user,
        connection,
        tool_name=name,
        entry=entry,
        slug=slug,
        status="success",
    )
    return result


def handle_jsonrpc(
    body: bytes, user, request: HttpRequest | None = None
) -> dict | None:
    connection = getattr(user, "connection", None)
    try:
        payload = json.loads(body)
    except (json.JSONDecodeError, ValueError):
        return {
            "jsonrpc": "2.0",
            "error": {"code": -32700, "message": "Parse error"},
            "id": None,
        }

    method = payload.get("method")
    req_id = payload.get("id")
    params = payload.get("params", {})

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": MCP_SERVER_NAME, "version": MCP_SERVER_VERSION},
            },
        }

    if method == "notifications/initialized":
        return None

    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"tools": get_tools_list(connection)},
        }

    if method == "tools/call":
        tool_name = params.get("name")
        tool_args = params.get("arguments", {})
        try:
            result = call_tool(tool_name, tool_args, user, connection, request=request)
            content = (
                json.dumps(result, default=str)
                if not isinstance(result, str)
                else result
            )
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": content}],
                },
            }
        except (PermissionDenied, UnknownTool) as e:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": str(e)}],
                    "isError": True,
                },
            }
        except Exception:
            logger.exception("Tool call failed: %s", tool_name)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": "An internal error occurred while running the tool.",
                        }
                    ],
                    "isError": True,
                },
            }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }
