"""What a request tried to reach outside the token's workspace.

Out-of-scope objects are filtered out before the audit can see them, so an attempt only
shows in what the request asked for: the workspaces and objects named by the arguments of
the root fields that came back empty.
"""

from collections.abc import Iterator
from uuid import UUID

from django.db.models import Q

from hexa.data_studio.models import SavedQuery
from hexa.datasets.models import Dataset, DatasetVersion, DatasetVersionFile
from hexa.pipelines.models import Pipeline, PipelineRun, PipelineVersion
from hexa.webapps.models import Webapp
from hexa.workspaces.models import Connection, Workspace

from .classification import reachable_datasets

# Pipeline templates are absent: they are published across workspaces.
WORKSPACE_PATHS = {
    Connection: "workspace_id",
    Pipeline: "workspace_id",
    PipelineRun: "pipeline__workspace_id",
    PipelineVersion: "pipeline__workspace_id",
    SavedQuery: "workspace_id",
    Webapp: "workspace_id",
}
DATASET_PATHS = {
    Dataset: ("workspace_id", "id"),
    DatasetVersion: ("dataset__workspace_id", "dataset_id"),
    DatasetVersionFile: (
        "dataset_version__dataset__workspace_id",
        "dataset_version__dataset_id",
    ),
}
UUID_LENGTH = 36


def came_back_empty(result) -> bool:
    """Whether a root field found nothing, or failed."""
    if isinstance(result, dict):
        return not result.get("success", True) or result.get("total_items") == 0
    return result is None


def references(field_name: str, arguments: dict) -> Iterator[str | UUID]:
    """The workspace slugs and object ids named by the arguments of a root field."""

    def walk(key: str, value):
        if isinstance(value, dict):
            for child_key, child in value.items():
                yield from walk(child_key.replace("_", "").lower(), child)
        elif isinstance(value, list | tuple):
            for item in value:
                yield from walk(key, item)
        elif isinstance(value, UUID):
            yield value
        elif isinstance(value, str):
            is_slug = key.startswith("workspaceslug") or (
                key == "slug" and "workspace" in field_name.lower()
            )
            if is_slug:
                yield value
            elif len(value) == UUID_LENGTH:
                try:
                    yield UUID(value)
                except ValueError:
                    pass

    yield from walk("", arguments)


def foreign_workspaces_of(workspace: Workspace, named: set[str | UUID]) -> set[UUID]:
    """The workspaces other than `workspace` that `named` leads to."""
    ids = {name for name in named if isinstance(name, UUID)} - {workspace.id}
    slugs = {name for name in named if isinstance(name, str)} - {workspace.slug}
    foreign = set()
    if ids or slugs:
        foreign.update(
            Workspace.objects.filter(Q(pk__in=ids) | Q(slug__in=slugs)).values_list(
                "id", flat=True
            )
        )
    if ids:
        for model, path in WORKSPACE_PATHS.items():
            foreign.update(
                model._base_manager.filter(pk__in=ids).values_list(path, flat=True)
            )
        for model, paths in DATASET_PATHS.items():
            owners = dict(
                model._base_manager.filter(pk__in=ids).values_list(*reversed(paths))
            )
            reachable = reachable_datasets(workspace, set(owners))
            foreign.update(set(owners.values()) - set(reachable))
    return foreign - {workspace.id, None}
