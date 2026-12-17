from hexa.core.test import GraphQLTestCase
from hexa.user_management.models import (
    Organization,
    OrganizationMembership,
    OrganizationMembershipRole,
    User,
)
from hexa.workspaces.models import WorkspaceMembership, WorkspaceMembershipRole
from hexa.workspaces.tests.testutils import create_workspace


class MembershipWorkspacesTest(GraphQLTestCase):
    """The workspaces of a member are listed to those who can see these workspaces."""

    QUERY = """
        query ($slug: String!) {
            workspace(slug: $slug) {
                members {
                    items {
                        user { email }
                        organizationMembership {
                            workspaceMemberships { workspace { slug } }
                        }
                    }
                }
            }
        }
    """

    @classmethod
    def setUpTestData(cls):
        cls.ORGANIZATION = Organization.objects.create(name="Organization")
        cls.SHARED = create_workspace(
            name="Shared",
            slug="shared",
            db_name="shared",
            organization=cls.ORGANIZATION,
        )
        cls.OTHER = create_workspace(
            name="Other", slug="other", db_name="other", organization=cls.ORGANIZATION
        )
        cls.WORKSPACE_ADMIN = User.objects.create_user(
            "workspace-admin@bluesquarehub.com", "password"
        )
        cls.ORGANIZATION_ADMIN = User.objects.create_user(
            "organization-admin@bluesquarehub.com", "password"
        )
        cls.COLLEAGUE = User.objects.create_user(
            "colleague@bluesquarehub.com", "password"
        )
        WorkspaceMembership.objects.create(
            user=cls.WORKSPACE_ADMIN,
            workspace=cls.SHARED,
            role=WorkspaceMembershipRole.ADMIN,
        )
        for workspace in (cls.SHARED, cls.OTHER):
            WorkspaceMembership.objects.create(
                user=cls.COLLEAGUE,
                workspace=workspace,
                role=WorkspaceMembershipRole.EDITOR,
            )
        OrganizationMembership.objects.create(
            user=cls.COLLEAGUE,
            organization=cls.ORGANIZATION,
            role=OrganizationMembershipRole.MEMBER,
        )
        OrganizationMembership.objects.create(
            user=cls.ORGANIZATION_ADMIN,
            organization=cls.ORGANIZATION,
            role=OrganizationMembershipRole.ADMIN,
        )

    def colleague_workspaces(self):
        response = self.run_query(self.QUERY, {"slug": self.SHARED.slug})
        self.assertNotIn("errors", response)
        colleague = next(
            item
            for item in response["data"]["workspace"]["members"]["items"]
            if item["user"]["email"] == self.COLLEAGUE.email
        )
        return sorted(
            membership["workspace"]["slug"]
            for membership in colleague["organizationMembership"][
                "workspaceMemberships"
            ]
        )

    def test_workspace_admin_only_sees_the_workspaces_they_share(self):
        self.client.force_login(self.WORKSPACE_ADMIN)
        self.assertEqual(["shared"], self.colleague_workspaces())

    def test_organization_admin_sees_every_workspace_of_the_member(self):
        self.client.force_login(self.ORGANIZATION_ADMIN)
        self.assertEqual(["other", "shared"], self.colleague_workspaces())
