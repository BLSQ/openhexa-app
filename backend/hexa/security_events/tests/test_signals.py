from hexa.core.test import TestCase
from hexa.security_events.models import SecurityEvent, SecurityEventType
from hexa.user_management.models import (
    Organization,
    OrganizationMembership,
    OrganizationMembershipRole,
    User,
)
from hexa.workspaces.models import WorkspaceMembership, WorkspaceMembershipRole
from hexa.workspaces.tests.testutils import create_workspace


class MembershipEventsTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user("jane@bluesquarehub.com", "password")
        cls.WORKSPACE = create_workspace()

    def membership_events(self):
        return list(
            SecurityEvent.objects.filter(
                type=SecurityEventType.MEMBERSHIP_CHANGED
            ).order_by("created_at")
        )

    def test_workspace_membership_lifecycle(self):
        membership = WorkspaceMembership.objects.create(
            workspace=self.WORKSPACE,
            user=self.USER,
            role=WorkspaceMembershipRole.VIEWER,
        )
        membership.role = WorkspaceMembershipRole.ADMIN
        membership.save()
        membership.save()
        membership.delete()

        self.assertEqual(
            [
                (e.workspace_id, e.details.get("action"), e.details.get("role"))
                for e in self.membership_events()
            ],
            [
                (self.WORKSPACE.id, "added", "VIEWER"),
                (self.WORKSPACE.id, "role_changed", "ADMIN"),
                (self.WORKSPACE.id, "removed", "ADMIN"),
            ],
        )
        self.assertEqual(self.membership_events()[1].details["previous_role"], "VIEWER")

    def test_organization_membership_is_recorded(self):
        organization = Organization.objects.create(name="Org")
        OrganizationMembership.objects.create(
            organization=organization,
            user=self.USER,
            role=OrganizationMembershipRole.MEMBER,
        )

        [event] = self.membership_events()
        self.assertEqual(
            (event.details["member"], event.details["organization_id"]),
            (self.USER.email, str(organization.id)),
        )

    def test_workspace_deletion_records_its_memberships_removal(self):
        WorkspaceMembership.objects.create(
            workspace=self.WORKSPACE,
            user=self.USER,
            role=WorkspaceMembershipRole.EDITOR,
        )

        workspace_id = self.WORKSPACE.id
        self.WORKSPACE.delete()

        self.assertEqual(
            [(e.workspace_id, e.details["action"]) for e in self.membership_events()],
            [(workspace_id, "added"), (workspace_id, "removed")],
        )
