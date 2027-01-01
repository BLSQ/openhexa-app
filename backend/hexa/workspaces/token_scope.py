"""What a workspace token may act on.

A token reaches what its workspace reaches: everything the workspace owns, and, to read
only, the datasets linked to it or shared with its organization. Anything whose workspace
is unknown (organizations, teams, permissions without an object) is out of scope.
"""

from uuid import UUID

from hexa.datasets.models import Dataset
from hexa.user_management.models import ServicePrincipal

from .ownership import dataset_id_of, workspace_id_of

DATASET_READ_PERMISSIONS = frozenset(
    {
        "datasets.view_dataset",
        "datasets.view_dataset_version",
        "datasets.view_dataset_version_file",
        "datasets.download_dataset_version",
    }
)


def is_in_scope(principal: ServicePrincipal, perm: str, obj) -> bool:
    """Whether `principal` may use `perm` on `obj`, its role put aside."""
    if perm == "datasets.link_dataset":
        # Superusers skip the permission function, which checks the dataset too.
        dataset, workspace = obj
        return _owns(principal, workspace) and _reaches_dataset(principal, dataset.id)
    if perm == "datasets.delete_dataset_link":
        # Either side of a link may undo it.
        return _owns(principal, obj) or _owns(principal, obj.dataset)
    if _owns(principal, obj):
        return True
    return perm in DATASET_READ_PERMISSIONS and _reaches_dataset(
        principal, dataset_id_of(obj)
    )


def _owns(principal: ServicePrincipal, obj) -> bool:
    return workspace_id_of(obj) in principal.workspace_ids


def _reaches_dataset(principal: ServicePrincipal, dataset_id: UUID | None) -> bool:
    return Dataset.objects.filter_for_user(principal).filter(pk=dataset_id).exists()
