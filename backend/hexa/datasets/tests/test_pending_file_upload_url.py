from django.conf import settings

from hexa.core.test import GraphQLTestCase
from hexa.datasets.models import Dataset, DatasetVersion, DatasetVersionFile
from hexa.files import storage
from hexa.user_management.models import User
from hexa.workspaces.models import WorkspaceMembership, WorkspaceMembershipRole
from hexa.workspaces.tests.testutils import create_workspace


class PendingDatasetFileUploadUrlTest(GraphQLTestCase):
    """Calling createDatasetVersionFile again for a file whose upload never
    finished hands out an upload URL: it must take the same permission as creating
    the file.
    """

    @classmethod
    def setUpTestData(cls):
        cls.EDITOR = User.objects.create_user("editor@bluesquarehub.com", "password")
        cls.VIEWER = User.objects.create_user("viewer@bluesquarehub.com", "password")
        workspace = create_workspace(
            name="Workspace", slug="workspace", db_name="workspace"
        )
        WorkspaceMembership.objects.create(
            user=cls.EDITOR, workspace=workspace, role=WorkspaceMembershipRole.EDITOR
        )
        WorkspaceMembership.objects.create(
            user=cls.VIEWER, workspace=workspace, role=WorkspaceMembershipRole.VIEWER
        )
        dataset = Dataset.objects.create_if_has_perm(
            cls.EDITOR, workspace, name="Dataset", description=""
        )
        cls.VERSION = DatasetVersion.objects.create_if_has_perm(
            cls.EDITOR, dataset, name="v1", changelog=""
        )
        DatasetVersionFile.objects.create_if_has_perm(
            cls.EDITOR,
            cls.VERSION,
            uri=cls.VERSION.get_full_uri("data.csv"),
            content_type="text/csv",
        )

    def setUp(self):
        storage.reset()
        storage.create_bucket(settings.WORKSPACE_DATASETS_BUCKET)

    def request_upload(self, selection):
        return self.run_query(
            """
            mutation ($input: CreateDatasetVersionFileInput!) {
                createDatasetVersionFile(input: $input) { %s }
            }
            """
            % selection,
            {
                "input": {
                    "versionId": str(self.VERSION.id),
                    "uri": "data.csv",
                    "contentType": "text/csv",
                }
            },
        )["data"]["createDatasetVersionFile"]

    def test_viewer_cannot_resume_the_upload_of_a_pending_file(self):
        self.client.force_login(self.VIEWER)
        self.assertEqual(
            {"success": False, "errors": ["PERMISSION_DENIED"]},
            self.request_upload("success errors"),
        )

    def test_editor_resumes_the_upload_of_a_pending_file(self):
        self.client.force_login(self.EDITOR)
        result = self.request_upload("success errors uploadUrl")
        self.assertTrue(result["success"])
        self.assertIsNotNone(result["uploadUrl"])
        self.assertEqual(1, DatasetVersionFile.objects.count())
