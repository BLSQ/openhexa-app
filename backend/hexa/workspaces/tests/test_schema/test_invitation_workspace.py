from hexa.core.test import GraphQLTestCase
from hexa.user_management.models import User
from hexa.workspaces.models import (
    WorkspaceInvitation,
    WorkspaceMembership,
    WorkspaceMembershipRole,
)
from hexa.workspaces.tests.testutils import create_workspace


class InvitationWorkspaceTest(GraphQLTestCase):
    """An invitation names its workspace; reading the workspace takes accepting it."""

    QUERY = """
        query {
            pendingWorkspaceInvitations {
                items { status workspace { %s } }
            }
        }
    """

    @classmethod
    def setUpTestData(cls):
        cls.ADMIN = User.objects.create_user("admin@bluesquarehub.com", "password")
        cls.INVITEE = User.objects.create_user("invitee@bluesquarehub.com", "password")
        cls.WORKSPACE = create_workspace(name="Invited To", description="Members only")
        WorkspaceMembership.objects.create(
            user=cls.ADMIN,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.ADMIN,
        )
        WorkspaceInvitation.objects.create(
            email=cls.INVITEE.email,
            workspace=cls.WORKSPACE,
            invited_by=cls.ADMIN,
            role=WorkspaceMembershipRole.VIEWER,
        )

    def test_invitee_reads_which_workspace_invites_them(self):
        self.client.force_login(self.INVITEE)
        response = self.run_query(self.QUERY % "slug name")
        self.assertNotIn("errors", response)
        self.assertEqual(
            [
                {
                    "status": "PENDING",
                    "workspace": {"slug": self.WORKSPACE.slug, "name": "Invited To"},
                }
            ],
            response["data"]["pendingWorkspaceInvitations"]["items"],
        )

    def test_invitee_cannot_read_the_workspace_content(self):
        self.client.force_login(self.INVITEE)
        for fields in (
            "connections { slug }",
            "bucket { objects { items { key } } }",
            "database { tables { items { name } } }",
            "members { totalItems }",
        ):
            with self.subTest(fields=fields):
                response = self.run_query(self.QUERY % fields)
                self.assertIn("errors", response)
                self.assertIsNone(response["data"])

    def test_invitee_gets_null_for_optional_fields(self):
        self.client.force_login(self.INVITEE)
        response = self.run_query(self.QUERY % "description")
        self.assertEqual(
            {"description": None},
            response["data"]["pendingWorkspaceInvitations"]["items"][0]["workspace"],
        )

    def test_invitee_reads_the_workspace_once_a_member(self):
        WorkspaceMembership.objects.create(
            user=self.INVITEE,
            workspace=self.WORKSPACE,
            role=WorkspaceMembershipRole.VIEWER,
        )
        self.client.force_login(self.INVITEE)
        response = self.run_query(self.QUERY % "description connections { slug }")
        self.assertNotIn("errors", response)
        self.assertEqual(
            {"description": "Members only", "connections": []},
            response["data"]["pendingWorkspaceInvitations"]["items"][0]["workspace"],
        )
