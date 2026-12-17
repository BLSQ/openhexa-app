from django_otp.plugins.otp_email.models import EmailDevice

from config.schema import schema
from hexa.core.test import GraphQLTestCase
from hexa.user_management.models import User
from hexa.workspaces.models import WorkspaceMembership, WorkspaceMembershipRole
from hexa.workspaces.schema.types import WORKSPACE_OPEN_FIELDS, can_view_workspace
from hexa.workspaces.tests.testutils import create_workspace


class WorkspaceGuardTest(GraphQLTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.MEMBER = User.objects.create_user("member@bluesquarehub.com", "password")
        cls.OUTSIDER = User.objects.create_user(
            "outsider@bluesquarehub.com", "password"
        )
        cls.WORKSPACE = create_workspace(name="Guarded", description="Members only")
        WorkspaceMembership.objects.create(
            user=cls.MEMBER,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.VIEWER,
        )

    def test_open_fields_are_the_reviewed_ones(self):
        # Opening a field shows it to anyone who holds a workspace, whatever the path
        # that led them to it: invitees, readers of a shared dataset, anonymous
        # visitors of a public web app.
        self.assertEqual(
            {"slug", "name", "countries", "organization"}, WORKSPACE_OPEN_FIELDS
        )

    def test_every_other_field_is_guarded(self):
        fields = schema.type_map["Workspace"].fields
        unguarded = {
            name
            for name, field in fields.items()
            if not getattr(field.resolve, "is_guarded", False)
        }
        self.assertEqual(WORKSPACE_OPEN_FIELDS, unguarded)

    def test_can_view_workspace(self):
        self.assertTrue(
            can_view_workspace(self.mock_request(self.MEMBER), self.WORKSPACE.pk)
        )
        self.assertFalse(
            can_view_workspace(self.mock_request(self.OUTSIDER), self.WORKSPACE.pk)
        )

    def test_can_view_workspace_joined_during_the_request(self):
        request = self.mock_request(self.OUTSIDER)
        self.assertFalse(can_view_workspace(request, self.WORKSPACE.pk))

        WorkspaceMembership.objects.create(
            user=self.OUTSIDER,
            workspace=self.WORKSPACE,
            role=WorkspaceMembershipRole.VIEWER,
        )

        self.assertTrue(can_view_workspace(request, self.WORKSPACE.pk))

    def test_can_view_workspace_looks_up_a_refused_workspace_once(self):
        request = self.mock_request(self.OUTSIDER)
        can_view_workspace(request, self.WORKSPACE.pk)
        can_view_workspace(request, self.WORKSPACE.pk)

        with self.assertNumQueries(0):
            self.assertFalse(can_view_workspace(request, self.WORKSPACE.pk))

    def test_can_view_workspace_waits_for_the_second_factor(self):
        EmailDevice.objects.create(user=self.MEMBER, name="default", confirmed=True)

        self.assertFalse(
            can_view_workspace(self.mock_request(self.MEMBER), self.WORKSPACE.pk)
        )

    def test_member_reads_guarded_fields(self):
        self.client.force_login(self.MEMBER)
        response = self.run_query(
            """
            query ($slug: String!) {
                workspace(slug: $slug) { slug description connections { slug } }
            }
            """,
            {"slug": self.WORKSPACE.slug},
        )
        self.assertNotIn("errors", response)
        self.assertEqual(
            {
                "slug": self.WORKSPACE.slug,
                "description": "Members only",
                "connections": [],
            },
            response["data"]["workspace"],
        )
