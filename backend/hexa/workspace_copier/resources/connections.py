"""Connection copier: copy every workspace connection to the target.

Ported from ``migrate_lib/connections.py``. The API only returns secret field
values to pipeline runs, so when the source workspace is on this server they are
read from its database instead. A source on another server only yields secrets
if it still runs an OpenHEXA version that returns them. If a secret still comes
back empty, the connection is created anyway and a warning is recorded — the
user must set that secret manually on the target.

Connection slugs are preserved: unlike createWorkspace / createPipeline (which
re-derive the slug/code server-side), createConnection honors a caller-supplied
slug and only suffixes it on collision. The target workspace is fresh, so the
source slug carries over intact, keeping pipeline parameters that reference a
connection by slug valid.
"""

import uuid
from typing import Any

from openhexa.graphql.graphql_client.client import Client
from openhexa.graphql.graphql_client.exceptions import GraphQLClientError
from openhexa.graphql.graphql_client.input_types import (
    ConnectionFieldInput,
    ConnectionType,
    CreateConnectionInput,
)

from hexa.workspace_copier.endpoints import Endpoint
from hexa.workspace_copier.options import CopyOptions
from hexa.workspace_copier.progress import ProgressReporter
from hexa.workspace_copier.resources.base import ResourceCopier
from hexa.workspace_copier.results import ConnectionsResult, CopyResult
from hexa.workspace_copier.transport import GraphQLError, gql
from hexa.workspaces.models import ConnectionField

# `workspace.connections` is a (non-paginated) field on Workspace returning the
# full list; the SDK's workspace() doesn't pull fields, so we query it raw.
LIST_CONNECTIONS_QUERY = """
query ListConnections($slug: String!) {
    workspace(slug: $slug) {
        connections {
            id name slug description type
            fields { code value secret }
        }
    }
}
"""


class ConnectionsCopier(ResourceCopier):
    name = "connections"
    label = "Connections"
    option_fields = ("include_connection_secrets",)

    def copy(
        self,
        source: Endpoint,
        target: Endpoint,
        result: CopyResult,
        reporter: ProgressReporter,
        *,
        options: CopyOptions = CopyOptions(),
    ) -> None:
        conns_result = ConnectionsResult()
        result.connections = conns_result
        include_secrets = options.include_connection_secrets
        if not include_secrets:
            reporter.info(
                "   secrets are not copied — secret fields are created empty; "
                "set them manually on the target."
            )

        conns = _list_connections(source.client, source.slug)
        if conns is None:
            raise GraphQLError(
                f"source workspace '{source.slug}' not found while listing connections"
            )

        existing = {
            c["slug"] for c in (_list_connections(target.client, target.slug) or [])
        }
        local_secrets = (
            _local_secret_values(source.slug, conns)
            if include_secrets and _has_unreadable_secret(conns)
            else {}
        )

        for conn in conns:
            slug = conn["slug"]
            if slug in existing:
                conns_result.skipped.append(slug)
                reporter.info(f"   skipped connection '{slug}' (already exists)")
                continue
            try:
                fields_in = _build_fields(
                    conn, conns_result, include_secrets, local_secrets
                )
                res = target.client.create_connection(
                    input=CreateConnectionInput(
                        workspace_slug=target.slug,
                        name=conn["name"],
                        slug=slug,
                        type=ConnectionType(conn["type"]),
                        description=conn.get("description") or "",
                        fields=fields_in,
                    )
                )
                if not res.success or res.connection is None:
                    raise GraphQLError(
                        f"createConnection failed for '{slug}': "
                        + ",".join(e.value for e in (res.errors or []))
                    )
                conns_result.created.append((slug, len(fields_in)))
                reporter.info(f"   created connection '{slug}'")
            except (GraphQLError, GraphQLClientError):
                # Collect and continue (like files) so one bad connection
                # doesn't abort the rest of the copy.
                conns_result.failed.append(slug)
                reporter.warning(f"   FAILED to create connection '{slug}'")


def _list_connections(client: Client, slug: str) -> list[dict[str, Any]] | None:
    """Return the workspace's connections, or None if the workspace is absent."""
    data = gql(client, LIST_CONNECTIONS_QUERY, {"slug": slug}, "ListConnections")
    ws = data["workspace"]
    if ws is None:
        return None
    return list(ws["connections"])


def _has_unreadable_secret(conns: list[dict[str, Any]]) -> bool:
    return any(
        f.get("secret") and not f.get("value")
        for conn in conns
        for f in conn.get("fields") or []
    )


def _local_secret_values(
    source_slug: str, conns: list[dict[str, Any]]
) -> dict[tuple[str, str], str]:
    """Secret values of the source connections, keyed by (connection id, field code).

    Connection ids are UUIDs, which no two servers share: finding them in this
    server's database means the source is this server. A remote source gets an
    empty map.
    """
    ids = []
    for conn in conns:
        try:
            ids.append(uuid.UUID(conn["id"]))
        except ValueError:
            continue
    fields = ConnectionField.objects.filter(
        secret=True,
        connection_id__in=ids,
        connection__workspace__slug=source_slug,
    )
    return {(str(f.connection_id), f.code): f.value for f in fields}


def _build_fields(
    conn: dict[str, Any],
    result: ConnectionsResult,
    include_secrets: bool,
    local_secrets: dict[tuple[str, str], str],
) -> list[ConnectionFieldInput]:
    """Map source fields to ConnectionFieldInput, blanking secrets unless included."""
    fields_in: list[ConnectionFieldInput] = []
    for f in conn.get("fields") or []:
        secret = bool(f.get("secret"))
        if secret and not include_secrets:
            value = ""
        else:
            # The target column is NOT NULL: a null value (e.g. a secret the
            # source redacted) would fail the insert, so fall back to "".
            value = f.get("value") or local_secrets.get((conn["id"], f["code"])) or ""
            if secret and not value:
                result.warnings.append(
                    f"connection '{conn['slug']}' field '{f['code']}' is a secret "
                    "with no readable value on source — created empty; set it "
                    "manually on the target."
                )
        fields_in.append(
            ConnectionFieldInput(code=f["code"], secret=secret, value=value)
        )
    return fields_in
