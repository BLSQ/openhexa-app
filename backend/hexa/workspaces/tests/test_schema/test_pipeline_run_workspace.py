from django.core.signing import Signer

from hexa.core.test import GraphQLTestCase
from hexa.pipelines.models import (
    Pipeline,
    PipelineRunState,
    PipelineRunTrigger,
    PipelineVersion,
)
from hexa.user_management.models import User
from hexa.workspaces.models import Connection, ConnectionField, ConnectionType
from hexa.workspaces.tests.testutils import create_workspace


class PipelineRunWorkspaceTest(GraphQLTestCase):
    """A pipeline run still reads its own workspace through the workspace guard.

    The queries mirror what the OpenHEXA SDK sends from a running pipeline.
    """

    WORKSPACE_QUERY = """
        query ($slug: String!) {
            workspace(slug: $slug) {
                slug
                countries { code }
                configuration
                connections { slug }
                datasets { items { id } }
            }
        }
    """
    CONNECTION_QUERY = """
        query ($workspaceSlug: String!, $connectionSlug: String!) {
            connectionBySlug(
                workspaceSlug: $workspaceSlug, connectionSlug: $connectionSlug
            ) {
                slug
                type
                fields { code value }
            }
        }
    """

    @classmethod
    def setUpTestData(cls):
        cls.ADMIN = User.objects.create_user(
            "admin@bluesquarehub.com", "password", is_superuser=True
        )
        cls.WORKSPACE = create_workspace(
            cls.ADMIN, name="Pipeline Workspace", description=""
        )
        cls.OTHER_WORKSPACE = create_workspace(
            cls.ADMIN, name="Other Workspace", description=""
        )
        cls.CONNECTION = Connection.objects.create_if_has_perm(
            cls.ADMIN,
            cls.WORKSPACE,
            name="DHIS2",
            connection_type=ConnectionType.DHIS2,
        )
        ConnectionField.objects.create(
            connection=cls.CONNECTION, code="username", value="hexa", secret=False
        )
        ConnectionField.objects.create(
            connection=cls.CONNECTION, code="password", value="s3cret", secret=True
        )
        cls.OTHER_CONNECTION = Connection.objects.create_if_has_perm(
            cls.ADMIN,
            cls.OTHER_WORKSPACE,
            name="Other DHIS2",
            connection_type=ConnectionType.DHIS2,
        )
        cls.PIPELINE = Pipeline.objects.create(
            code="pipeline", name="Pipeline", workspace=cls.WORKSPACE
        )
        cls.PIPELINE_VERSION = PipelineVersion.objects.create(
            pipeline=cls.PIPELINE, version_number=1, zipfile=b"zip"
        )

    def run_headers(self, user, trigger):
        run = self.PIPELINE.run(user, self.PIPELINE_VERSION, trigger, {})
        run.state = PipelineRunState.RUNNING
        run.save()
        token = Signer().sign_object(str(run.access_token))
        return {"HTTP_Authorization": f"Bearer {token}"}

    def assert_reads_its_workspace(self, headers):
        response = self.run_query(
            self.WORKSPACE_QUERY, {"slug": self.WORKSPACE.slug}, headers=headers
        )
        self.assertNotIn("errors", response)
        workspace = response["data"]["workspace"]
        self.assertEqual(self.WORKSPACE.slug, workspace["slug"])
        self.assertEqual([{"slug": self.CONNECTION.slug}], workspace["connections"])

    def test_manual_run_reads_its_workspace(self):
        self.assert_reads_its_workspace(
            self.run_headers(self.ADMIN, PipelineRunTrigger.MANUAL)
        )

    def test_scheduled_run_reads_its_workspace(self):
        self.assert_reads_its_workspace(
            self.run_headers(None, PipelineRunTrigger.SCHEDULED)
        )

    def test_run_reads_the_secret_fields_of_its_connections(self):
        response = self.run_query(
            self.CONNECTION_QUERY,
            {
                "workspaceSlug": self.WORKSPACE.slug,
                "connectionSlug": self.CONNECTION.slug,
            },
            headers=self.run_headers(None, PipelineRunTrigger.SCHEDULED),
        )
        self.assertNotIn("errors", response)
        self.assertEqual(
            {"username": "hexa", "password": "s3cret"},
            {
                field["code"]: field["value"]
                for field in response["data"]["connectionBySlug"]["fields"]
            },
        )

    def test_run_cannot_read_another_workspace(self):
        headers = self.run_headers(self.ADMIN, PipelineRunTrigger.MANUAL)

        workspace = self.run_query(
            self.WORKSPACE_QUERY, {"slug": self.OTHER_WORKSPACE.slug}, headers=headers
        )
        connection = self.run_query(
            self.CONNECTION_QUERY,
            {
                "workspaceSlug": self.OTHER_WORKSPACE.slug,
                "connectionSlug": self.OTHER_CONNECTION.slug,
            },
            headers=headers,
        )

        self.assertIsNone(workspace["data"]["workspace"])
        self.assertIsNone(connection["data"]["connectionBySlug"])
