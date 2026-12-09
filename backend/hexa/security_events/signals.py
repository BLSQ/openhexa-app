"""Record membership changes, whichever code path (GraphQL, admin, command) makes them."""

from django.db.models.signals import post_save, pre_delete, pre_save

from hexa.user_management.models import OrganizationMembership
from hexa.workspaces.models import WorkspaceMembership

from .api import record
from .models import SecurityEventType


def _record_membership(membership, action: str, **details) -> None:
    if isinstance(membership, OrganizationMembership):
        details["organization_id"] = membership.organization_id
    record(
        SecurityEventType.MEMBERSHIP_CHANGED,
        workspace=getattr(membership, "workspace", None),
        target=membership,
        action=action,
        member=membership.user.email,
        role=membership.role,
        **details,
    )


def remember_previous_role(sender, instance, **kwargs):
    if not instance._state.adding:
        instance._previous_role = (
            sender.objects.filter(pk=instance.pk).values_list("role", flat=True).first()
        )


def record_membership_saved(sender, instance, created, **kwargs):
    if created:
        _record_membership(instance, "added")
    elif instance._previous_role != instance.role:
        _record_membership(
            instance, "role_changed", previous_role=instance._previous_role
        )


def record_membership_deleted(sender, instance, **kwargs):
    # pre_delete rather than post_delete: when a workspace or user deletion cascades to
    # its memberships, the related rows are still there to describe the membership.
    _record_membership(instance, "removed")


for model in (WorkspaceMembership, OrganizationMembership):
    pre_save.connect(remember_previous_role, sender=model)
    post_save.connect(record_membership_saved, sender=model)
    pre_delete.connect(record_membership_deleted, sender=model)
