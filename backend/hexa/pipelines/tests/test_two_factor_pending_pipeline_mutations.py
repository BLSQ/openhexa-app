import base64
import io
import zipfile

from django.test import Client
from django.utils import timezone
from django_otp.plugins.otp_email.models import EmailDevice

from hexa.core.test import GraphQLTestCase
from hexa.pipelines.models import (
    Pipeline,
    PipelineRun,
    PipelineRunState,
    PipelineRunTrigger,
    PipelineVersion,
)
from hexa.user_management.models import User
from hexa.workspaces.authentication import WorkspaceToken
from hexa.workspaces.models import WorkspaceMembership, WorkspaceMembershipRole
from hexa.workspaces.tests.testutils import create_workspace


class TwoFactorPendingPipelineMutationsTest(GraphQLTestCase):
    """A session still waiting for its second factor reads no pipeline data.

    `Query.pipeline` and friends are `@loginRequired`, which refuses such a session;
    these mutations are not, and return a Pipeline or PipelineVersion whose fields
    do not check access again.
    """

    # The default test client marks every login as having passed 2FA.
    client_class = Client

    @classmethod
    def setUpTestData(cls):
        cls.EDITOR = User.objects.create_user("editor@bluesquarehub.com", "pwd")
        EmailDevice.objects.create(user=cls.EDITOR, name="default", confirmed=True)
        cls.WORKSPACE = create_workspace(name="Two factor")
        cls.MEMBERSHIP = WorkspaceMembership.objects.create(
            user=cls.EDITOR,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.EDITOR,
        )
        cls.PIPELINE = Pipeline.objects.create(
            name="Pipeline",
            code="pipeline",
            workspace=cls.WORKSPACE,
            webhook_enabled=True,
        )
        cls.PIPELINE.generate_webhook_token()
        cls.VERSION = PipelineVersion.objects.create(
            pipeline=cls.PIPELINE,
            version_number=1,
            zipfile=b"private pipeline code",
            parameters=[],
        )
        PipelineRun.objects.create(
            pipeline=cls.PIPELINE,
            pipeline_version=cls.VERSION,
            run_id="run",
            trigger_mode=PipelineRunTrigger.MANUAL,
            execution_date=timezone.now(),
            state=PipelineRunState.SUCCESS,
            config={"value": "private run config"},
        )

    def setUp(self):
        super().setUp()
        self.client.force_login(self.EDITOR)

    def test_generate_webhook_url_does_not_return_the_pipeline(self):
        token = self.PIPELINE.webhook_token

        r = self.run_query(
            """
            mutation ($input: GeneratePipelineWebhookUrlInput!) {
                generatePipelineWebhookUrl(input: $input) {
                    pipeline {
                        webhookUrl
                        runs { items { config } }
                        versions { items { zipfile } }
                    }
                }
            }
            """,
            {"input": {"id": str(self.PIPELINE.id)}},
        )

        self.assertNotIn("private run config", str(r))
        self.assertNotIn(base64.b64encode(b"private pipeline code").decode(), str(r))
        self.PIPELINE.refresh_from_db()
        self.assertEqual(token, self.PIPELINE.webhook_token)

    def test_update_pipeline_version_does_not_return_the_code(self):
        r = self.run_query(
            """
            mutation ($input: UpdatePipelineVersionInput!) {
                updatePipelineVersion(input: $input) {
                    pipelineVersion { zipfile }
                }
            }
            """,
            {"input": {"id": str(self.VERSION.id)}},
        )

        self.assertNotIn(base64.b64encode(b"private pipeline code").decode(), str(r))

    def upload_version(self, headers=None):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr(
                "pipeline.py",
                "from openhexa.sdk import pipeline\n\n"
                "@pipeline(name='Pipeline')\n"
                "def run():\n"
                "    pass\n",
            )
        return self.run_query(
            """
            mutation ($input: UploadPipelineInput!) {
                uploadPipeline(input: $input) { success errors }
            }
            """,
            {
                "input": {
                    "code": self.PIPELINE.code,
                    "workspaceSlug": self.WORKSPACE.slug,
                    "name": "Version 2",
                    "parameters": [],
                    "zipfile": base64.b64encode(buffer.getvalue()).decode(),
                }
            },
            headers=headers or {},
        )

    def test_upload_pipeline_is_refused(self):
        r = self.upload_version()

        self.assertIsNone(r["data"])
        self.assertEqual(1, self.PIPELINE.versions.count())

    def test_workspace_token_still_uploads_a_version(self):
        """The CLI pushes with a workspace token, which skips the second factor."""
        self.client.logout()
        token = WorkspaceToken.issue(
            user=self.EDITOR, workspace=self.WORKSPACE, membership=self.MEMBERSHIP
        ).sign()

        r = self.upload_version(headers={"HTTP_AUTHORIZATION": f"Bearer {token}"})

        self.assertEqual({"success": True, "errors": []}, r["data"]["uploadPipeline"])
        self.assertEqual(2, self.PIPELINE.versions.count())
