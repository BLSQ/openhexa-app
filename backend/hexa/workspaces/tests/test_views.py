import hmac
from urllib.parse import quote

from django.core.signing import Signer
from django.test import Client, override_settings
from django.urls import reverse
from django_otp import DEVICE_ID_SESSION_KEY

from hexa.core.test import TestCase
from hexa.databases.api import get_db_server_credentials
from hexa.notebooks.models import NotebookSession
from hexa.pipelines.models import Pipeline, PipelineRunState, PipelineRunTrigger
from hexa.security_events.models import SecurityEvent, SecurityEventType
from hexa.user_management.models import (
    Organization,
    OrganizationMembership,
    OrganizationMembershipRole,
    User,
)
from hexa.workspaces.authentication import (
    IdentityToken,
    MembershipToken,
    NotebookToken,
    WorkspaceToken,
)
from hexa.workspaces.models import (
    WorkspaceMembership,
    WorkspaceMembershipRole,
    build_notebooks_server_hash,
)
from hexa.workspaces.tests.testutils import create_workspace


class ViewsTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.USER_JANE = User.objects.create_user(
            "jane@bluesquarehub.com",
            "janerocks2",
        )

        cls.USER_JULIA = User.objects.create_user(
            "julia@bluesquarehub.com", "juliaspassword", is_superuser=True
        )

        cls.USER_REBECCA = User.objects.create_user(
            "rebecca@bluesquarehub.com",
            "standardpassword",
        )

        cls.WORKSPACE = create_workspace(
            cls.USER_JULIA,
            name="Senegal Workspace",
            description="This is a workspace for Senegal",
            countries=[{"code": "AL"}],
        )

        cls.WORKSPACE_MEMBERSHIP_JULIA = WorkspaceMembership.objects.get(
            workspace=cls.WORKSPACE, user=cls.USER_JULIA
        )

        cls.WORKSPACE_MEMBERSHIP_REBECCA = WorkspaceMembership.objects.create(
            user=cls.USER_REBECCA,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.VIEWER,
        )

        cls.PIPELINE = Pipeline.objects.create(
            workspace=cls.WORKSPACE,
            name="Test pipeline",
            code="my-pipeline",
            description="This is a test pipeline",
        )
        cls.PIPELINE.upload_new_version(
            cls.USER_JULIA, zipfile=b"", parameters=[], name="Version"
        )

    def test_workspace_credentials_401_no_permission(self):
        """User without any access to workspace gets 401"""
        self.client.force_login(self.USER_JANE)
        response = self.client.post(
            reverse("workspaces:credentials"),
            data={"workspace": self.WORKSPACE.slug},
        )
        self.assertEqual(response.status_code, 401)

    def test_workspace_credentials_anonymous(self):
        response = self.client.post(
            reverse("workspaces:credentials"),
            data={"workspace": self.WORKSPACE.slug},
        )
        self.assertEqual(response.status_code, 401)

    def test_credentials_no_workspace(self):
        response = self.client.post(
            reverse("workspaces:credentials"),
        )
        self.assertEqual(response.status_code, 400)

    def test_workspace_credentials_for_notebooks_401(self):
        self.client.force_login(self.USER_REBECCA)
        response = self.client.post(
            reverse(
                "workspaces:credentials",
            ),
            data={"workspace": self.WORKSPACE.slug},
        )
        self.assertEqual(response.status_code, 401)

    def test_workspace_for_notebooks_credentials_200(self):
        self.client.force_login(self.USER_JULIA)
        response = self.client.post(
            reverse("workspaces:credentials"),
            data={"workspace": self.WORKSPACE.slug},
        )

        db_credentials = get_db_server_credentials()

        self.maxDiff = None

        response_data = response.json()
        self.assertEqual(response.status_code, 200)
        self.maxDiff = None

        # Expected URL should include application_name with user + workspace
        expected_db_url = (
            f"{self.WORKSPACE.db_url}"
            f"?application_name={quote(f'notebook /user/{self.USER_JULIA.email}/{self.WORKSPACE.slug}')}"
        )

        self.assertEqual(
            response_data["env"],
            {
                "WORKSPACE_BUCKET_NAME": self.WORKSPACE.bucket_name,
                "WORKSPACE_DATABASE_DB_NAME": self.WORKSPACE.db_name,
                "WORKSPACE_DATABASE_HOST": self.WORKSPACE.db_host,
                "WORKSPACE_DATABASE_PORT": db_credentials["port"],
                "WORKSPACE_DATABASE_USERNAME": self.WORKSPACE.db_name,
                "WORKSPACE_DATABASE_PASSWORD": self.WORKSPACE.db_password,
                "WORKSPACE_DATABASE_URL": expected_db_url,
                "WORKSPACE_STORAGE_ENGINE": "dummy",
                "HEXA_TOKEN": Signer().sign_object(
                    self.WORKSPACE_MEMBERSHIP_JULIA.access_token
                ),
            },
        )
        self.assertEqual(
            response_data["notebooks_server_hash"],
            self.WORKSPACE.workspacemembership_set.get(
                user=self.USER_JULIA
            ).notebooks_server_hash,
        )

    def fetch_notebook_token(self, **headers):
        self.client.force_login(self.USER_JULIA)
        response = self.client.post(
            reverse("workspaces:credentials"),
            data={"workspace": self.WORKSPACE.slug},
            **headers,
        )
        return WorkspaceToken.authenticate(response.json()["env"]["HEXA_TOKEN"])

    @override_settings(HUB_API_TOKEN="hub-secret")
    def test_credentials_give_a_notebook_token_to_the_hub_only(self):
        proof = hmac.new(b"hub-secret", b"workspace-credentials", "sha256").hexdigest()
        token = self.fetch_notebook_token(HTTP_X_HUB_TOKEN=proof)
        self.assertIsInstance(token, NotebookToken)
        self.assertEqual(
            (token.user, token.workspace), (self.USER_JULIA, self.WORKSPACE)
        )

        for headers in ({}, {"HTTP_X_HUB_TOKEN": "hub-secret"}):
            with self.subTest(headers=headers):
                self.assertIsInstance(
                    self.fetch_notebook_token(**headers), MembershipToken
                )

    @override_settings(HUB_API_TOKEN="")
    def test_credentials_give_no_notebook_token_without_a_configured_hub(self):
        proof = hmac.new(b"", b"workspace-credentials", "sha256").hexdigest()
        for value in ("", proof):
            with self.subTest(value=value):
                self.assertIsInstance(
                    self.fetch_notebook_token(HTTP_X_HUB_TOKEN=value), MembershipToken
                )

    @override_settings(HUB_API_TOKEN="hub-secret")
    def test_credentials_refused_to_notebook_tokens(self):
        session, key = NotebookSession.objects.start(
            user=self.USER_JULIA, workspace=self.WORKSPACE
        )
        token = NotebookToken(session, key).sign()
        proof = hmac.new(b"hub-secret", b"workspace-credentials", "sha256").hexdigest()

        for headers in ({}, {"HTTP_X_HUB_TOKEN": proof}):
            with self.subTest(headers=headers):
                response = Client().post(
                    reverse("workspaces:credentials"),
                    data={"workspace": self.WORKSPACE.slug},
                    HTTP_AUTHORIZATION=f"Bearer {token}",
                    **headers,
                )
                self.assertEqual(403, response.status_code)

        event = SecurityEvent.objects.filter(
            type=SecurityEventType.CREDENTIALS_REFUSED
        ).first()
        self.assertEqual(403, event.details["status"])

    def test_workspace_credentials_401_when_two_factor_pending(self):
        self.USER_JULIA.emaildevice_set.create(name="default", user=self.USER_JULIA)
        client = Client()
        client.force_login(self.USER_JULIA)

        response = client.post(
            reverse("workspaces:credentials"),
            data={"workspace": self.WORKSPACE.slug},
        )

        self.assertEqual(response.status_code, 401)

    def test_workspace_credentials_200_when_two_factor_verified(self):
        device = self.USER_JULIA.emaildevice_set.create(
            name="default", user=self.USER_JULIA
        )
        client = Client()
        client.force_login(self.USER_JULIA)
        session = client.session
        session[DEVICE_ID_SESSION_KEY] = device.persistent_id
        session.save()

        response = client.post(
            reverse("workspaces:credentials"),
            data={"workspace": self.WORKSPACE.slug},
        )

        self.assertEqual(response.status_code, 200)

    def test_workspace_credentials_404_when_workspace_is_archived(self):
        self.WORKSPACE.archived = True
        self.WORKSPACE.save()

        self.client.force_login(self.USER_JULIA)
        response = self.client.post(
            reverse("workspaces:credentials"),
            data={"workspace": self.WORKSPACE.slug},
        )
        self.assertEqual(response.status_code, 404)

    def test_pipeline_invalid_credentials_404(
        self,
    ):
        run = self.PIPELINE.run(
            self.USER_JULIA, self.PIPELINE.last_version, PipelineRunTrigger.MANUAL, {}
        )
        response = self.client.post(
            reverse("workspaces:credentials"),
            data={"workspace": self.WORKSPACE.slug},
            **{
                "HTTP_Authorization": f"Bearer {Signer().sign_object(run.access_token + 'invalid')}"
            },
        )

        self.assertEqual(response.status_code, 404)

    def request_pipeline_credentials(self, run):
        return self.client.post(
            reverse("workspaces:credentials"),
            data={"workspace": self.WORKSPACE.slug},
            **{
                "HTTP_Authorization": f"Bearer {Signer().sign_object(run.access_token)}"
            },
        )

    def test_credentials_fetched_by_a_session_are_recorded(self):
        self.client.force_login(self.USER_JULIA)
        self.client.post(
            reverse("workspaces:credentials"),
            data={"workspace": self.WORKSPACE.slug},
        )

        event = SecurityEvent.objects.get(type=SecurityEventType.CREDENTIALS_FETCHED)
        self.assertEqual(
            (event.actor_id, event.details["workspace_slug"]),
            (self.USER_JULIA.id, self.WORKSPACE.slug),
        )

    def test_credentials_fetched_by_a_running_pipeline_are_not_recorded(self):
        run = self.PIPELINE.run(
            self.USER_JULIA, self.PIPELINE.last_version, PipelineRunTrigger.MANUAL, {}
        )
        run.state = PipelineRunState.RUNNING
        run.save()

        self.assertEqual(self.request_pipeline_credentials(run).status_code, 200)
        self.assertFalse(
            SecurityEvent.objects.filter(type__startswith="CREDENTIALS_").exists()
        )

    def test_credentials_refused_to_a_finished_pipeline_are_recorded(self):
        run = self.PIPELINE.run(
            self.USER_JULIA, self.PIPELINE.last_version, PipelineRunTrigger.MANUAL, {}
        )
        run.state = PipelineRunState.SUCCESS
        run.save()

        self.request_pipeline_credentials(run)

        event = SecurityEvent.objects.get(type=SecurityEventType.CREDENTIALS_REFUSED)
        self.assertEqual(event.details["status"], 404)

    def test_pipeline_credentials_only_for_running_runs(self):
        """A run token must stop granting workspace secrets once the run is over."""
        run = self.PIPELINE.run(
            self.USER_JULIA, self.PIPELINE.last_version, PipelineRunTrigger.MANUAL, {}
        )
        run.state = PipelineRunState.RUNNING
        run.save()
        self.assertEqual(self.request_pipeline_credentials(run).status_code, 200)

        for state in [
            PipelineRunState.QUEUED,
            PipelineRunState.TERMINATING,
            PipelineRunState.SUCCESS,
            PipelineRunState.FAILED,
            PipelineRunState.STOPPED,
            PipelineRunState.SKIPPED,
        ]:
            with self.subTest(state=state):
                run.state = state
                run.save()
                self.assertEqual(
                    self.request_pipeline_credentials(run).status_code, 404
                )

    def test_pipeline_credentials_404_when_workspace_is_archived(self):
        run = self.PIPELINE.run(
            self.USER_JULIA, self.PIPELINE.last_version, PipelineRunTrigger.MANUAL, {}
        )
        run.state = PipelineRunState.RUNNING
        run.save()
        self.WORKSPACE.archived = True
        self.WORKSPACE.save()

        self.assertEqual(self.request_pipeline_credentials(run).status_code, 404)

    def test_pipeline_credentials_200(self):
        run = self.PIPELINE.run(
            self.USER_JULIA, self.PIPELINE.last_version, PipelineRunTrigger.MANUAL, {}
        )
        run.state = PipelineRunState.RUNNING
        run.save()

        token = Signer().sign_object(run.access_token)

        response = self.client.post(
            reverse("workspaces:credentials"),
            data={"workspace": self.WORKSPACE.slug},
            **{"HTTP_Authorization": f"Bearer {token}"},
        )

        db_credentials = get_db_server_credentials()

        response_data = response.json()
        self.assertEqual(response.status_code, 200)
        self.maxDiff = None

        # Expected URL should include application_name with pipeline name and run ID
        expected_db_url = (
            f"{self.WORKSPACE.db_url}"
            f"?application_name={quote(f'{self.WORKSPACE.slug} - {self.PIPELINE.name} (run {run.id})')}"
        )

        self.assertEqual(
            response_data["env"],
            {
                "WORKSPACE_BUCKET_NAME": self.WORKSPACE.bucket_name,
                "WORKSPACE_DATABASE_DB_NAME": self.WORKSPACE.db_name,
                "WORKSPACE_DATABASE_HOST": self.WORKSPACE.db_host,
                "WORKSPACE_DATABASE_PORT": db_credentials["port"],
                "WORKSPACE_DATABASE_USERNAME": self.WORKSPACE.db_name,
                "WORKSPACE_DATABASE_PASSWORD": self.WORKSPACE.db_password,
                "WORKSPACE_DATABASE_URL": expected_db_url,
                "WORKSPACE_STORAGE_ENGINE": "dummy",
                "HEXA_TOKEN": token,
            },
        )
        self.assertEqual(
            response_data["notebooks_server_hash"],
            str(run.id),
        )

    def create_org_admin_workspace(self):
        org = Organization.objects.create(name="Test Org")
        org_admin = User.objects.create_user("admin@org.com", "password")
        OrganizationMembership.objects.create(
            organization=org,
            user=org_admin,
            role=OrganizationMembershipRole.ADMIN,
        )
        workspace = create_workspace(
            self.USER_JULIA,
            name="Test Workspace",
            description="Test workspace for org admin",
            organization=org,
        )
        return org_admin, workspace

    def test_org_admin_credentials_without_membership(self):
        """An org admin gets an identity token instead of being made a member"""
        org_admin, workspace = self.create_org_admin_workspace()

        self.client.force_login(org_admin)
        response = self.client.post(
            reverse("workspaces:credentials"),
            data={"workspace": workspace.slug},
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            WorkspaceMembership.objects.filter(
                workspace=workspace, user=org_admin
            ).exists()
        )

        response_data = response.json()
        self.assertEqual(
            response_data["notebooks_server_hash"],
            build_notebooks_server_hash(workspace.id, org_admin.id),
        )
        token = WorkspaceToken.authenticate(response_data["env"]["HEXA_TOKEN"])
        self.assertIsInstance(token, IdentityToken)
        self.assertEqual((token.user, token.workspace), (org_admin, workspace))

    def test_org_admin_server_hash_matches_membership(self):
        """The server hash of an org admin is the one their membership would carry"""
        org_admin, workspace = self.create_org_admin_workspace()

        self.client.force_login(org_admin)
        response = self.client.post(
            reverse("workspaces:credentials"),
            data={"workspace": workspace.slug},
        )

        membership = WorkspaceMembership.objects.create(
            workspace=workspace, user=org_admin, role=WorkspaceMembershipRole.ADMIN
        )
        self.assertEqual(
            response.json()["notebooks_server_hash"],
            membership.notebooks_server_hash,
        )

    def test_member_credentials_reuse_membership_token(self):
        self.client.force_login(self.USER_JULIA)
        response = self.client.post(
            reverse("workspaces:credentials"),
            data={"workspace": self.WORKSPACE.slug},
        )

        token = WorkspaceToken.authenticate(response.json()["env"]["HEXA_TOKEN"])
        self.assertIsInstance(token, MembershipToken)
        self.assertEqual(
            token.membership.access_token,
            self.WORKSPACE_MEMBERSHIP_JULIA.access_token,
        )
