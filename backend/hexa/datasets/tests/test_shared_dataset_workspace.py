from hexa.core.test import GraphQLTestCase
from hexa.datasets.models import Dataset, DatasetLink
from hexa.user_management.models import User
from hexa.workspaces.models import WorkspaceMembership, WorkspaceMembershipRole
from hexa.workspaces.tests.testutils import create_workspace


class SharedDatasetWorkspaceTest(GraphQLTestCase):
    """Sharing a dataset with a workspace shares the dataset, not the workspaces."""

    CONTENT_FIELDS = (
        "connections { slug }",
        "bucket { objects { items { key } } }",
        "database { tables { items { name } } }",
        "datasets { items { id } }",
    )

    @classmethod
    def setUpTestData(cls):
        cls.OWNER = User.objects.create_user("owner@bluesquarehub.com", "password")
        cls.READER = User.objects.create_user("reader@bluesquarehub.com", "password")
        cls.SOURCE = create_workspace(
            name="Source", slug="source", db_name="source", description="Members only"
        )
        cls.TARGET = create_workspace(
            name="Target",
            slug="target",
            db_name="target",
            description="Members only",
            organization=cls.SOURCE.organization,
        )
        WorkspaceMembership.objects.create(
            user=cls.OWNER, workspace=cls.SOURCE, role=WorkspaceMembershipRole.ADMIN
        )
        WorkspaceMembership.objects.create(
            user=cls.READER, workspace=cls.TARGET, role=WorkspaceMembershipRole.VIEWER
        )
        cls.DATASET = Dataset.objects.create(
            workspace=cls.SOURCE,
            slug="shared",
            name="Shared",
            description="",
            created_by=cls.OWNER,
        )
        DatasetLink.objects.create(
            dataset=cls.DATASET, workspace=cls.SOURCE, created_by=cls.OWNER
        )
        DatasetLink.objects.create(
            dataset=cls.DATASET, workspace=cls.TARGET, created_by=cls.OWNER
        )

    def query_dataset(self, selection):
        return self.run_query(
            "query ($id: ID!) { dataset(id: $id) { slug %s } }" % selection,
            {"id": str(self.DATASET.id)},
        )

    def test_reader_sees_which_workspace_owns_the_dataset(self):
        self.client.force_login(self.READER)
        response = self.query_dataset("workspace { slug name description }")
        self.assertNotIn("errors", response)
        self.assertEqual(
            {"slug": self.SOURCE.slug, "name": "Source", "description": None},
            response["data"]["dataset"]["workspace"],
        )

    def test_reader_cannot_read_the_owning_workspace(self):
        self.client.force_login(self.READER)
        for fields in self.CONTENT_FIELDS:
            with self.subTest(fields=fields):
                response = self.query_dataset("workspace { %s }" % fields)
                self.assertIn("errors", response)
                self.assertIsNone(response["data"]["dataset"]["workspace"])

    def test_owner_sees_which_workspaces_the_dataset_is_shared_with(self):
        self.client.force_login(self.OWNER)
        response = self.query_dataset(
            "links { items { workspace { slug name description } } }"
        )
        self.assertNotIn("errors", response)
        self.assertEqual(
            [
                {
                    "workspace": {
                        "slug": self.TARGET.slug,
                        "name": "Target",
                        "description": None,
                    }
                }
            ],
            response["data"]["dataset"]["links"]["items"],
        )

    def test_owner_cannot_read_the_workspaces_the_dataset_is_shared_with(self):
        self.client.force_login(self.OWNER)
        for fields in self.CONTENT_FIELDS:
            with self.subTest(fields=fields):
                response = self.query_dataset(
                    "links { items { workspace { %s } } }" % fields
                )
                self.assertIn("errors", response)
                self.assertIsNone(response["data"]["dataset"])

    def test_owner_reads_their_own_workspace(self):
        self.client.force_login(self.OWNER)
        response = self.query_dataset("workspace { description connections { slug } }")
        self.assertNotIn("errors", response)
        self.assertEqual(
            {"description": "Members only", "connections": []},
            response["data"]["dataset"]["workspace"],
        )
