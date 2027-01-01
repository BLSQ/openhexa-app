"""Audit of the requests made with workspace tokens.

Tokens are confined to their workspace (see `hexa.workspaces.token_scope`). This records
each GraphQL request made with one: whether it stayed inside the workspace, and what it
tried to reach outside, so that administrators can find broken scripts and misuse.

``classification``: how far the objects that were returned reach
``blocked``: what was asked for outside the workspace, and not returned
``extension``: Ariadne extension watcher
"""

from .extension import WorkspaceScopeAudit, audit_extensions

__all__ = ["WorkspaceScopeAudit", "audit_extensions"]
