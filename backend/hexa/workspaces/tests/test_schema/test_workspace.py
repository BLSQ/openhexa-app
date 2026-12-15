import base64
import html
import uuid
from unittest import mock
from unittest.mock import ANY, patch
from urllib.parse import urlencode

from django.conf import settings
from django.core import mail
from django.core.signing import Signer
from django.db import connection
from django.test import override_settings
from django.test.utils import CaptureQueriesContext

from hexa.core.test import GraphQLTestCase
from hexa.databases.utils import TableNotFound
from hexa.notebooks.models import NotebookSession
from hexa.security_events.models import SecurityEvent, SecurityEventType
from hexa.user_management.models import (
    AiSettings,
    Feature,
    FeatureFlag,
    Organization,
    OrganizationMembership,
    OrganizationMembershipRole,
    User,
)
from hexa.workspaces.authentication import NotebookToken
from hexa.workspaces.models import (
    Workspace,
    WorkspaceInvitation,
    WorkspaceInvitationStatus,
    WorkspaceMembership,
    WorkspaceMembershipRole,
)
from hexa.workspaces.tests.testutils import create_workspace


class WorkspaceTest(GraphQLTestCase):
    USER_SABRINA = None
    USER_REBECCA = None
    USER_JULIA = None
    USER_WORKSPACE_ADMIN = None
    USER_EXTERNAL = None
    USER_WORKSPACE_ADMIN_ONLY = None
    USER_WORKSPACE_EDITOR_ONLY = None
    WORKSPACE = None

    @classmethod
    def setUpTestData(cls):
        cls.USER_SABRINA = User.objects.create_user(
            "sabrina@bluesquarehub.com",
            "standardpassword",
        )

        cls.USER_REBECCA = User.objects.create_user(
            "rebecca@bluesquarehub.com",
            "standardpassword",
        )
        cls.USER_PENDING = User.objects.create_user(
            "pending@bluesquarehub.com",
            "standardpassword",
        )
        cls.USER_JULIA = User.objects.create_user(
            "julia@bluesquarehub.com", "juliaspassword"
        )
        cls.USER_JOE = User.objects.create_user("joe@bluesquarehub.com", "joepassword")
        cls.USER_WORKSPACE_ADMIN_ONLY = User.objects.create_user(
            "workspaceadminonly@bluesquarehub.com", "password"
        )
        cls.USER_WORKSPACE_EDITOR_ONLY = User.objects.create_user(
            "workspaceeditoronly@bluesquarehub.com", "password"
        )

        FeatureFlag.objects.create(
            feature=Feature.objects.create(code="workspaces.prevent_create"),
            user=cls.USER_SABRINA,
        )

        cls.USER_WORKSPACE_ADMIN = User.objects.create_user(
            "workspaceroot@bluesquarehub.com",
            "workspace",
        )
        cls.USER_EXTERNAL = "user@external.com"

        cls.ORGANIZATION = Organization.objects.create(
            name="Test Organization",
        )
        cls.ORGANIZATION_2 = Organization.objects.create(
            name="Second Organization",
            short_name="org2",
        )
        OrganizationMembership.objects.create(
            organization=cls.ORGANIZATION,
            user=cls.USER_REBECCA,
            role=OrganizationMembershipRole.MEMBER,
        )
        OrganizationMembership.objects.create(
            organization=cls.ORGANIZATION,
            user=cls.USER_WORKSPACE_ADMIN,
            role=OrganizationMembershipRole.ADMIN,
        )
        OrganizationMembership.objects.create(
            organization=cls.ORGANIZATION,
            user=cls.USER_JULIA,
            role=OrganizationMembershipRole.ADMIN,
        )
        OrganizationMembership.objects.create(
            organization=cls.ORGANIZATION,
            user=cls.USER_JOE,
            role=OrganizationMembershipRole.ADMIN,
        )
        OrganizationMembership.objects.create(
            organization=cls.ORGANIZATION,
            user=cls.USER_WORKSPACE_ADMIN_ONLY,
            role=OrganizationMembershipRole.MEMBER,
        )
        OrganizationMembership.objects.create(
            organization=cls.ORGANIZATION_2,
            user=cls.USER_WORKSPACE_ADMIN_ONLY,
            role=OrganizationMembershipRole.MEMBER,
        )
        OrganizationMembership.objects.create(
            organization=cls.ORGANIZATION,
            user=cls.USER_WORKSPACE_EDITOR_ONLY,
            role=OrganizationMembershipRole.MEMBER,
        )
        OrganizationMembership.objects.create(
            organization=cls.ORGANIZATION_2,
            user=cls.USER_JULIA,
            role=OrganizationMembershipRole.ADMIN,
        )

        cls.WORKSPACE = create_workspace(
            cls.USER_JULIA,
            name="Senegal Workspace",
            description="This is a workspace for Senegal",
            countries=[{"code": "AL"}],
            organization=cls.ORGANIZATION,
        )
        cls.WORKSPACE_2 = create_workspace(
            cls.USER_JULIA,
            name="Burundi Workspace",
            description="This is a workspace for Burundi",
            countries=[{"code": "AD"}],
            organization=cls.ORGANIZATION_2,
        )

        cls.WORKSPACE_MEMBERSHIP = WorkspaceMembership.objects.create(
            user=cls.USER_REBECCA,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.VIEWER,
        )

        cls.WORKSPACE_MEMBERSHIP_2 = WorkspaceMembership.objects.create(
            user=cls.USER_WORKSPACE_ADMIN,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.ADMIN,
        )

        cls.WORKSPACE_MEMBERSHIP_ADMIN_ONLY = WorkspaceMembership.objects.create(
            user=cls.USER_WORKSPACE_ADMIN_ONLY,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.ADMIN,
        )

        cls.WORKSPACE_MEMBERSHIP_EDITOR_ONLY = WorkspaceMembership.objects.create(
            user=cls.USER_WORKSPACE_EDITOR_ONLY,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.EDITOR,
        )

        cls.INVITATION_FOO = WorkspaceInvitation.objects.create(
            invited_by=cls.USER_WORKSPACE_ADMIN,
            workspace=cls.WORKSPACE,
            email=cls.USER_EXTERNAL,
            role=WorkspaceMembershipRole.VIEWER,
            status=WorkspaceInvitationStatus.PENDING,
        )
        cls.INVITATION_BAR = WorkspaceInvitation.objects.create(
            invited_by=cls.USER_WORKSPACE_ADMIN,
            workspace=cls.WORKSPACE,
            email=cls.USER_REBECCA.email,
            role=WorkspaceMembershipRole.VIEWER,
            status=WorkspaceInvitationStatus.ACCEPTED,
        )
        cls.INVITATION_PENDING = WorkspaceInvitation.objects.create(
            invited_by=cls.USER_WORKSPACE_ADMIN,
            workspace=cls.WORKSPACE,
            email=cls.USER_PENDING.email,
            role=WorkspaceMembershipRole.VIEWER,
            status=WorkspaceInvitationStatus.PENDING,
        )
        cls.INVITATION_BAZ = WorkspaceInvitation.objects.create(
            invited_by=cls.USER_WORKSPACE_ADMIN,
            workspace=cls.WORKSPACE_2,
            email=cls.USER_REBECCA.email,
            role=WorkspaceMembershipRole.VIEWER,
            status=WorkspaceInvitationStatus.ACCEPTED,
        )

    def setUp(self):
        super().setUp()
        # The createWorkspace mutation provisions a workspace database, and a
        # CREATE DATABASE is not rolled back with the test transaction. No test
        # here queries that database, so it never needs to exist.
        patcher = patch("hexa.workspaces.models.create_database")
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_create_workspace_denied(self):
        self.client.force_login(self.USER_SABRINA)
        r = self.run_query(
            """
            mutation createWorkspace($input:CreateWorkspaceInput!) {
                createWorkspace(input: $input) {
                    success
                    workspace {
                        name
                        description
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "name": "Cameroon workspace",
                    "description": "Description",
                    "organizationId": str(self.ORGANIZATION.id),
                }
            },
        )
        self.assertEqual(
            {"success": False, "errors": ["PERMISSION_DENIED"], "workspace": None},
            r["data"]["createWorkspace"],
        )

    def test_create_workspace(self):
        self.client.force_login(self.USER_JOE)
        r = self.run_query(
            """
            mutation createWorkspace($input:CreateWorkspaceInput!) {
                createWorkspace(input: $input) {
                    success
                    workspace {
                        name
                        description
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "name": "Cameroon workspace",
                    "description": "Description",
                    "organizationId": str(self.ORGANIZATION.id),
                }
            },
        )
        self.assertEqual(
            {
                "success": True,
                "workspace": {
                    "name": "Cameroon workspace",
                    "description": "Description",
                },
                "errors": [],
            },
            r["data"]["createWorkspace"],
        )

    @patch("hexa.workspaces.schema.mutations.track")
    def test_create_workspace_tracks_event(self, mock_track):
        self.client.force_login(self.USER_JOE)
        r = self.run_query(
            """
            mutation createWorkspace($input:CreateWorkspaceInput!) {
                createWorkspace(input: $input) {
                    success
                    workspace {
                        slug
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "name": "Tracked Workspace",
                    "description": "Description",
                    "organizationId": str(self.ORGANIZATION.id),
                }
            },
        )
        self.assertTrue(r["data"]["createWorkspace"]["success"])
        slug = r["data"]["createWorkspace"]["workspace"]["slug"]
        mock_track.assert_called_once_with(
            ANY,
            "workspaces.workspace_created",
            {
                "workspace": slug,
                "organization": self.ORGANIZATION.name,
                "load_sample_data": False,
            },
        )

        mock_track.reset_mock()
        with (
            patch("hexa.workspaces.models.load_database_sample_data"),
            patch("hexa.workspaces.models.load_bucket_sample_data"),
        ):
            r = self.run_query(
                """
                mutation createWorkspace($input:CreateWorkspaceInput!) {
                    createWorkspace(input: $input) {
                        success
                        workspace {
                            slug
                        }
                        errors
                    }
                }
                """,
                {
                    "input": {
                        "name": "Tracked Sample Workspace",
                        "description": "Description",
                        "loadSampleData": True,
                        "organizationId": str(self.ORGANIZATION.id),
                    }
                },
            )
        self.assertTrue(r["data"]["createWorkspace"]["success"])
        sample_slug = r["data"]["createWorkspace"]["workspace"]["slug"]
        mock_track.assert_called_once_with(
            ANY,
            "workspaces.workspace_created",
            {
                "workspace": sample_slug,
                "organization": self.ORGANIZATION.name,
                "load_sample_data": True,
            },
        )

    @patch("hexa.workspaces.schema.mutations.track")
    def test_create_workspace_denied_does_not_track(self, mock_track):
        self.client.force_login(self.USER_SABRINA)
        r = self.run_query(
            """
            mutation createWorkspace($input:CreateWorkspaceInput!) {
                createWorkspace(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "name": "Denied Workspace",
                    "description": "Description",
                    "organizationId": str(self.ORGANIZATION.id),
                }
            },
        )
        self.assertEqual(
            {"success": False, "errors": ["PERMISSION_DENIED"]},
            r["data"]["createWorkspace"],
        )
        mock_track.assert_not_called()

    def test_create_workspace_as_workspace_admin(self):
        """Test that a workspace admin (not org admin) can create workspaces"""
        self.client.force_login(self.USER_WORKSPACE_ADMIN_ONLY)
        r = self.run_query(
            """
            mutation createWorkspace($input:CreateWorkspaceInput!) {
                createWorkspace(input: $input) {
                    success
                    workspace {
                        name
                        description
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "name": "New Workspace by WS Admin",
                    "description": "Created by workspace admin",
                    "organizationId": str(self.ORGANIZATION.id),
                }
            },
        )
        self.assertEqual(
            {
                "success": True,
                "workspace": {
                    "name": "New Workspace by WS Admin",
                    "description": "Created by workspace admin",
                },
                "errors": [],
            },
            r["data"]["createWorkspace"],
        )

    def test_create_workspace_as_org_member(self):
        """Test that any organization member can create workspaces"""
        self.client.force_login(self.USER_WORKSPACE_EDITOR_ONLY)
        r = self.run_query(
            """
            mutation createWorkspace($input:CreateWorkspaceInput!) {
                createWorkspace(input: $input) {
                    success
                    workspace {
                        name
                        description
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "name": "New Workspace by Org Member",
                    "description": "Created by org member",
                    "organizationId": str(self.ORGANIZATION.id),
                }
            },
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "workspace": {
                    "name": "New Workspace by Org Member",
                    "description": "Created by org member",
                },
            },
            r["data"]["createWorkspace"],
        )

    def test_create_workspace_prevent_create(self):
        FeatureFlag.objects.create(
            feature=Feature.objects.create(code="workspaces.prevent_create"),
            user=self.USER_JOE,
        )
        self.client.force_login(self.USER_JOE)
        r = self.run_query(
            """
            mutation createWorkspace($input:CreateWorkspaceInput!) {
                createWorkspace(input: $input) {
                    success
                    workspace {
                        name
                        description
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "name": "Cameroon workspace",
                    "description": "Description",
                    "organizationId": str(self.ORGANIZATION.id),
                }
            },
        )
        self.assertEqual(
            {"success": False, "errors": ["PERMISSION_DENIED"], "workspace": None},
            r["data"]["createWorkspace"],
        )

    def test_create_workspace_without_organization(self):
        """OrganizationId is required by the schema, so omitting it is a
        GraphQL validation error, not a CreateWorkspaceError.
        """
        self.client.force_login(self.USER_JOE)
        r = self.run_query(
            """
            mutation createWorkspace($input:CreateWorkspaceInput!) {
                createWorkspace(input: $input) {
                    success
                    workspace {
                        name
                        description
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "name": "Cameroon workspace",
                    "description": "Description",
                }
            },
        )
        self.assertIsNone(r.get("data"))
        self.assertIn("errors", r)
        self.assertIn("organizationId", str(r["errors"]))

    def test_create_workspace_with_demo_data(self):
        with (
            patch(
                "hexa.workspaces.models.load_database_sample_data"
            ) as mocked_load_database_sample,
            patch(
                "hexa.workspaces.models.load_bucket_sample_data"
            ) as mocked_load_bucket_sample,
        ):
            self.client.force_login(self.USER_JULIA)
            r = self.run_query(
                """
            mutation createWorkspace($input:CreateWorkspaceInput!) {
                createWorkspace(input: $input) {
                    success
                    workspace {
                        name
                        description
                        createdBy {
                          email
                        }
                    }
                    errors
                }
            }
            """,
                {
                    "input": {
                        "name": "Cameroon workspace",
                        "description": "Description",
                        "loadSampleData": True,
                        "organizationId": str(self.ORGANIZATION.id),
                    }
                },
            )
            self.assertEqual(
                {
                    "success": True,
                    "errors": [],
                    "workspace": {
                        "name": "Cameroon workspace",
                        "description": "Description",
                        "createdBy": {"email": self.USER_JULIA.email},
                    },
                },
                r["data"]["createWorkspace"],
            )
            self.assertTrue(mocked_load_bucket_sample.called)
            self.assertTrue(mocked_load_database_sample.called)

    def test_create_workspace_without_demo_data(self):
        with (
            patch(
                "hexa.workspaces.models.load_database_sample_data"
            ) as mocked_load_database_sample,
            patch(
                "hexa.workspaces.models.load_bucket_sample_data"
            ) as mocked_load_bucket_sample,
        ):
            self.client.force_login(self.USER_JULIA)
            r = self.run_query(
                """
            mutation createWorkspace($input:CreateWorkspaceInput!) {
                createWorkspace(input: $input) {
                    success
                    workspace {
                        name
                        description
                        createdBy {
                          email
                        }
                    }
                    errors
                }
            }
            """,
                {
                    "input": {
                        "name": "Cameroon workspace",
                        "description": "Description",
                        "organizationId": str(self.ORGANIZATION.id),
                    }
                },
            )
            self.assertEqual(
                {
                    "success": True,
                    "errors": [],
                    "workspace": {
                        "name": "Cameroon workspace",
                        "description": "Description",
                        "createdBy": {"email": self.USER_JULIA.email},
                    },
                },
                r["data"]["createWorkspace"],
            )
            self.assertFalse(mocked_load_bucket_sample.called)
            self.assertFalse(mocked_load_database_sample.called)

    def test_create_workspace_with_country(self):
        self.client.force_login(self.USER_JULIA)
        r = self.run_query(
            """
        mutation createWorkspace($input:CreateWorkspaceInput!) {
            createWorkspace(input: $input) {
                success
                workspace {
                    name
                    description
                    countries {
                      code
                    }
                }

                errors
            }
        }
        """,
            {
                "input": {
                    "name": "Cameroon workspace",
                    "description": "Description",
                    "countries": [{"code": "AD"}],
                    "organizationId": str(self.ORGANIZATION.id),
                }
            },
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "workspace": {
                    "name": "Cameroon workspace",
                    "description": "Description",
                    "countries": [{"code": "AD"}],
                },
            },
            r["data"]["createWorkspace"],
        )

    def test_get_workspace_not_member(self):
        self.client.force_login(self.USER_SABRINA)
        r = self.run_query(
            """
            query workspace($slug: String!) {
                workspace(slug: $slug) {
                    name
                }
            }
            """,
            {"slug": self.WORKSPACE.slug},
        )
        self.assertIsNone(
            r["data"]["workspace"],
        )

    def test_get_workspace(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            query workspace($slug: String!) {
                workspace(slug: $slug) {
                    name
                }
            }
            """,
            {"slug": self.WORKSPACE.slug},
        )
        self.assertEqual(
            {"name": self.WORKSPACE.name},
            r["data"]["workspace"],
        )

    def test_get_workspaces(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            query workspaces($page:Int!, $perPage:Int!) {
                workspaces(page:$page, perPage:$perPage) {
                   totalItems
                   totalPages
                   items {
                        slug
                        name
                   }
                }
            }
            """,
            {"page": 1, "perPage": 1},
        )

        self.assertEqual(
            {
                "totalItems": 1,
                "totalPages": 1,
                "items": [{"slug": self.WORKSPACE.slug, "name": self.WORKSPACE.name}],
            },
            r["data"]["workspaces"],
        )

    def test_get_workspaces_in_organization(self):
        self.client.force_login(self.USER_REBECCA)
        r = self.run_query(
            """
            query workspaces($page:Int!, $perPage:Int!, $organizationId:UUID!) {
                workspaces(page:$page, perPage:$perPage, organizationId:$organizationId) {
                   totalItems
                   totalPages
                   items {
                        slug
                        name
                   }
                }
            }
            """,
            {
                "page": 1,
                "perPage": 1,
                "organizationId": str(self.ORGANIZATION.id),
            },
        )

        self.assertEqual(
            {
                "totalItems": 1,
                "totalPages": 1,
                "items": [{"slug": self.WORKSPACE.slug, "name": self.WORKSPACE.name}],
            },
            r["data"]["workspaces"],
        )

    def test_update_workspace_not_found(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            mutation updateWorkspace($input:UpdateWorkspaceInput!) {
                updateWorkspace(input: $input) {
                    success
                    workspace {
                        name
                        description
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "slug": "c02704ff-541f-4519-8619-34da7acc010b",
                    "name": "Cameroon workspace",
                    "description": "Description",
                }
            },
        )
        self.assertEqual(
            {"success": False, "errors": ["NOT_FOUND"], "workspace": None},
            r["data"]["updateWorkspace"],
        )

    def test_update_workspace(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            mutation updateWorkspace($input:UpdateWorkspaceInput!) {
                updateWorkspace(input: $input) {
                    success
                    workspace {
                        description
                        dockerImage
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "slug": self.WORKSPACE.slug,
                    "description": "This is a test for updating workspace description",
                    "dockerImage": "blsq/custom-image",
                }
            },
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "workspace": {
                    "description": "This is a test for updating workspace description",
                    "dockerImage": "blsq/custom-image",
                },
            },
            r["data"]["updateWorkspace"],
        )

    UPDATE_PUBLIC_FILES_MUTATION = """
        mutation updateWorkspace($input:UpdateWorkspaceInput!) {
            updateWorkspace(input: $input) {
                success
                workspace {
                    publicFiles { url }
                }
                errors
            }
        }
    """

    @override_settings(PUBLIC_FILES_ENABLED=True)
    def test_update_workspace_public_files_as_workspace_admin(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN_ONLY)
        r = self.run_query(
            self.UPDATE_PUBLIC_FILES_MUTATION,
            {"input": {"slug": self.WORKSPACE.slug, "publicFilesEnabled": True}},
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "workspace": {
                    "publicFiles": {
                        "url": f"{settings.BASE_URL}/files/{self.WORKSPACE.slug}/public/"
                    },
                },
            },
            r["data"]["updateWorkspace"],
        )
        self.WORKSPACE.refresh_from_db()
        self.assertTrue(self.WORKSPACE.public_files_enabled)

    @override_settings(PUBLIC_FILES_ENABLED=True)
    def test_update_workspace_public_files_as_editor_is_denied(self):
        self.client.force_login(self.USER_WORKSPACE_EDITOR_ONLY)
        r = self.run_query(
            self.UPDATE_PUBLIC_FILES_MUTATION,
            {
                "input": {
                    "slug": self.WORKSPACE.slug,
                    "name": "Renamed",
                    "publicFilesEnabled": True,
                }
            },
        )
        self.assertEqual(
            {"success": False, "errors": ["PERMISSION_DENIED"], "workspace": None},
            r["data"]["updateWorkspace"],
        )
        self.WORKSPACE.refresh_from_db()
        self.assertFalse(self.WORKSPACE.public_files_enabled)
        self.assertEqual(self.WORKSPACE.name, "Senegal Workspace")

    @override_settings(PUBLIC_FILES_ENABLED=True)
    def test_update_workspace_unchanged_public_files_as_editor(self):
        self.client.force_login(self.USER_WORKSPACE_EDITOR_ONLY)
        r = self.run_query(
            self.UPDATE_PUBLIC_FILES_MUTATION,
            {
                "input": {
                    "slug": self.WORKSPACE.slug,
                    "name": "Renamed",
                    "publicFilesEnabled": False,
                }
            },
        )
        self.assertTrue(r["data"]["updateWorkspace"]["success"])
        self.WORKSPACE.refresh_from_db()
        self.assertEqual(self.WORKSPACE.name, "Renamed")

    UPDATE_AI_MUTATION = """
        mutation updateWorkspace($input: UpdateWorkspaceInput!) {
            updateWorkspace(input: $input) {
                success
                errors
                workspace { aiEnabled permissions { manageAi } }
            }
        }
    """

    def test_update_workspace_ai_as_workspace_admin(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN_ONLY)
        r = self.run_query(
            self.UPDATE_AI_MUTATION,
            {"input": {"slug": self.WORKSPACE.slug, "aiEnabled": False}},
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "workspace": {"aiEnabled": False, "permissions": {"manageAi": True}},
            },
            r["data"]["updateWorkspace"],
        )
        self.WORKSPACE.refresh_from_db()
        self.assertFalse(self.WORKSPACE.ai_enabled)

    def test_update_workspace_ai_as_editor_is_denied(self):
        self.client.force_login(self.USER_WORKSPACE_EDITOR_ONLY)
        r = self.run_query(
            self.UPDATE_AI_MUTATION,
            {"input": {"slug": self.WORKSPACE.slug, "aiEnabled": False}},
        )
        self.assertEqual(
            {"success": False, "errors": ["PERMISSION_DENIED"], "workspace": None},
            r["data"]["updateWorkspace"],
        )
        self.WORKSPACE.refresh_from_db()
        self.assertTrue(self.WORKSPACE.ai_enabled)

    def test_update_workspace_unchanged_ai_as_editor(self):
        self.client.force_login(self.USER_WORKSPACE_EDITOR_ONLY)
        r = self.run_query(
            self.UPDATE_AI_MUTATION,
            {"input": {"slug": self.WORKSPACE.slug, "aiEnabled": True}},
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "workspace": {"aiEnabled": True, "permissions": {"manageAi": False}},
            },
            r["data"]["updateWorkspace"],
        )

    def test_ai_available_needs_the_organization_and_the_workspace(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN_ONLY)
        ai_settings = self.WORKSPACE.organization.ai_settings_safe
        ai_settings.provider = AiSettings.Provider.MANAGED
        for organization_enabled, workspace_enabled, available in [
            (True, True, True),
            (True, False, False),
            (False, True, False),
        ]:
            with self.subTest(
                organization_enabled=organization_enabled,
                workspace_enabled=workspace_enabled,
            ):
                ai_settings.enabled = organization_enabled
                ai_settings.save()
                self.WORKSPACE.ai_enabled = workspace_enabled
                self.WORKSPACE.save()
                r = self.run_query(
                    "query workspace($slug: String!) { workspace(slug: $slug) { aiAvailable } }",
                    {"slug": self.WORKSPACE.slug},
                )
                self.assertEqual({"aiAvailable": available}, r["data"]["workspace"])

    @patch("hexa.workspaces.schema.types.public_folder_exists", return_value=True)
    def test_public_files_fields(self, _):
        self.WORKSPACE.public_files_enabled = True
        self.WORKSPACE.save()
        query = """
            query workspace($slug: String!) {
                workspace(slug: $slug) {
                    publicFiles { url folderExists }
                    permissions { managePublicFiles }
                }
            }
        """
        for user, available, can_manage in [
            (self.USER_WORKSPACE_ADMIN_ONLY, True, True),
            (self.USER_WORKSPACE_EDITOR_ONLY, True, False),
            (self.USER_WORKSPACE_ADMIN_ONLY, False, False),
        ]:
            with (
                self.subTest(user=user.email, available=available),
                override_settings(PUBLIC_FILES_ENABLED=available),
            ):
                self.client.force_login(user)
                r = self.run_query(query, {"slug": self.WORKSPACE.slug})
                self.assertEqual(
                    {
                        "publicFiles": (
                            {
                                "url": f"{settings.BASE_URL}/files/{self.WORKSPACE.slug}/public/",
                                "folderExists": True,
                            }
                            if available
                            else None
                        ),
                        "permissions": {"managePublicFiles": can_manage},
                    },
                    r["data"]["workspace"],
                )

    @override_settings(PUBLIC_FILES_ENABLED=True)
    @patch("hexa.workspaces.schema.types.public_folder_exists", return_value=False)
    def test_public_files_url_is_null_while_disabled(self, _):
        self.client.force_login(self.USER_WORKSPACE_ADMIN_ONLY)
        r = self.run_query(
            """
            query workspace($slug: String!) {
                workspace(slug: $slug) { publicFiles { url folderExists } }
            }
            """,
            {"slug": self.WORKSPACE.slug},
        )
        self.assertEqual(
            {"url": None, "folderExists": False},
            r["data"]["workspace"]["publicFiles"],
        )

    @override_settings(PUBLIC_FILES_ENABLED=False)
    def test_update_workspace_public_files_refused_when_instance_flag_is_off(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN_ONLY)
        r = self.run_query(
            self.UPDATE_PUBLIC_FILES_MUTATION,
            {"input": {"slug": self.WORKSPACE.slug, "publicFilesEnabled": True}},
        )
        self.assertEqual(
            {"success": False, "errors": ["PERMISSION_DENIED"], "workspace": None},
            r["data"]["updateWorkspace"],
        )
        self.WORKSPACE.refresh_from_db()
        self.assertFalse(self.WORKSPACE.public_files_enabled)

    def test_delete_workspace_not_found(self):
        self.client.force_login(self.USER_SABRINA)
        r = self.run_query(
            """
            mutation deleteWorkspace($input: DeleteWorkspaceInput!) {
                deleteWorkspace(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "slug": self.WORKSPACE.slug,
                }
            },
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["NOT_FOUND"],
            },
            r["data"]["deleteWorkspace"],
        )

    def test_delete_workspace(self):
        previous_db_password = self.WORKSPACE.db_password
        previous_db_ro_password = self.WORKSPACE.db_ro_password

        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        with patch("hexa.workspaces.models.update_database_password") as mock_update:
            r = self.run_query(
                """
                mutation deleteWorkspace($input: DeleteWorkspaceInput!) {
                    deleteWorkspace(input: $input) {
                        success
                        errors
                    }
                }
                """,
                {
                    "input": {
                        "slug": self.WORKSPACE.slug,
                    }
                },
            )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
            },
            r["data"]["deleteWorkspace"],
        )
        self.assertEqual(
            [
                mock.call(self.WORKSPACE.db_name, mock.ANY),
                mock.call(self.WORKSPACE.db_ro_username, mock.ANY),
            ],
            mock_update.call_args_list,
        )
        self.assertNotEqual(previous_db_password, mock_update.call_args_list[0][0][1])
        self.assertNotEqual(
            previous_db_ro_password, mock_update.call_args_list[1][0][1]
        )
        self.assertFalse(Workspace.objects.filter(id=self.WORKSPACE.id).exists())

    def test_archive_workspace_not_found(self):
        self.client.force_login(self.USER_SABRINA)
        r = self.run_query(
            """
            mutation archiveWorkspace($input: ArchiveWorkspaceInput!) {
                archiveWorkspace(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "slug": self.WORKSPACE.slug,
                }
            },
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["NOT_FOUND"],
            },
            r["data"]["archiveWorkspace"],
        )

    def test_archive_workspace(self):
        previous_db_password = self.WORKSPACE.db_password
        previous_db_ro_password = self.WORKSPACE.db_ro_password

        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        with patch("hexa.workspaces.models.update_database_password") as mock_update:
            r = self.run_query(
                """
                mutation archiveWorkspace($input: ArchiveWorkspaceInput!) {
                    archiveWorkspace(input: $input) {
                        success
                        errors
                    }
                }
                """,
                {
                    "input": {
                        "slug": self.WORKSPACE.slug,
                    }
                },
            )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
            },
            r["data"]["archiveWorkspace"],
        )
        self.assertEqual(
            [
                mock.call(self.WORKSPACE.db_name, mock.ANY),
                mock.call(self.WORKSPACE.db_ro_username, mock.ANY),
            ],
            mock_update.call_args_list,
        )

        self.WORKSPACE.refresh_from_db()
        self.assertTrue(self.WORKSPACE.archived)
        self.assertNotEqual(previous_db_password, self.WORKSPACE.db_password)
        self.assertNotEqual(previous_db_ro_password, self.WORKSPACE.db_ro_password)

    def test_add_workspace_member(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            mutation inviteWorkspaceMember($input: InviteWorkspaceMemberInput!) {
                inviteWorkspaceMember(input: $input) {
                    success
                    errors
                    workspaceMembership {
                        role
                        user {
                          email
                        }
                    }
                }
            }

            """,
            {
                "input": {
                    "workspaceSlug": self.WORKSPACE.slug,
                    "userEmail": self.USER_SABRINA.email,
                    "role": WorkspaceMembershipRole.EDITOR,
                }
            },
        )
        self.assertEqual(
            {"success": True, "errors": [], "workspaceMembership": None},
            r["data"]["inviteWorkspaceMember"],
        )

        self.assertEqual(1, len(mail.outbox))
        self.assertEqual(
            f"You've been added to the workspace {self.WORKSPACE.name} on OpenHEXA",
            mail.outbox[0].subject,
        )
        self.assertTrue(
            f"{settings.NEW_FRONTEND_DOMAIN}/workspaces/{self.WORKSPACE.slug}"
            in mail.outbox[0].body
        )
        self.assertIn(self.WORKSPACE, self.USER_SABRINA.workspace_set.all())

    @override_settings(SIGNUP_BLOCKED_EMAIL_DOMAINS={"blocked.com"})
    def test_invite_workspace_member_blocked_domain(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            mutation inviteWorkspaceMember($input: InviteWorkspaceMemberInput!) {
                inviteWorkspaceMember(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "workspaceSlug": self.WORKSPACE.slug,
                    "userEmail": "someone@blocked.com",
                    "role": WorkspaceMembershipRole.EDITOR,
                }
            },
        )
        self.assertEqual(
            {"success": False, "errors": ["EMAIL_DOMAIN_NOT_ALLOWED"]},
            r["data"]["inviteWorkspaceMember"],
        )
        self.assertFalse(
            WorkspaceInvitation.objects.filter(email="someone@blocked.com").exists()
        )
        self.assertEqual(0, len(mail.outbox))

    def test_invite_workspace_member_workspace_not_found(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            mutation inviteWorkspaceMember($input: InviteWorkspaceMemberInput!) {
                inviteWorkspaceMember(input: $input) {
                    success
                    errors
                    workspaceMembership {
                        id
                        user {
                          email
                        }
                    }
                }
            }

            """,
            {
                "input": {
                    "workspaceSlug": str(uuid.uuid4()),
                    "userEmail": "root@openhexa.com",
                    "role": WorkspaceMembershipRole.EDITOR,
                }
            },
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["WORKSPACE_NOT_FOUND"],
                "workspaceMembership": None,
            },
            r["data"]["inviteWorkspaceMember"],
        )

    def test_invite_workspace_member_workspace_already_exist(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            mutation inviteWorkspaceMember($input: InviteWorkspaceMemberInput!) {
                inviteWorkspaceMember(input: $input) {
                    success
                    errors
                }
            }

            """,
            {
                "input": {
                    "workspaceSlug": self.WORKSPACE.slug,
                    "userEmail": "rebecca@bluesquarehub.com",
                    "role": WorkspaceMembershipRole.EDITOR,
                }
            },
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["ALREADY_EXISTS"],
            },
            r["data"]["inviteWorkspaceMember"],
        )

    def test_invite_workspace_member_existing_user_by_viewer(self):
        self.client.force_login(self.USER_REBECCA)
        r = self.run_query(
            """
            mutation inviteWorkspaceMember($input: InviteWorkspaceMemberInput!) {
                inviteWorkspaceMember(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "workspaceSlug": self.WORKSPACE.slug,
                    "userEmail": self.USER_SABRINA.email,
                    "role": WorkspaceMembershipRole.ADMIN,
                }
            },
        )
        self.assertEqual(
            {"success": False, "errors": ["PERMISSION_DENIED"]},
            r["data"]["inviteWorkspaceMember"],
        )
        self.assertFalse(
            WorkspaceMembership.objects.filter(
                user=self.USER_SABRINA, workspace=self.WORKSPACE
            ).exists()
        )
        self.assertEqual(len(mail.outbox), 0)

    def test_invite_workspace_member_existing_member_by_viewer(self):
        self.client.force_login(self.USER_REBECCA)
        r = self.run_query(
            """
            mutation inviteWorkspaceMember($input: InviteWorkspaceMemberInput!) {
                inviteWorkspaceMember(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "workspaceSlug": self.WORKSPACE.slug,
                    "userEmail": self.USER_WORKSPACE_ADMIN.email,
                    "role": WorkspaceMembershipRole.VIEWER,
                }
            },
        )
        self.assertEqual(
            {"success": False, "errors": ["PERMISSION_DENIED"]},
            r["data"]["inviteWorkspaceMember"],
        )

    def test_get_workspace_members(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            query workspaceBySlug($slug: String!) {
                workspace(slug: $slug) {
                    members {
                        items {
                            user {
                                id
                            }
                        }
                    }
                }
            }
            """,
            {"slug": self.WORKSPACE.slug},
        )

        self.assertEqual(
            {
                "items": [
                    {"user": {"id": str(self.USER_WORKSPACE_EDITOR_ONLY.id)}},
                    {"user": {"id": str(self.USER_WORKSPACE_ADMIN_ONLY.id)}},
                    {"user": {"id": str(self.USER_WORKSPACE_ADMIN.id)}},
                    {"user": {"id": str(self.USER_REBECCA.id)}},
                    {"user": {"id": str(self.USER_JULIA.id)}},
                ],
            },
            r["data"]["workspace"]["members"],
        )

    def test_delete_workspace_member_not_found(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            mutation deleteWorkspaceMember($input: DeleteWorkspaceMemberInput!) {
                deleteWorkspaceMember(input: $input) {
                    success
                    errors
                }
            }

            """,
            {
                "input": {
                    "membershipId": str(uuid.uuid4()),
                }
            },
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["MEMBERSHIP_NOT_FOUND"],
            },
            r["data"]["deleteWorkspaceMember"],
        )

    def test_delete_workspace_member_permission_denied(self):
        self.client.force_login(self.USER_REBECCA)
        r = self.run_query(
            """
            mutation deleteWorkspaceMember($input: DeleteWorkspaceMemberInput!) {
                deleteWorkspaceMember(input: $input) {
                    success
                    errors
                }
            }

            """,
            {
                "input": {
                    "membershipId": str(self.WORKSPACE_MEMBERSHIP.id),
                }
            },
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["PERMISSION_DENIED"],
            },
            r["data"]["deleteWorkspaceMember"],
        )

    def test_delete_workspace_member(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            mutation deleteWorkspaceMember($input: DeleteWorkspaceMemberInput!) {
                deleteWorkspaceMember(input: $input) {
                    success
                    errors
                }
            }

            """,
            {
                "input": {
                    "membershipId": str(self.WORKSPACE_MEMBERSHIP.id),
                }
            },
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
            },
            r["data"]["deleteWorkspaceMember"],
        )

    def test_update_workspace_member_role_membership_not_found(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            mutation updateWorkspaceMember($input: UpdateWorkspaceMemberInput!) {
                updateWorkspaceMember(input: $input) {
                    success
                    errors
                    workspaceMembership {
                        id
                        role
                    }
                }
            }

            """,
            {
                "input": {
                    "membershipId": str(uuid.uuid4()),
                    "role": WorkspaceMembershipRole.EDITOR,
                }
            },
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["MEMBERSHIP_NOT_FOUND"],
                "workspaceMembership": None,
            },
            r["data"]["updateWorkspaceMember"],
        )

    def test_update_workspace_member_role_permission_denied(self):
        self.client.force_login(self.USER_REBECCA)
        r = self.run_query(
            """
            mutation updateWorkspaceMember($input: UpdateWorkspaceMemberInput!) {
                updateWorkspaceMember(input: $input) {
                    success
                    errors
                    workspaceMembership {
                        id
                        role
                    }
                }
            }

            """,
            {
                "input": {
                    "membershipId": str(self.WORKSPACE_MEMBERSHIP.id),
                    "role": WorkspaceMembershipRole.EDITOR,
                }
            },
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["PERMISSION_DENIED"],
                "workspaceMembership": None,
            },
            r["data"]["updateWorkspaceMember"],
        )

    def test_update_workspace_member_role(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            mutation updateWorkspaceMember($input: UpdateWorkspaceMemberInput!) {
                updateWorkspaceMember(input: $input) {
                    success
                    errors
                    workspaceMembership {
                        id
                        role
                    }
                }
            }

            """,
            {
                "input": {
                    "membershipId": str(self.WORKSPACE_MEMBERSHIP.id),
                    "role": WorkspaceMembershipRole.EDITOR,
                }
            },
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "workspaceMembership": {
                    "id": str(self.WORKSPACE_MEMBERSHIP.id),
                    "role": WorkspaceMembershipRole.EDITOR,
                },
            },
            r["data"]["updateWorkspaceMember"],
        )

    def test_generate_workspace_token_non_authorized(self):
        # Test with a non authorized user
        self.client.force_login(self.USER_REBECCA)
        r = self.run_query(
            """
        mutation generateWorkspaceToken($input: GenerateWorkspaceTokenInput!) {
            generateWorkspaceToken(input: $input) {
                success
                errors
                token
            }
        }
        """,
            {
                "input": {
                    "slug": self.WORKSPACE_2.slug,
                }
            },
        )
        self.assertEqual(
            {"success": False, "errors": ["WORKSPACE_NOT_FOUND"], "token": None},
            r["data"]["generateWorkspaceToken"],
        )

        self.client.force_login(self.USER_JULIA)
        r = self.run_query(
            """
        mutation generateWorkspaceToken($input: GenerateWorkspaceTokenInput!) {
            generateWorkspaceToken(input: $input) {
                success
                errors
                token
            }
        }
        """,
            {
                "input": {
                    "slug": self.WORKSPACE_2.slug,
                }
            },
        )

        token = WorkspaceMembership.objects.get(
            user=self.USER_JULIA, workspace=self.WORKSPACE_2
        ).access_token
        access_token = Signer().sign_object(str(token))
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "token": access_token,
            },
            r["data"]["generateWorkspaceToken"],
        )

    GENERATE_TOKEN_MUTATION = """
    mutation generateWorkspaceToken($input: GenerateWorkspaceTokenInput!) {
        generateWorkspaceToken(input: $input) {
            success
            errors
            token
        }
    }
    """

    def test_generate_workspace_token_is_recorded(self):
        self.client.force_login(self.USER_JULIA)
        self.run_query(
            self.GENERATE_TOKEN_MUTATION, {"input": {"slug": self.WORKSPACE_2.slug}}
        )

        event = SecurityEvent.objects.get(type=SecurityEventType.WORKSPACE_TOKEN_ISSUED)
        self.assertEqual(
            (event.actor_id, event.workspace_id, event.details["token_type"]),
            (self.USER_JULIA.id, self.WORKSPACE_2.id, "membership"),
        )

    def test_generate_workspace_token_org_admin_without_membership(self):
        self.assertFalse(
            WorkspaceMembership.objects.filter(
                user=self.USER_JOE, workspace=self.WORKSPACE
            ).exists()
        )

        self.client.force_login(self.USER_JOE)
        r = self.run_query(
            self.GENERATE_TOKEN_MUTATION, {"input": {"slug": self.WORKSPACE.slug}}
        )
        result = r["data"]["generateWorkspaceToken"]
        self.assertTrue(result["success"])
        self.assertEqual([], result["errors"])
        self.assertIsNotNone(result["token"])

        self.assertFalse(
            WorkspaceMembership.objects.filter(
                user=self.USER_JOE, workspace=self.WORKSPACE
            ).exists()
        )
        self.assertEqual(
            Signer().unsign_object(result["token"]),
            {
                "type": "identity",
                "workspace_id": str(self.WORKSPACE.id),
                "user_id": str(self.USER_JOE.id),
                "issued_at": ANY,
            },
        )

        self.client.logout()
        r = self.run_query(
            "query { me { user { id } } }",
            headers={"HTTP_AUTHORIZATION": f"Bearer {result['token']}"},
        )
        self.assertEqual(str(self.USER_JOE.id), r["data"]["me"]["user"]["id"])

    def test_generate_workspace_token_superuser_without_membership(self):
        superuser = User.objects.create_superuser(
            "super@bluesquarehub.com", "superpassword"
        )
        self.client.force_login(superuser)
        r = self.run_query(
            self.GENERATE_TOKEN_MUTATION, {"input": {"slug": self.WORKSPACE.slug}}
        )
        result = r["data"]["generateWorkspaceToken"]
        self.assertTrue(result["success"])
        self.assertIsNotNone(result["token"])
        self.assertFalse(
            WorkspaceMembership.objects.filter(
                user=superuser, workspace=self.WORKSPACE
            ).exists()
        )

    def test_generate_workspace_token_no_access(self):
        self.client.force_login(self.USER_REBECCA)
        r = self.run_query(
            self.GENERATE_TOKEN_MUTATION, {"input": {"slug": self.WORKSPACE_2.slug}}
        )
        self.assertEqual(
            {"success": False, "errors": ["WORKSPACE_NOT_FOUND"], "token": None},
            r["data"]["generateWorkspaceToken"],
        )

    def test_generate_workspace_token_viewer_denied(self):
        self.client.force_login(self.USER_REBECCA)
        r = self.run_query(
            self.GENERATE_TOKEN_MUTATION, {"input": {"slug": self.WORKSPACE.slug}}
        )
        self.assertEqual(
            {"success": False, "errors": ["PERMISSION_DENIED"], "token": None},
            r["data"]["generateWorkspaceToken"],
        )

    def test_generate_workspace_token_denied_to_notebooks(self):
        session = NotebookSession.objects.start(
            user=self.USER_JULIA, workspace=self.WORKSPACE_2
        )
        token = NotebookToken(session).sign()

        r = self.run_query(
            self.GENERATE_TOKEN_MUTATION,
            {"input": {"slug": self.WORKSPACE_2.slug}},
            headers={"HTTP_AUTHORIZATION": f"Bearer {token}"},
        )

        self.assertEqual(
            {"success": False, "errors": ["PERMISSION_DENIED"], "token": None},
            r["data"]["generateWorkspaceToken"],
        )

    def test_workspace_generate_token_permission(self):
        query = """
        query workspace($slug: String!) {
            workspace(slug: $slug) {
                currentMembership {
                    role
                }
                permissions {
                    generateToken
                }
            }
        }
        """
        for user, expected_role, expected_permission in [
            (self.USER_WORKSPACE_ADMIN, WorkspaceMembershipRole.ADMIN, True),
            (self.USER_WORKSPACE_EDITOR_ONLY, WorkspaceMembershipRole.EDITOR, True),
            (self.USER_REBECCA, WorkspaceMembershipRole.VIEWER, False),
        ]:
            with self.subTest(user=user.email):
                self.client.force_login(user)
                r = self.run_query(query, {"slug": self.WORKSPACE.slug})
                self.assertEqual(
                    {
                        "currentMembership": {"role": expected_role},
                        "permissions": {"generateToken": expected_permission},
                    },
                    r["data"]["workspace"],
                )

    def test_workspaces_list_current_membership_is_per_user(self):
        # Memberships are cached per user for the whole request; each user must get
        # their own membership for a workspace they share, never another member's.
        query = """
        query {
            workspaces(page: 1, perPage: 100) {
                items {
                    slug
                    currentMembership {
                        role
                    }
                    permissions {
                        generateToken
                    }
                }
            }
        }
        """
        for user, expected_role, expected_permission in [
            (self.USER_WORKSPACE_ADMIN, WorkspaceMembershipRole.ADMIN, True),
            (self.USER_WORKSPACE_EDITOR_ONLY, WorkspaceMembershipRole.EDITOR, True),
            (self.USER_REBECCA, WorkspaceMembershipRole.VIEWER, False),
        ]:
            with self.subTest(user=user.email):
                self.client.force_login(user)
                r = self.run_query(query)
                items = {
                    item["slug"]: item for item in r["data"]["workspaces"]["items"]
                }
                self.assertEqual(
                    {
                        "slug": self.WORKSPACE.slug,
                        "currentMembership": {"role": expected_role},
                        "permissions": {"generateToken": expected_permission},
                    },
                    items[self.WORKSPACE.slug],
                )

    def test_workspaces_list_membership_queries_do_not_grow_with_page(self):
        for i in range(3):
            create_workspace(
                self.USER_JULIA,
                name=f"Extra Workspace {i}",
                organization=self.ORGANIZATION,
            )

        self.client.force_login(self.USER_JULIA)
        with CaptureQueriesContext(connection) as captured:
            r = self.run_query(
                """
            query {
                workspaces(page: 1, perPage: 20) {
                    items {
                        slug
                        currentMembership {
                            role
                        }
                        permissions {
                            generateToken
                        }
                    }
                }
            }
            """
            )

        self.assertEqual(5, len(r["data"]["workspaces"]["items"]))
        # The list itself joins on both tables; what matters is that neither is
        # queried once per workspace on top of that.
        membership_queries = [
            q["sql"]
            for q in captured.captured_queries
            if 'FROM "workspaces_workspacemembership"' in q["sql"]
        ]
        organization_queries = [
            q["sql"]
            for q in captured.captured_queries
            if 'FROM "identity_organizationmembership"' in q["sql"]
        ]
        self.assertEqual(1, len(membership_queries), membership_queries)
        self.assertLessEqual(len(organization_queries), 1, organization_queries)

    def test_preloaded_memberships_are_not_reused_across_users(self):
        # The preloaded lookup must never hand a user another user's membership.
        workspace = Workspace.objects.get(pk=self.WORKSPACE.pk)
        Workspace.preload_memberships(self.USER_REBECCA, [workspace])

        self.assertEqual(
            WorkspaceMembershipRole.VIEWER,
            workspace.get_membership(self.USER_REBECCA).role,
        )
        self.assertEqual(
            WorkspaceMembershipRole.ADMIN,
            workspace.get_membership(self.USER_WORKSPACE_ADMIN).role,
        )
        self.assertIsNone(workspace.get_membership(self.USER_SABRINA))

    def test_workspace_current_membership_none_for_organization_admin(self):
        # No membership to report, but the organization admin can still get a
        # token for the workspace: an identity token, not a membership one.
        self.client.force_login(self.USER_JOE)
        r = self.run_query(
            """
        query workspace($slug: String!) {
            workspace(slug: $slug) {
                currentMembership {
                    role
                }
                permissions {
                    generateToken
                }
            }
        }
        """,
            {"slug": self.WORKSPACE.slug},
        )
        self.assertEqual(
            {"currentMembership": None, "permissions": {"generateToken": True}},
            r["data"]["workspace"],
        )

    def test_workspace_identity_token_revoked_when_org_role_removed(self):
        self.client.force_login(self.USER_JOE)
        r = self.run_query(
            self.GENERATE_TOKEN_MUTATION, {"input": {"slug": self.WORKSPACE.slug}}
        )
        token = r["data"]["generateWorkspaceToken"]["token"]
        self.client.logout()

        OrganizationMembership.objects.filter(
            organization=self.ORGANIZATION, user=self.USER_JOE
        ).delete()

        r = self.run_query(
            "query { me { user { id } } }",
            headers={"HTTP_AUTHORIZATION": f"Bearer {token}"},
        )
        self.assertIsNone(r["data"]["me"]["user"])

    def test_invite_workspace_member_external_user(self):
        import random
        import string

        with patch("hexa.core.models.invitation.TimestampSigner") as mocked_signer:
            random_string = "".join(random.choices(string.ascii_lowercase, k=10))

            signer = mocked_signer.return_value
            signer.sign.return_value = random_string

            encoded = base64.b64encode(random_string.encode("utf-8")).decode()
            user_email = "johndoe@foo.com"

            self.client.force_login(self.USER_WORKSPACE_ADMIN)
            r = self.run_query(
                """
                mutation inviteWorkspaceMember($input: InviteWorkspaceMemberInput!) {
                    inviteWorkspaceMember(input: $input) {
                        success
                        errors
                    }
                }
                """,
                {
                    "input": {
                        "workspaceSlug": self.WORKSPACE.slug,
                        "userEmail": user_email,
                        "role": WorkspaceMembershipRole.VIEWER,
                    }
                },
            )

            invitation = WorkspaceInvitation.objects.get(
                workspace=self.WORKSPACE, email=user_email
            )
            self.assertEqual(invitation.status, WorkspaceInvitationStatus.PENDING)
            self.assertEqual(
                {
                    "success": True,
                    "errors": [],
                },
                r["data"]["inviteWorkspaceMember"],
            )
            self.assertEqual(
                f"You've been invited to join the workspace {self.WORKSPACE.name} on OpenHEXA",
                mail.outbox[0].subject,
            )
            self.assertListEqual([user_email], mail.outbox[0].recipients())
            self.assertIn(
                f"{settings.NEW_FRONTEND_DOMAIN}/register?{urlencode({'email': user_email, 'token': encoded})}",
                html.unescape(mail.outbox[0].body),
            )

    INVITE_WORKSPACE_MEMBER_MUTATION = """
        mutation inviteWorkspaceMember($input: InviteWorkspaceMemberInput!) {
            inviteWorkspaceMember(input: $input) {
                success
                errors
            }
        }
    """

    def test_invite_workspace_member_external_user_with_language(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            self.INVITE_WORKSPACE_MEMBER_MUTATION,
            {
                "input": {
                    "workspaceSlug": self.WORKSPACE.slug,
                    "userEmail": "johndoe@foo.com",
                    "role": WorkspaceMembershipRole.VIEWER,
                    "language": "fr",
                }
            },
        )

        self.assertEqual(
            {"success": True, "errors": []}, r["data"]["inviteWorkspaceMember"]
        )
        invitation = WorkspaceInvitation.objects.get(
            workspace=self.WORKSPACE, email="johndoe@foo.com"
        )
        self.assertEqual(invitation.language, "fr")
        self.assertEqual(
            f"Vous êtes invité(e) à rejoindre le workspace {self.WORKSPACE.name} sur OpenHEXA",
            mail.outbox[0].subject,
        )
        self.assertIn(
            f'vous invite à rejoindre le workspace "{self.WORKSPACE.name}"',
            html.unescape(mail.outbox[0].body),
        )

    def test_invite_workspace_member_external_user_defaults_to_inviter_language(self):
        self.USER_WORKSPACE_ADMIN.language = "fr"
        self.USER_WORKSPACE_ADMIN.save()
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            self.INVITE_WORKSPACE_MEMBER_MUTATION,
            {
                "input": {
                    "workspaceSlug": self.WORKSPACE.slug,
                    "userEmail": "johndoe@foo.com",
                    "role": WorkspaceMembershipRole.VIEWER,
                }
            },
        )

        self.assertEqual(
            {"success": True, "errors": []}, r["data"]["inviteWorkspaceMember"]
        )
        invitation = WorkspaceInvitation.objects.get(
            workspace=self.WORKSPACE, email="johndoe@foo.com"
        )
        self.assertEqual(invitation.language, "fr")

    def test_invite_workspace_member_invalid_language(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            self.INVITE_WORKSPACE_MEMBER_MUTATION,
            {
                "input": {
                    "workspaceSlug": self.WORKSPACE.slug,
                    "userEmail": "johndoe@foo.com",
                    "role": WorkspaceMembershipRole.VIEWER,
                    "language": "xx",
                }
            },
        )

        self.assertEqual(
            {"success": False, "errors": ["INVALID_LANGUAGE"]},
            r["data"]["inviteWorkspaceMember"],
        )
        self.assertFalse(
            WorkspaceInvitation.objects.filter(email="johndoe@foo.com").exists()
        )
        self.assertEqual(len(mail.outbox), 0)

    def test_decline_workspace_invitation(self):
        self.client.force_login(self.USER_PENDING)
        r = self.run_query(
            """
            mutation declineWorkspaceInvitation($input: DeclineWorkspaceInvitationInput!) {
                declineWorkspaceInvitation(input: $input) {
                    success
                    errors
                }
            }
            """,
            {"input": {"invitationId": str(self.INVITATION_PENDING.id)}},
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
            },
            r["data"]["declineWorkspaceInvitation"],
        )

    def test_decline_workspace_invitation_already_accepted(self):
        self.client.force_login(self.USER_PENDING)
        self.INVITATION_PENDING.status = WorkspaceInvitationStatus.ACCEPTED
        self.INVITATION_PENDING.save()
        r = self.run_query(
            """
            mutation declineWorkspaceInvitation($input: DeclineWorkspaceInvitationInput!) {
                declineWorkspaceInvitation(input: $input) {
                    success
                    errors
                }
            }
            """,
            {"input": {"invitationId": str(self.INVITATION_PENDING.id)}},
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["PERMISSION_DENIED"],
            },
            r["data"]["declineWorkspaceInvitation"],
        )

    def test_decline_workspace_invitation_other_user(self):
        self.client.force_login(self.USER_REBECCA)
        r = self.run_query(
            """
            mutation declineWorkspaceInvitation($input: DeclineWorkspaceInvitationInput!) {
                declineWorkspaceInvitation(input: $input) {
                    success
                    errors
                }
            }
            """,
            {"input": {"invitationId": str(self.INVITATION_PENDING.id)}},
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["PERMISSION_DENIED"],
            },
            r["data"]["declineWorkspaceInvitation"],
        )

    def test_decline_workspace_invitation_not_found(self):
        self.client.force_login(self.USER_PENDING)
        r = self.run_query(
            """
            mutation declineWorkspaceInvitation($input: DeclineWorkspaceInvitationInput!) {
                declineWorkspaceInvitation(input: $input) {
                    success
                    errors
                }
            }
            """,
            {"input": {"invitationId": str(uuid.uuid4())}},
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["INVITATION_NOT_FOUND"],
            },
            r["data"]["declineWorkspaceInvitation"],
        )

    def test_join_workspace_anonymous(self):
        r = self.run_query(
            """
            mutation joinWorkspace($input: JoinWorkspaceInput!) {
                joinWorkspace(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "invitationId": str(self.INVITATION_FOO.id),
                }
            },
        )
        self.assertEqual(
            r["errors"][0]["extensions"],
            {"code": "UNAUTHENTICATED"},
        )

    def test_join_workspace_invitation_not_found(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            mutation joinWorkspace($input: JoinWorkspaceInput!) {
                joinWorkspace(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "invitationId": str(uuid.uuid4()),
                }
            },
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["INVITATION_NOT_FOUND"],
            },
            r["data"]["joinWorkspace"],
        )

    def test_join_workspace_invitation_already_accepted(self):
        self.client.force_login(self.USER_REBECCA)
        r = self.run_query(
            """
            mutation joinWorkspace($input: JoinWorkspaceInput!) {
                joinWorkspace(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "invitationId": str(self.INVITATION_BAR.id),
                }
            },
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["ALREADY_ACCEPTED"],
            },
            r["data"]["joinWorkspace"],
        )

    def test_join_workspace_invitation_already_member(self):
        self.client.force_login(self.USER_REBECCA)
        self.INVITATION_BAR.status = WorkspaceInvitationStatus.PENDING
        self.INVITATION_BAR.save()
        r = self.run_query(
            """
            mutation joinWorkspace($input: JoinWorkspaceInput!) {
                joinWorkspace(input: $input) {
                    success
                    errors
                }
            }
            """,
            {"input": {"invitationId": str(self.INVITATION_BAR.id)}},
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["ALREADY_EXISTS"],
            },
            r["data"]["joinWorkspace"],
        )

    def test_join_workspace_different_authenticated_user(self):
        self.client.force_login(self.USER_SABRINA)
        r = self.run_query(
            """
            mutation joinWorkspace($input: JoinWorkspaceInput!) {
                joinWorkspace(input: $input) {
                    success
                    errors
                }
            }
            """,
            {"input": {"invitationId": str(self.INVITATION_FOO.id)}},
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["PERMISSION_DENIED"],
            },
            r["data"]["joinWorkspace"],
        )

    def test_join_workspace_invitation_success(self):
        u = User.objects.create_user(self.USER_EXTERNAL, "password")
        self.client.force_login(u)

        r = self.run_query(
            """
        mutation joinWorkspace($input: JoinWorkspaceInput!) {
            joinWorkspace(input: $input) {
                success
                errors
            }
        }
        """,
            {"input": {"invitationId": str(self.INVITATION_FOO.id)}},
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
            },
            r["data"]["joinWorkspace"],
        )

    def test_empty_workspace_invitations(self):
        self.client.force_login(self.USER_REBECCA)
        r = self.run_query(
            """
            query{
                pendingWorkspaceInvitations {
                    totalItems
                    items {
                        email
                        role
                        status
                        invitedBy {
                            id
                        }
                    }
                }
            }
            """,
        )
        self.assertEqual(
            {
                "totalItems": 0,
                "items": [],
            },
            r["data"]["pendingWorkspaceInvitations"],
        )

    def test_anonymous_workspace_invitations(self):
        r = self.run_query(
            """
            query{
                pendingWorkspaceInvitations {
                    totalItems
                    items {
                        email
                    }
                }
            }
            """,
        )
        self.assertEqual(
            {
                "totalItems": 0,
                "items": [],
            },
            r["data"]["pendingWorkspaceInvitations"],
        )

    def test_pending_workspace_invitations(self):
        self.client.force_login(self.USER_PENDING)
        r = self.run_query(
            """
            query{
                pendingWorkspaceInvitations {
                    totalItems
                    items {
                        email
                        role
                        status
                        invitedBy {
                            id
                        }
                    }
                }
            }
            """,
        )
        self.assertEqual(
            {
                "totalItems": 1,
                "items": [
                    {
                        "email": self.INVITATION_PENDING.email,
                        "role": self.INVITATION_PENDING.role,
                        "status": WorkspaceInvitationStatus.PENDING,
                        "invitedBy": {"id": str(self.USER_WORKSPACE_ADMIN.id)},
                    }
                ],
            },
            r["data"]["pendingWorkspaceInvitations"],
        )

    def test_get_workspace_invitations(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            query workspaceBySlug($slug: String!) {
                workspace(slug: $slug) {
                    invitations {
                        totalItems
                        items {
                            email
                            role
                            status
                            invitedBy {
                                id
                            }
                        }
                    }
                }
            }
            """,
            {"slug": self.WORKSPACE.slug},
        )
        self.assertEqual(
            {
                "totalItems": 2,
                "items": [
                    {
                        "email": self.INVITATION_PENDING.email,
                        "role": self.INVITATION_PENDING.role,
                        "status": WorkspaceInvitationStatus.PENDING,
                        "invitedBy": {"id": str(self.USER_WORKSPACE_ADMIN.id)},
                    },
                    {
                        "email": self.INVITATION_FOO.email,
                        "role": self.INVITATION_FOO.role,
                        "status": WorkspaceInvitationStatus.PENDING,
                        "invitedBy": {"id": str(self.USER_WORKSPACE_ADMIN.id)},
                    },
                ],
            },
            r["data"]["workspace"]["invitations"],
        )
        r = self.run_query(
            """
            query workspaceBySlug($slug: String!) {
                workspace(slug: $slug) {
                    invitations(includeAccepted: true) {
                        totalItems
                        items {
                            email
                            role
                            status
                            invitedBy {
                                id
                            }
                        }
                    }
                }
            }
            """,
            {"slug": self.WORKSPACE.slug},
        )
        self.assertEqual(
            {
                "totalItems": 3,
                "items": [
                    {
                        "email": self.INVITATION_PENDING.email,
                        "role": self.INVITATION_PENDING.role,
                        "status": WorkspaceInvitationStatus.PENDING,
                        "invitedBy": {"id": str(self.USER_WORKSPACE_ADMIN.id)},
                    },
                    {
                        "email": self.INVITATION_BAR.email,
                        "role": self.INVITATION_BAR.role,
                        "status": WorkspaceInvitationStatus.ACCEPTED,
                        "invitedBy": {"id": str(self.USER_WORKSPACE_ADMIN.id)},
                    },
                    {
                        "email": self.INVITATION_FOO.email,
                        "role": self.INVITATION_FOO.role,
                        "status": WorkspaceInvitationStatus.PENDING,
                        "invitedBy": {"id": str(self.USER_WORKSPACE_ADMIN.id)},
                    },
                ],
            },
            r["data"]["workspace"]["invitations"],
        )

    def test_delete_workspace_invitation_not_found(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            mutation deleteWorkspaceInvitation($input: DeleteWorkspaceInvitationInput!) {
                deleteWorkspaceInvitation(input: $input) {
                    success
                    errors
                }
            }
            """,
            {"input": {"invitationId": str(uuid.uuid4())}},
        )
        self.assertEqual(
            {"success": False, "errors": ["INVITATION_NOT_FOUND"]},
            r["data"]["deleteWorkspaceInvitation"],
        )

    def test_delete_workspace_invitation_permission_denied(self):
        self.client.force_login(self.USER_REBECCA)
        r = self.run_query(
            """
            mutation deleteWorkspaceInvitation($input: DeleteWorkspaceInvitationInput!) {
                deleteWorkspaceInvitation(input: $input) {
                    success
                    errors
                }
            }
            """,
            {"input": {"invitationId": str(self.INVITATION_FOO.id)}},
        )
        self.assertEqual(
            {"success": False, "errors": ["PERMISSION_DENIED"]},
            r["data"]["deleteWorkspaceInvitation"],
        )

    def test_delete_workspace_invitation_already_accepted(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            mutation deleteWorkspaceInvitation($input: DeleteWorkspaceInvitationInput!) {
                deleteWorkspaceInvitation(input: $input) {
                    success
                    errors
                }
            }
            """,
            {"input": {"invitationId": str(self.INVITATION_BAR.id)}},
        )
        self.assertEqual(
            {"success": False, "errors": ["PERMISSION_DENIED"]},
            r["data"]["deleteWorkspaceInvitation"],
        )

    def test_delete_workspace_invitation(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            mutation deleteWorkspaceInvitation($input: DeleteWorkspaceInvitationInput!) {
                deleteWorkspaceInvitation(input: $input) {
                    success
                    errors
                }
            }
            """,
            {"input": {"invitationId": str(self.INVITATION_FOO.id)}},
        )
        self.assertEqual(
            {"success": True, "errors": []},
            r["data"]["deleteWorkspaceInvitation"],
        )

    def test_resend_workspace_member_invitation_not_found(self):
        self.client.force_login(self.USER_REBECCA)
        r = self.run_query(
            """
            mutation resendWorkspaceInvitation($input: ResendWorkspaceInvitationInput!) {
                resendWorkspaceInvitation(input: $input) {
                    success
                    errors
                }
            }
            """,
            {"input": {"invitationId": str(uuid.uuid4())}},
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["INVITATION_NOT_FOUND"],
            },
            r["data"]["resendWorkspaceInvitation"],
        )

    def test_resend_workspace_member_invitation_permission_denied(self):
        self.client.force_login(self.USER_REBECCA)
        r = self.run_query(
            """
            mutation resendWorkspaceInvitation($input: ResendWorkspaceInvitationInput!) {
                resendWorkspaceInvitation(input: $input) {
                    success
                    errors
                }
            }
            """,
            {"input": {"invitationId": str(self.INVITATION_FOO.id)}},
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["PERMISSION_DENIED"],
            },
            r["data"]["resendWorkspaceInvitation"],
        )

    def test_resend_workspace_member_invitation_already_accepted(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            mutation resendWorkspaceInvitation($input: ResendWorkspaceInvitationInput!) {
                resendWorkspaceInvitation(input: $input) {
                    success
                    errors
                }
            }
            """,
            {"input": {"invitationId": str(self.INVITATION_BAR.id)}},
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["INVITATION_NOT_FOUND"],
            },
            r["data"]["resendWorkspaceInvitation"],
        )

    def test_resend_invitation_declined(self):
        self.INVITATION_BAR.status = WorkspaceInvitationStatus.DECLINED
        self.INVITATION_BAR.save()

        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            mutation resendWorkspaceInvitation($input: ResendWorkspaceInvitationInput!) {
                resendWorkspaceInvitation(input: $input) {
                    success
                    errors
                }
            }
            """,
            {"input": {"invitationId": str(self.INVITATION_BAR.id)}},
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
            },
            r["data"]["resendWorkspaceInvitation"],
        )

        self.assertEqual(
            f"You've been invited to join the workspace {self.WORKSPACE.name} on OpenHEXA",
            mail.outbox[0].subject,
        )
        self.assertListEqual([self.INVITATION_BAR.email], mail.outbox[0].recipients())
        self.INVITATION_BAR.refresh_from_db()
        self.assertEqual(self.INVITATION_BAR.status, WorkspaceInvitationStatus.PENDING)

    def test_resend_workspace_member_invitation(self):
        import random
        import string

        with patch("hexa.core.models.invitation.TimestampSigner") as mocked_signer:
            random_string = "".join(random.choices(string.ascii_lowercase, k=10))

            signer = mocked_signer.return_value
            signer.sign.return_value = random_string

            encoded = base64.b64encode(random_string.encode("utf-8")).decode()
            user_email = self.INVITATION_FOO.email

            self.client.force_login(self.USER_WORKSPACE_ADMIN)
            r = self.run_query(
                """
                mutation resendWorkspaceInvitation($input: ResendWorkspaceInvitationInput!) {
                    resendWorkspaceInvitation(input: $input) {
                        success
                        errors
                    }
                }
                """,
                {"input": {"invitationId": str(self.INVITATION_FOO.id)}},
            )
            self.assertEqual(
                {
                    "success": True,
                    "errors": [],
                },
                r["data"]["resendWorkspaceInvitation"],
            )
            self.assertEqual(
                f"You've been invited to join the workspace {self.WORKSPACE.name} on OpenHEXA",
                mail.outbox[0].subject,
            )
            self.assertListEqual([user_email], mail.outbox[0].recipients())
            self.assertIn(
                f"{settings.NEW_FRONTEND_DOMAIN}/register?{urlencode({'email': user_email, 'token': encoded})}",
                html.unescape(mail.outbox[0].body),
            )

    def test_resend_workspace_member_invitation_keeps_language(self):
        self.INVITATION_FOO.language = "fr"
        self.INVITATION_FOO.save()
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            mutation resendWorkspaceInvitation($input: ResendWorkspaceInvitationInput!) {
                resendWorkspaceInvitation(input: $input) {
                    success
                    errors
                }
            }
            """,
            {"input": {"invitationId": str(self.INVITATION_FOO.id)}},
        )

        self.assertEqual(
            {"success": True, "errors": []}, r["data"]["resendWorkspaceInvitation"]
        )
        self.assertEqual(
            f"Vous êtes invité(e) à rejoindre le workspace {self.WORKSPACE.name} sur OpenHEXA",
            mail.outbox[0].subject,
        )

    def test_delete_workspace_database_table_permission_denied(self):
        self.client.force_login(self.USER_REBECCA)
        r = self.run_query(
            """
                mutation deleteWorkspaceDatabaseTable($input: DeleteWorkspaceDatabaseTableInput!) {
                    deleteWorkspaceDatabaseTable(input: $input) {
                        success
                        errors
                    }
                }
                """,
            {"input": {"workspaceSlug": self.WORKSPACE.slug, "table": "foo"}},
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["PERMISSION_DENIED"],
            },
            r["data"]["deleteWorkspaceDatabaseTable"],
        )

    def test_delete_workspace_database_table_not_found(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        with patch(
            "hexa.workspaces.schema.mutations.delete_table"
        ) as mocked_get_table_definition:
            mocked_get_table_definition.side_effect = TableNotFound(
                "Table foo doesn't exist"
            )

            r = self.run_query(
                """
                    mutation deleteWorkspaceDatabaseTable($input: DeleteWorkspaceDatabaseTableInput!) {
                        deleteWorkspaceDatabaseTable(input: $input) {
                            success
                            errors
                        }
                    }
                    """,
                {"input": {"workspaceSlug": self.WORKSPACE.slug, "table": "foo"}},
            )
            self.assertEqual(
                {
                    "success": False,
                    "errors": ["TABLE_NOT_FOUND"],
                },
                r["data"]["deleteWorkspaceDatabaseTable"],
            )

    def test_delete_workspace_database_table(self):
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        with patch("hexa.workspaces.schema.mutations.delete_table"):
            r = self.run_query(
                """
                    mutation deleteWorkspaceDatabaseTable($input: DeleteWorkspaceDatabaseTableInput!) {
                        deleteWorkspaceDatabaseTable(input: $input) {
                            success
                            errors
                        }
                    }
                    """,
                {"input": {"workspaceSlug": self.WORKSPACE.slug, "table": "foo"}},
            )
            self.assertEqual(
                {
                    "success": True,
                    "errors": [],
                },
                r["data"]["deleteWorkspaceDatabaseTable"],
            )

    def test_workspace_configuration_field_exists(self):
        """Test that workspace has a configuration field that can store key-value pairs"""
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            query workspace($slug: String!) {
                workspace(slug: $slug) {
                    name
                    configuration
                }
            }
            """,
            {"slug": self.WORKSPACE.slug},
        )
        self.assertIsNotNone(r["data"]["workspace"])
        self.assertIn("configuration", r["data"]["workspace"])

    def test_update_workspace_configuration_as_admin(self):
        """Test that workspace admin can update configuration"""
        self.client.force_login(self.USER_WORKSPACE_ADMIN)
        r = self.run_query(
            """
            mutation updateWorkspace($input:UpdateWorkspaceInput!) {
                updateWorkspace(input: $input) {
                    success
                    workspace {
                        configuration
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "slug": self.WORKSPACE.slug,
                    "configuration": {
                        "custom_key": "custom_value",
                        "number_setting": 42,
                    },
                }
            },
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "workspace": {
                    "configuration": {
                        "custom_key": "custom_value",
                        "number_setting": 42,
                    },
                },
            },
            r["data"]["updateWorkspace"],
        )

    def test_update_workspace_configuration_as_editor(self):
        """Test that workspace editor can update configuration"""
        WorkspaceMembership.objects.create(
            user=self.USER_SABRINA,
            workspace=self.WORKSPACE,
            role=WorkspaceMembershipRole.EDITOR,
        )

        self.client.force_login(self.USER_SABRINA)
        r = self.run_query(
            """
            mutation updateWorkspace($input:UpdateWorkspaceInput!) {
                updateWorkspace(input: $input) {
                    success
                    workspace {
                        configuration
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "slug": self.WORKSPACE.slug,
                    "configuration": {"editor_setting": "value_from_editor"},
                }
            },
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "workspace": {
                    "configuration": {"editor_setting": "value_from_editor"},
                },
            },
            r["data"]["updateWorkspace"],
        )

    def test_update_workspace_configuration_as_viewer_denied(self):
        """Test that workspace viewer cannot update configuration"""
        self.client.force_login(self.USER_REBECCA)
        r = self.run_query(
            """
            mutation updateWorkspace($input:UpdateWorkspaceInput!) {
                updateWorkspace(input: $input) {
                    success
                    workspace {
                        configuration
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "slug": self.WORKSPACE.slug,
                    "configuration": {"unauthorized": "attempt"},
                }
            },
        )
        self.assertEqual(
            {"success": False, "errors": ["PERMISSION_DENIED"], "workspace": None},
            r["data"]["updateWorkspace"],
        )
