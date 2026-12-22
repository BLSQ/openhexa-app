from hexa.core.test import GraphQLTestCase
from hexa.datasets.models import Dataset, DatasetLink, DatasetVisibility
from hexa.user_management.models import (
    OrganizationMembership,
    OrganizationMembershipRole,
    User,
)
from hexa.workspaces.models import WorkspaceMembership, WorkspaceMembershipRole
from hexa.workspaces.tests.testutils import create_workspace


class OrganizationWideDatasetLinkedAcrossOrganizationsTest(GraphQLTestCase):
    """A dataset shared with its own organization and linked into one workspace of
    another organization is shared with that workspace, not with the other
    organization.
    """

    @classmethod
    def setUpTestData(cls):
        cls.OWNER = User.objects.create_user("owner@bluesquarehub.com", "password")
        cls.NEIGHBOUR = User.objects.create_user(
            "neighbour@bluesquarehub.com", "password"
        )
        cls.SOURCE = create_workspace(name="Source", slug="source", db_name="source")
        cls.TARGET = create_workspace(name="Target", slug="target", db_name="target")
        cls.NEIGHBOUR_WORKSPACE = create_workspace(
            name="Neighbour",
            slug="neighbour",
            db_name="neighbour",
            organization=cls.TARGET.organization,
        )
        OrganizationMembership.objects.create(
            organization=cls.TARGET.organization,
            user=cls.NEIGHBOUR,
            role=OrganizationMembershipRole.MEMBER,
        )
        WorkspaceMembership.objects.create(
            user=cls.NEIGHBOUR,
            workspace=cls.NEIGHBOUR_WORKSPACE,
            role=WorkspaceMembershipRole.VIEWER,
        )
        cls.DATASET = Dataset.objects.create(
            workspace=cls.SOURCE,
            slug="org-wide",
            name="Org wide",
            description="",
            created_by=cls.OWNER,
            visibility=DatasetVisibility.ORGANIZATION,
        )
        DatasetLink.objects.create(
            dataset=cls.DATASET, workspace=cls.SOURCE, created_by=cls.OWNER
        )
        cls.TARGET_LINK = DatasetLink.objects.create(
            dataset=cls.DATASET, workspace=cls.TARGET, created_by=cls.OWNER
        )

    def setUp(self):
        self.client.force_login(self.NEIGHBOUR)

    def test_neighbour_cannot_open_the_dataset_by_id(self):
        response = self.run_query(
            "query ($id: ID!) { dataset(id: $id) { id } }",
            {"id": str(self.DATASET.id)},
        )
        self.assertIsNone(response["data"]["dataset"])

    def test_neighbour_cannot_open_the_link_into_the_target_workspace(self):
        response = self.run_query(
            "query ($id: ID!) { datasetLink(id: $id) { dataset { id } } }",
            {"id": str(self.TARGET_LINK.id)},
        )
        self.assertIsNone(response["data"]["datasetLink"])

    def test_neighbour_cannot_open_the_link_by_slug(self):
        response = self.run_query(
            """
            query ($workspaceSlug: String!, $datasetSlug: String!) {
                datasetLinkBySlug(workspaceSlug: $workspaceSlug, datasetSlug: $datasetSlug) {
                    dataset { id }
                }
            }
            """,
            {"workspaceSlug": self.TARGET.slug, "datasetSlug": self.DATASET.slug},
        )
        self.assertIsNone(response["data"]["datasetLinkBySlug"])

    def test_neighbour_workspace_does_not_list_the_dataset(self):
        response = self.run_query(
            """
            query ($slug: String!) {
                workspace(slug: $slug) { datasets { items { dataset { id } } } }
            }
            """,
            {"slug": self.NEIGHBOUR_WORKSPACE.slug},
        )
        self.assertEqual([], response["data"]["workspace"]["datasets"]["items"])
