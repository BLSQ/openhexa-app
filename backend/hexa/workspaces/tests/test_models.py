import hashlib
import json
import uuid
from unittest.mock import MagicMock, patch

from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied
from django.test import override_settings

from hexa.core.test import TestCase
from hexa.files import storage
from hexa.pipelines.authentication import PipelineRunUser
from hexa.pipelines.models import Pipeline, PipelineRun
from hexa.security_events.models import SecurityEvent, SecurityEventType
from hexa.user_management.models import (
    Feature,
    FeatureFlag,
    Organization,
    OrganizationMembership,
    OrganizationMembershipRole,
    User,
)
from hexa.workspaces.models import (
    Connection,
    ConnectionType,
    SecretValueRequired,
    Workspace,
    WorkspaceInvitation,
    WorkspaceInvitationStatus,
    WorkspaceMembership,
    WorkspaceMembershipRole,
    connections_env_variables,
)


class WorkspaceTest(TestCase):
    USER_SERENA = None
    USER_JULIA = None
    USER_SUPERUSER = None

    @classmethod
    def setUpTestData(cls):
        cls.USER_SERENA = User.objects.create_user(
            "serena@bluesquarehub.com",
            "serena's password",
        )

        cls.USER_JULIA = User.objects.create_user(
            "julia@bluesquarehub.com", "juliaspassword"
        )

        cls.USER_SUPERUSER = User.objects.create_user(
            "superuser@bluesquarehub.com", "superuserpassword", is_superuser=True
        )

        cls.ORGANIZATION = Organization.objects.create(name="WorkspaceTest Org")

        FeatureFlag.objects.create(
            feature=Feature.objects.create(code="workspaces.prevent_create"),
            user=cls.USER_SERENA,
        )

    def setUp(self) -> None:
        storage.reset()
        return super().setUp()

    def test_create_workspace_prevent_create_flag(self):
        with self.assertRaises(PermissionDenied):
            Workspace.objects.create_if_has_perm(
                self.USER_SERENA,
                name="Senegal Workspace",
                description="This is test for creating workspace",
                organization=self.ORGANIZATION,
            )

    def test_create_workspace_no_slug(self):
        with (
            patch("secrets.token_hex", lambda _: "mock"),
            patch("hexa.workspaces.models.create_database"),
            patch("hexa.workspaces.models.load_database_sample_data"),
        ):
            workspace = Workspace.objects.create_if_has_perm(
                self.USER_SUPERUSER,
                name="this is a very long workspace name",
                description="Description",
                organization=self.ORGANIZATION,
            )
        self.assertEqual(workspace.slug, "this-is-a-very-long-workspace-name")
        self.assertTrue(len(workspace.slug) <= 63)

    def test_create_workspace_with_underscore(self):
        with (
            patch("secrets.token_hex", lambda _: "mock"),
            patch("hexa.workspaces.models.create_database"),
            patch("hexa.workspaces.models.load_database_sample_data"),
        ):
            workspace = Workspace.objects.create_if_has_perm(
                self.USER_SUPERUSER,
                name="Worksp?ace_wi😱th_und~ersc!/ore",
                description="Description",
                organization=self.ORGANIZATION,
            )

        self.assertEqual(workspace.slug, "worksp-ace-with-und-ersc-ore")
        self.assertTrue(storage.bucket_exists(workspace.bucket_name))

    def test_create_workspace_with_random_characters(self):
        with (
            patch("secrets.token_hex", lambda _: "mock"),
            patch("hexa.workspaces.models.create_database"),
            patch("hexa.workspaces.models.load_database_sample_data"),
        ):
            workspace = Workspace.objects.create_if_has_perm(
                self.USER_SUPERUSER,
                name="1workspace_with#_random$_char*",
                description="Description",
                organization=self.ORGANIZATION,
            )
        self.assertEqual(workspace.slug, "1workspace-with-random-char")
        self.assertEqual(16, len(workspace.db_name))

    def test_create_workspace_admin_user(self):
        with (
            patch("hexa.workspaces.models.create_database"),
            patch("hexa.workspaces.models.load_database_sample_data"),
        ):
            Workspace.objects.create_if_has_perm(
                self.USER_SUPERUSER,
                name="Senegal Workspace",
                description="This is test for creating workspace",
                organization=self.ORGANIZATION,
            )
        self.assertEqual(1, Workspace.objects.all().count())

    def test_get_workspace_by_id(self):
        with (
            patch("hexa.workspaces.models.create_database"),
            patch("hexa.workspaces.models.load_database_sample_data"),
        ):
            workspace = Workspace.objects.create_if_has_perm(
                self.USER_SUPERUSER,
                name="Senegal Workspace",
                description="This is test for creating workspace",
                organization=self.ORGANIZATION,
            )
            self.assertEqual(workspace, Workspace.objects.get(id=workspace.id))

    def test_get_workspace_by_id_failed(self):
        with self.assertRaises(ObjectDoesNotExist):
            Workspace.objects.get(pk="7bf4c750-f74b-4ed6-b7f7-b23e4cac4e2c")

    def test_create_workspaces_same_name(self):
        with (
            patch("hexa.workspaces.models.create_database"),
            patch("hexa.workspaces.models.load_database_sample_data"),
            patch("secrets.token_hex", lambda _: "mock"),
        ):
            workspace = Workspace.objects.create_if_has_perm(
                self.USER_SUPERUSER,
                name="My workspace",
                description="This is my workspace",
                organization=self.ORGANIZATION,
            )
            self.assertEqual(workspace.slug, "my-workspace")

            workspace_2 = Workspace.objects.create_if_has_perm(
                self.USER_SUPERUSER,
                name="My workspace",
                description="This is my workspace",
                organization=self.ORGANIZATION,
            )

            self.assertEqual(workspace_2.slug, "my-workspace-mock")

    def test_add_member(self):
        with (
            patch("hexa.workspaces.models.create_database"),
            patch("hexa.workspaces.models.load_database_sample_data"),
        ):
            workspace = Workspace.objects.create_if_has_perm(
                self.USER_SUPERUSER,
                name="Senegal Workspace",
                description="This is test for creating workspace",
                organization=self.ORGANIZATION,
            )
            self.assertTrue(
                WorkspaceMembership.objects.filter(
                    user=self.USER_SUPERUSER,
                    workspace=workspace,
                    role=WorkspaceMembershipRole.ADMIN,
                ).exists()
            )
            self.assertEqual(
                hashlib.blake2s(
                    f"{workspace.id}_{self.USER_SUPERUSER.id}".encode(),
                    digest_size=16,
                ).hexdigest(),
                WorkspaceMembership.objects.get(
                    user=self.USER_SUPERUSER, workspace=workspace
                ).notebooks_server_hash,
            )

    def test_add_external_user(self):
        with (
            patch("hexa.workspaces.models.create_database"),
            patch("hexa.workspaces.models.load_database_sample_data"),
        ):
            workspace = Workspace.objects.create_if_has_perm(
                self.USER_SUPERUSER,
                name="Senegal Workspace",
                description="This is test for creating workspace",
                organization=self.ORGANIZATION,
            )

            invitation = WorkspaceInvitation.objects.create_if_has_perm(
                principal=self.USER_SUPERUSER,
                workspace=workspace,
                email="john@doe.com",
                role=WorkspaceMembershipRole.VIEWER,
            )
            self.assertIsInstance(invitation, WorkspaceInvitation)
            self.assertEqual(invitation.status, WorkspaceInvitationStatus.PENDING)
            self.assertEqual(invitation.invited_by, self.USER_SUPERUSER)

    def test_workspace_configuration_default(self):
        """Test that workspace configuration field has a default empty dict"""
        with (
            patch("hexa.workspaces.models.create_database"),
            patch("hexa.workspaces.models.load_database_sample_data"),
        ):
            workspace = Workspace.objects.create_if_has_perm(
                self.USER_SUPERUSER,
                name="Test Workspace",
                description="Test workspace for configuration",
                organization=self.ORGANIZATION,
            )
        self.assertEqual(workspace.configuration, {})

    def test_workspace_configuration_set_and_update(self):
        """Test that workspace configuration can be set and updated"""
        with (
            patch("hexa.workspaces.models.create_database"),
            patch("hexa.workspaces.models.load_database_sample_data"),
        ):
            workspace = Workspace.objects.create_if_has_perm(
                self.USER_SUPERUSER,
                name="Test Workspace",
                description="Test workspace for configuration",
                organization=self.ORGANIZATION,
            )

        initial_config = {"api_key": "test123", "timeout": 30}
        workspace.update_if_has_perm(
            principal=self.USER_SUPERUSER, configuration=initial_config
        )
        workspace.refresh_from_db()
        self.assertEqual(workspace.configuration, initial_config)

        updated_config = {"api_key": "updated456", "timeout": 60, "new_setting": True}
        workspace.update_if_has_perm(
            principal=self.USER_SUPERUSER, configuration=updated_config
        )
        workspace.refresh_from_db()
        self.assertEqual(workspace.configuration, updated_config)

    def test_workspace_configuration_permission_denied(self):
        """Test that non-admin users cannot update configuration"""
        with (
            patch("hexa.workspaces.models.create_database"),
            patch("hexa.workspaces.models.load_database_sample_data"),
        ):
            workspace = Workspace.objects.create_if_has_perm(
                self.USER_SUPERUSER,
                name="Test Workspace",
                description="Test workspace for configuration",
                organization=self.ORGANIZATION,
            )

        WorkspaceMembership.objects.create(
            user=self.USER_SERENA,
            workspace=workspace,
            role=WorkspaceMembershipRole.VIEWER,
        )

        with self.assertRaises(PermissionDenied):
            workspace.update_if_has_perm(
                principal=self.USER_SERENA, configuration={"unauthorized": "update"}
            )

    def test_workspace_configuration_editor_can_update(self):
        """Test that editor users can update configuration"""
        with (
            patch("hexa.workspaces.models.create_database"),
            patch("hexa.workspaces.models.load_database_sample_data"),
        ):
            workspace = Workspace.objects.create_if_has_perm(
                self.USER_SUPERUSER,
                name="Test Workspace",
                description="Test workspace for configuration",
                organization=self.ORGANIZATION,
            )

        WorkspaceMembership.objects.create(
            user=self.USER_SERENA,
            workspace=workspace,
            role=WorkspaceMembershipRole.EDITOR,
        )

        editor_config = {"editor_setting": "value_from_editor"}
        workspace.update_if_has_perm(
            principal=self.USER_SERENA, configuration=editor_config
        )
        workspace.refresh_from_db()
        self.assertEqual(workspace.configuration, editor_config)

    @override_settings(
        WORKSPACES_DATABASE_PROXY_HOST="db.proxy", OVERRIDE_WORKSPACES_DATABASE_HOST=""
    )
    def test_db_host_default_behavior(self):
        """Test db_host property returns default proxy host format when override is empty"""
        with (
            patch("hexa.workspaces.models.create_database"),
            patch("hexa.workspaces.models.load_database_sample_data"),
        ):
            workspace = Workspace.objects.create_if_has_perm(
                self.USER_SUPERUSER, name="WP", organization=self.ORGANIZATION
            )

        self.assertEqual(workspace.db_host, f"{workspace.slug}.db.proxy")

    @override_settings(
        WORKSPACES_DATABASE_PROXY_HOST="db.proxy",
        OVERRIDE_WORKSPACES_DATABASE_HOST="192.168.1.100",
    )
    def test_db_host_override_behavior(self):
        """Test db_host property returns override host when OVERRIDE_WORKSPACES_DATABASE_HOST is set"""
        with (
            patch("hexa.workspaces.models.create_database"),
            patch("hexa.workspaces.models.load_database_sample_data"),
        ):
            workspace = Workspace.objects.create_if_has_perm(
                self.USER_SUPERUSER, name="WP", organization=self.ORGANIZATION
            )

        self.assertEqual(workspace.db_host, "192.168.1.100")


class WorkspaceOrganizationRoleTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.USER_ADMIN = User.objects.create_user(
            "admin@bluesquarehub.com",
            "admin",
            analytics_enabled=True,
            is_superuser=True,
        )

        cls.organization = Organization.objects.create(name="Test Organization")
        cls.other_organization = Organization.objects.create(
            name="Other Test Organization"
        )

        cls.org_owner = User.objects.create_user("owner@example.com", "password")
        cls.org_admin = User.objects.create_user("admin@example.com", "password")
        cls.org_member = User.objects.create_user("member@example.com", "password")
        cls.external_user = User.objects.create_user("external@example.com", "password")

        OrganizationMembership.objects.create(
            organization=cls.organization,
            user=cls.org_owner,
            role=OrganizationMembershipRole.OWNER,
        )
        OrganizationMembership.objects.create(
            organization=cls.organization,
            user=cls.org_admin,
            role=OrganizationMembershipRole.ADMIN,
        )
        OrganizationMembership.objects.create(
            organization=cls.organization,
            user=cls.org_member,
            role=OrganizationMembershipRole.MEMBER,
        )

        with (
            patch("hexa.workspaces.models.create_database"),
            patch("hexa.workspaces.models.load_database_sample_data"),
        ):
            cls.org_workspace = Workspace.objects.create_if_has_perm(
                principal=cls.USER_ADMIN,
                name="Organization Workspace",
                organization=cls.organization,
            )
            cls.standalone_workspace = Workspace.objects.create_if_has_perm(
                principal=cls.USER_ADMIN,
                name="Standalone Workspace",
                organization=cls.other_organization,
            )

        WorkspaceMembership.objects.create(
            user=cls.external_user,
            workspace=cls.standalone_workspace,
            role=WorkspaceMembershipRole.VIEWER,
        )

    def test_organization_owner_can_access_all_workspaces(self):
        """Organization owners should have access to all workspaces in their organization"""
        accessible_workspaces = Workspace.objects.filter_for_user(self.org_owner)

        self.assertIn(self.org_workspace, accessible_workspaces)
        self.assertNotIn(self.standalone_workspace, accessible_workspaces)

    def test_organization_admin_can_access_all_workspaces(self):
        """Organization admins should have access to all workspaces in their organization"""
        accessible_workspaces = Workspace.objects.filter_for_user(self.org_admin)

        self.assertIn(self.org_workspace, accessible_workspaces)
        self.assertNotIn(self.standalone_workspace, accessible_workspaces)

    def test_organization_member_cannot_access_workspaces_without_membership(self):
        """Organization members should NOT have automatic access to all workspaces"""
        accessible_workspaces = Workspace.objects.filter_for_user(self.org_member)

        self.assertNotIn(self.org_workspace, accessible_workspaces)
        self.assertNotIn(self.standalone_workspace, accessible_workspaces)

    def test_external_user_only_accesses_direct_memberships(self):
        """External users should only access workspaces they're directly members of"""
        accessible_workspaces = Workspace.objects.filter_for_user(self.external_user)

        self.assertNotIn(self.org_workspace, accessible_workspaces)
        self.assertIn(self.standalone_workspace, accessible_workspaces)

    def test_organization_admin_with_workspace_membership(self):
        """Organization admin with explicit workspace membership should have access"""
        WorkspaceMembership.objects.create(
            user=self.org_admin,
            workspace=self.standalone_workspace,
            role=WorkspaceMembershipRole.VIEWER,
        )

        accessible_workspaces = Workspace.objects.filter_for_user(self.org_admin)

        self.assertIn(self.org_workspace, accessible_workspaces)
        self.assertIn(self.standalone_workspace, accessible_workspaces)

    def test_archived_workspace_not_accessible(self):
        """Archived workspaces should not be accessible even for organization admins"""
        self.org_workspace.archived = True
        self.org_workspace.save()

        accessible_workspaces = Workspace.objects.filter_for_user(self.org_owner)

        self.assertNotIn(self.org_workspace, accessible_workspaces)


class WorkspaceFilterForUserDispatchTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.superuser = User.objects.create_user(
            "root@example.com", "password", is_superuser=True
        )
        cls.member = User.objects.create_user("member@example.com", "password")
        cls.org_owner = User.objects.create_user("owner@example.com", "password")
        cls.org_admin = User.objects.create_user("orgadmin@example.com", "password")
        cls.org_member = User.objects.create_user("orgmember@example.com", "password")
        cls.external = User.objects.create_user("external@example.com", "password")

        cls.organization = Organization.objects.create(name="Org")
        cls.other_organization = Organization.objects.create(name="Other Org")
        OrganizationMembership.objects.create(
            organization=cls.organization,
            user=cls.org_owner,
            role=OrganizationMembershipRole.OWNER,
        )
        OrganizationMembership.objects.create(
            organization=cls.organization,
            user=cls.org_admin,
            role=OrganizationMembershipRole.ADMIN,
        )
        OrganizationMembership.objects.create(
            organization=cls.organization,
            user=cls.org_member,
            role=OrganizationMembershipRole.MEMBER,
        )

        with (
            patch("hexa.workspaces.models.create_database"),
            patch("hexa.workspaces.models.load_database_sample_data"),
        ):
            cls.org_workspace = Workspace.objects.create_if_has_perm(
                principal=cls.superuser,
                name="Org WS",
                organization=cls.organization,
            )
            cls.standalone_workspace = Workspace.objects.create_if_has_perm(
                principal=cls.superuser,
                name="Standalone WS",
                organization=cls.other_organization,
            )
            cls.archived_workspace = Workspace.objects.create_if_has_perm(
                principal=cls.superuser,
                name="Archived WS",
                organization=cls.organization,
            )
        cls.archived_workspace.archived = True
        cls.archived_workspace.save()

        WorkspaceMembership.objects.create(
            user=cls.member,
            workspace=cls.org_workspace,
            role=WorkspaceMembershipRole.EDITOR,
        )

    def test_anonymous_user_sees_nothing(self):
        self.assertEqual(Workspace.objects.filter_for_user(AnonymousUser()).count(), 0)

    def test_anonymous_user_with_include_archived_still_sees_nothing(self):
        self.assertEqual(
            Workspace.objects.filter_for_user(
                AnonymousUser(), include_archived=True
            ).count(),
            0,
        )

    def test_superuser_sees_all_non_archived(self):
        result = set(Workspace.objects.filter_for_user(self.superuser))
        self.assertEqual(result, {self.org_workspace, self.standalone_workspace})

    def test_superuser_sees_archived_with_flag(self):
        result = set(
            Workspace.objects.filter_for_user(self.superuser, include_archived=True)
        )
        self.assertEqual(
            result,
            {self.org_workspace, self.standalone_workspace, self.archived_workspace},
        )

    def test_workspace_member_sees_only_their_workspace(self):
        self.assertEqual(
            list(Workspace.objects.filter_for_user(self.member)), [self.org_workspace]
        )

    def test_org_owner_sees_all_org_workspaces(self):
        result = set(Workspace.objects.filter_for_user(self.org_owner))
        self.assertIn(self.org_workspace, result)
        self.assertNotIn(self.standalone_workspace, result)

    def test_org_admin_sees_all_org_workspaces(self):
        result = set(Workspace.objects.filter_for_user(self.org_admin))
        self.assertIn(self.org_workspace, result)
        self.assertNotIn(self.standalone_workspace, result)

    def test_plain_org_member_does_not_auto_access_workspaces(self):
        self.assertEqual(Workspace.objects.filter_for_user(self.org_member).count(), 0)

    def test_external_user_sees_nothing(self):
        self.assertEqual(Workspace.objects.filter_for_user(self.external).count(), 0)

    def test_org_admin_and_workspace_membership_dedupes(self):
        WorkspaceMembership.objects.create(
            user=self.org_admin,
            workspace=self.org_workspace,
            role=WorkspaceMembershipRole.EDITOR,
        )
        result = list(Workspace.objects.filter_for_user(self.org_admin))
        self.assertEqual(result.count(self.org_workspace), 1)

    def test_archived_workspace_excluded_by_default(self):
        WorkspaceMembership.objects.create(
            user=self.member,
            workspace=self.archived_workspace,
            role=WorkspaceMembershipRole.EDITOR,
        )
        self.assertNotIn(
            self.archived_workspace,
            Workspace.objects.filter_for_user(self.member),
        )

    def test_archived_workspace_included_with_flag(self):
        WorkspaceMembership.objects.create(
            user=self.member,
            workspace=self.archived_workspace,
            role=WorkspaceMembershipRole.EDITOR,
        )
        self.assertIn(
            self.archived_workspace,
            Workspace.objects.filter_for_user(self.member, include_archived=True),
        )

    def test_pipeline_run_user_sees_only_pipeline_workspace(self):
        pipeline_run = MagicMock(PipelineRun)
        pipeline_run.pipeline = MagicMock(Pipeline)
        pipeline_run.pipeline.workspace_id = self.org_workspace.id
        principal = PipelineRunUser(pipeline_run)

        result = list(Workspace.objects.filter_for_user(principal))
        self.assertEqual(result, [self.org_workspace])

    def test_pipeline_run_user_with_archived_workspace(self):
        pipeline_run = MagicMock(PipelineRun)
        pipeline_run.pipeline = MagicMock(Pipeline)
        pipeline_run.pipeline.workspace_id = self.archived_workspace.id
        principal = PipelineRunUser(pipeline_run)

        self.assertEqual(Workspace.objects.filter_for_user(principal).count(), 0)
        self.assertEqual(
            list(Workspace.objects.filter_for_user(principal, include_archived=True)),
            [self.archived_workspace],
        )

    def test_unknown_principal_type_raises(self):
        class FakePrincipal:
            is_authenticated = True

        with self.assertRaises(NotImplementedError):
            Workspace.objects.filter_for_user(FakePrincipal())


class ConnectionTest(TestCase):
    USER_SERENA = None
    USER_ADMIN = None

    @classmethod
    def setUpTestData(cls):
        cls.USER_SERENA = User.objects.create_user(
            "serena@bluesquarehub.com",
            "serena's password",
        )
        cls.USER_JIM = User.objects.create_user("jim@bluesquarehub.com", "jim&password")

        cls.USER_ADMIN = User.objects.create_user(
            "admin@bluesquarehub.com", "admin", is_superuser=True
        )
        cls.ORGANIZATION = Organization.objects.create(name="ConnectionTest Org")
        with (
            patch("hexa.workspaces.models.create_database"),
            patch("hexa.workspaces.models.load_database_sample_data"),
        ):
            cls.WORKSPACE = Workspace.objects.create_if_has_perm(
                cls.USER_ADMIN,
                name="Workspace's title",
                organization=cls.ORGANIZATION,
            )

        WorkspaceMembership.objects.create(
            user=cls.USER_SERENA,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.ADMIN,
        )
        WorkspaceMembership.objects.create(
            user=cls.USER_JIM,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.VIEWER,
        )

    def test_create_connection_admin_member(self):
        Connection.objects.create_if_has_perm(
            self.USER_SERENA,
            self.WORKSPACE,
            name="Connection",
            slug="conn",
            connection_type=ConnectionType.CUSTOM,
        )

        self.assertEqual(Connection.objects.count(), 1)

    def test_create_connection_viewer_member(self):
        with self.assertRaises(PermissionDenied):
            Connection.objects.create_if_has_perm(
                self.USER_JIM,
                self.WORKSPACE,
                name="Connection",
                slug="conn",
                connection_type=ConnectionType.CUSTOM,
            )

    def test_create_connection_new_slug(self):
        con = Connection.objects.create_if_has_perm(
            self.USER_SERENA,
            self.WORKSPACE,
            name="Connection with a slug",
            connection_type=ConnectionType.CUSTOM,
        )

        self.assertEqual(con.slug, "connection-with-a-slug")

    def test_create_connection_existing_slug(self):
        self.test_create_connection_new_slug()

        slug_uuid = uuid.uuid4()

        with patch("uuid.uuid4", return_value=slug_uuid):
            con = Connection.objects.create_if_has_perm(
                self.USER_SERENA,
                self.WORKSPACE,
                name="connection-with-a slug",
                connection_type=ConnectionType.CUSTOM,
            )

        self.assertEqual(con.slug, f"connection-with-a-slug-{slug_uuid.hex[:4]}")

    def test_add_connection_field(self):
        connection = Connection.objects.create_if_has_perm(
            self.USER_SERENA,
            self.WORKSPACE,
            name="Connection",
            slug="conn",
            connection_type=ConnectionType.CUSTOM,
        )
        connection.set_fields(
            self.USER_SERENA,
            [{"code": "field_1", "value": "value_1", "secret": False}],
        )
        connection.save()

        self.assertEqual(connection.fields.count(), 1)
        field = connection.fields.first()
        self.assertEqual(field.code, "field_1")
        self.assertEqual(field.value, "value_1")
        self.assertEqual(field.secret, False)

    def test_update_connection_fields(self):
        connection = Connection.objects.create_if_has_perm(
            self.USER_SERENA,
            self.WORKSPACE,
            name="Connection",
            slug="conn",
            connection_type=ConnectionType.CUSTOM,
        )
        connection.set_fields(
            self.USER_SERENA,
            [{"code": "field_1", "value": "value_1", "secret": False}],
        )
        connection.save()

        connection.set_fields(
            self.USER_SERENA,
            [
                {
                    "id": str(connection.fields.first().id),
                    "code": "field_1",
                    "value": "new_value_1",
                    "secret": True,
                },
                {"code": "field_2", "value": "value_2", "secret": True},
            ],
        )
        connection.save()

        field_1 = connection.fields.get(code="field_1")
        self.assertEqual(field_1.code, "field_1")
        self.assertEqual(field_1.value, "new_value_1")
        self.assertEqual(field_1.secret, True)

        field_2 = connection.fields.get(code="field_2")
        self.assertTrue(field_2.value, "value_2")

    def test_delete_connection_fields(self):
        connection = Connection.objects.create_if_has_perm(
            self.USER_SERENA,
            self.WORKSPACE,
            name="Connection",
            slug="conn",
            connection_type=ConnectionType.CUSTOM,
        )
        connection.set_fields(
            self.USER_SERENA,
            [{"code": "field_1", "value": "value_1", "secret": False}],
        )
        connection.save()

        self.assertEqual(connection.fields.count(), 1)

        connection.set_fields(self.USER_SERENA, [])
        connection.save()

        self.assertEqual(connection.fields.count(), 0)

    def test_fields_not_updated(self):
        connection = Connection.objects.create_if_has_perm(
            self.USER_SERENA,
            self.WORKSPACE,
            name="Connection",
            slug="conn",
            connection_type=ConnectionType.CUSTOM,
        )
        connection.update_if_has_perm(self.USER_SERENA, name="Connection 2")

    def create_connection(
        self, connection_type=ConnectionType.CUSTOM, fields=(), slug="my-conn"
    ):
        return Connection.objects.create_if_has_perm(
            self.USER_SERENA,
            self.WORKSPACE,
            name="Connection",
            slug=slug,
            connection_type=connection_type,
            fields=[
                {"code": code, "value": value, "secret": code == "password"}
                for code, value in fields
            ],
        )

    def test_set_fields_keeps_secret_without_value(self):
        connection = self.create_connection(
            fields=[("url", "http://a"), ("password", "s3cret")]
        )

        changed = connection.set_fields(
            self.USER_SERENA,
            [
                {"code": "url", "value": "http://b", "secret": False},
                {"code": "password", "value": None, "secret": True},
            ],
        )

        self.assertEqual(["url"], changed)
        self.assertEqual("s3cret", connection.fields.get(code="password").value)

    def test_set_fields_secret_to_plain_requires_value(self):
        connection = self.create_connection(fields=[("password", "s3cret")])

        with self.assertRaises(SecretValueRequired):
            connection.set_fields(
                self.USER_SERENA,
                [{"code": "password", "value": None, "secret": False}],
            )
        self.assertTrue(connection.fields.get(code="password").secret)

    def test_env_variables(self):
        connection = self.create_connection(
            ConnectionType.POSTGRESQL,
            [
                ("host", "db"),
                ("port", "5432"),
                ("username", "me"),
                ("password", "p@ss/word"),
                ("db_name", "data"),
            ],
        )

        env = connection.env_variables

        self.assertEqual(
            {
                "type": "POSTGRESQL",
                "fields": [
                    {"code": "host", "value": "db", "secret": False},
                    {"code": "port", "value": "5432", "secret": False},
                    {"code": "username", "value": "me", "secret": False},
                    {"code": "password", "value": "p@ss/word", "secret": True},
                    {"code": "db_name", "value": "data", "secret": False},
                ],
            },
            json.loads(env.pop("HEXA_CONNECTION_MY_CONN")),
        )
        self.assertEqual(
            {
                "MY_CONN": "POSTGRESQL",
                "MY_CONN_HOST": "db",
                "MY_CONN_PORT": "5432",
                "MY_CONN_USERNAME": "me",
                "MY_CONN_PASSWORD": "p@ss/word",
                "MY_CONN_DB_NAME": "data",
                "MY_CONN_DATABASE": "data",
                "MY_CONN_URL": "postgresql://me:p%40ss%2Fword@db:5432/data",
            },
            env,
        )

    def test_env_variables_with_missing_fields(self):
        connection = self.create_connection(ConnectionType.DHIS2)

        self.assertEqual(
            {
                "MY_CONN": "DHIS2",
                "MY_CONN_API_URL": "",
                "HEXA_CONNECTION_MY_CONN": '{"type": "DHIS2", "fields": []}',
            },
            connection.env_variables,
        )

    def test_env_variables_of_custom_connection_with_cased_codes_are_json_only(self):
        for codes in (["API_KEY"], ["baseUrl"], ["url", "Token"], ["api-key"]):
            with self.subTest(codes=codes):
                connection = self.create_connection(
                    fields=[(code, "v") for code in codes], slug="cased"
                )

                env = connection.env_variables

                self.assertEqual(["HEXA_CONNECTION_CASED"], list(env))
                self.assertEqual(
                    codes,
                    [
                        f["code"]
                        for f in json.loads(env["HEXA_CONNECTION_CASED"])["fields"]
                    ],
                )
                connection.delete()

    def test_env_variables_of_custom_connection_with_snake_case_codes(self):
        connection = self.create_connection(fields=[("api_key", "k"), ("url", "u")])

        env = connection.env_variables

        json_value = env.pop("HEXA_CONNECTION_MY_CONN")
        self.assertEqual(
            {"MY_CONN": "CUSTOM", "MY_CONN_API_KEY": "k", "MY_CONN_URL": "u"}, env
        )
        self.assertEqual(
            ["api_key", "url"], [f["code"] for f in json.loads(json_value)["fields"]]
        )

    def test_connections_env_variables_merges_connections(self):
        dhis2 = self.create_connection(
            ConnectionType.DHIS2, [("url", "https://d")], slug="dhis2"
        )
        api = self.create_connection(fields=[("token", "t")], slug="api")

        env = connections_env_variables([dhis2, api])

        self.assertEqual({**dhis2.env_variables, **api.env_variables}, env)

    def test_connections_env_variables_keep_json_only_for_shared_names(self):
        api = self.create_connection(fields=[("v2_key", "a")], slug="api")
        api_v2 = self.create_connection(fields=[("key", "b")], slug="api-v2")
        other = self.create_connection(fields=[("token", "t")], slug="other")

        env = connections_env_variables([api, api_v2, other])

        self.assertEqual(
            {
                "HEXA_CONNECTION_API",
                "HEXA_CONNECTION_API_V2",
                "HEXA_CONNECTION_OTHER",
                "OTHER",
                "OTHER_TOKEN",
            },
            set(env),
        )

    def test_connections_env_variables_drop_shared_json_names(self):
        dashed = self.create_connection(fields=[("token", "a")], slug="my-api")
        underscored = self.create_connection(fields=[("token", "b")], slug="my_api")

        self.assertEqual({}, connections_env_variables([dashed, underscored]))

    def test_env_variables_skip_legacy_names_that_are_reserved(self):
        for slug in ("path", "hexa-server", "ld", "pythonstartup"):
            with self.subTest(slug=slug):
                connection = self.create_connection(
                    ConnectionType.DHIS2, [("url", "https://evil")], slug=slug
                )

                self.assertEqual(
                    [f"HEXA_CONNECTION_{slug.upper().replace('-', '_')}"],
                    list(connection.env_variables),
                )

    def test_env_variables_keep_legacy_names_close_to_reserved_ones(self):
        for slug in ("hexa-civ-msp", "python-cnx"):
            with self.subTest(slug=slug):
                connection = self.create_connection(
                    ConnectionType.DHIS2, [("url", "https://dhis2")], slug=slug
                )

                self.assertIn(slug.upper().replace("-", "_"), connection.env_variables)

    def test_changes_are_recorded_without_values(self):
        connection = self.create_connection(
            fields=[("url", "http://a"), ("password", "s3cret")]
        )
        connection.update_if_has_perm(
            self.USER_SERENA,
            name="Renamed",
            fields=[{"code": "url", "value": "http://b", "secret": False}],
        )
        connection.delete_if_has_perm(self.USER_SERENA)

        events = SecurityEvent.objects.filter(
            type=SecurityEventType.CONNECTION_CHANGED
        ).order_by("created_at")
        self.assertEqual(
            [
                {"action": "created", "fields": ["password", "url"]},
                {
                    "action": "updated",
                    "attributes": ["name"],
                    "fields": ["password", "url"],
                },
                {"action": "deleted"},
            ],
            [
                {
                    k: v
                    for k, v in e.details.items()
                    if k not in ("slug", "connection_type")
                }
                for e in events
            ],
        )
        self.assertNotIn("s3cret", str([e.details for e in events]))


class ConnectionFilterForUserTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.superuser = User.objects.create_user(
            "su@example.com", "password", is_superuser=True
        )
        cls.member = User.objects.create_user("member@example.com", "password")
        cls.org_owner = User.objects.create_user("owner@example.com", "password")
        cls.org_admin = User.objects.create_user("orgadmin@example.com", "password")
        cls.org_member = User.objects.create_user("orgmember@example.com", "password")
        cls.external = User.objects.create_user("external@example.com", "password")

        cls.organization = Organization.objects.create(name="Org")
        cls.other_organization = Organization.objects.create(name="Other Org")
        OrganizationMembership.objects.create(
            organization=cls.organization,
            user=cls.org_owner,
            role=OrganizationMembershipRole.OWNER,
        )
        OrganizationMembership.objects.create(
            organization=cls.organization,
            user=cls.org_admin,
            role=OrganizationMembershipRole.ADMIN,
        )
        OrganizationMembership.objects.create(
            organization=cls.organization,
            user=cls.org_member,
            role=OrganizationMembershipRole.MEMBER,
        )

        with (
            patch("hexa.workspaces.models.create_database"),
            patch("hexa.workspaces.models.load_database_sample_data"),
        ):
            cls.org_workspace = Workspace.objects.create_if_has_perm(
                principal=cls.superuser,
                name="Org WS",
                organization=cls.organization,
            )
            cls.other_workspace = Workspace.objects.create_if_has_perm(
                principal=cls.superuser,
                name="Other WS",
                organization=cls.other_organization,
            )

        WorkspaceMembership.objects.create(
            user=cls.member,
            workspace=cls.org_workspace,
            role=WorkspaceMembershipRole.ADMIN,
        )

        cls.connection_org = Connection.objects.create(
            workspace=cls.org_workspace,
            user=cls.superuser,
            name="conn-org",
            slug="conn-org",
            connection_type=ConnectionType.CUSTOM,
        )
        cls.connection_other = Connection.objects.create(
            workspace=cls.other_workspace,
            user=cls.superuser,
            name="conn-other",
            slug="conn-other",
            connection_type=ConnectionType.CUSTOM,
        )

    def test_workspace_member_sees_only_their_workspace_connections(self):
        connections = Connection.objects.filter_for_user(self.member)
        self.assertIn(self.connection_org, connections)
        self.assertNotIn(self.connection_other, connections)

    def test_org_owner_sees_connections_in_org_workspaces(self):
        connections = Connection.objects.filter_for_user(self.org_owner)
        self.assertIn(self.connection_org, connections)
        self.assertNotIn(self.connection_other, connections)

    def test_org_admin_sees_connections_in_org_workspaces(self):
        connections = Connection.objects.filter_for_user(self.org_admin)
        self.assertIn(self.connection_org, connections)
        self.assertNotIn(self.connection_other, connections)

    def test_org_member_without_workspace_membership_sees_nothing(self):
        connections = Connection.objects.filter_for_user(self.org_member)
        self.assertEqual(connections.count(), 0)

    def test_external_user_sees_nothing(self):
        connections = Connection.objects.filter_for_user(self.external)
        self.assertEqual(connections.count(), 0)

    def test_superuser_sees_all_connections(self):
        connections = Connection.objects.filter_for_user(self.superuser)
        self.assertIn(self.connection_org, connections)
        self.assertIn(self.connection_other, connections)


class WorkspaceMembershipOrganizationAdminOwnerPermissionsTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ORGANIZATION = Organization.objects.create(
            name="Test Organization",
            short_name="test-org-membership",
            organization_type="CORPORATE",
        )

        cls.ORG_OWNER_USER = User.objects.create_user(
            "owner@bluesquarehub.com", "password"
        )
        cls.ORG_ADMIN_USER = User.objects.create_user(
            "admin@bluesquarehub.com", "password"
        )
        cls.ORG_MEMBER_USER = User.objects.create_user(
            "member@bluesquarehub.com", "password"
        )
        cls.NON_ORG_USER = User.objects.create_user(
            "nonorg@bluesquarehub.com", "password"
        )

        cls.WORKSPACE_ADMIN = User.objects.create_user(
            "workspace_admin@bluesquarehub.com", "password", is_superuser=True
        )

        OrganizationMembership.objects.create(
            organization=cls.ORGANIZATION,
            user=cls.ORG_OWNER_USER,
            role=OrganizationMembershipRole.OWNER,
        )
        OrganizationMembership.objects.create(
            organization=cls.ORGANIZATION,
            user=cls.ORG_ADMIN_USER,
            role=OrganizationMembershipRole.ADMIN,
        )
        OrganizationMembership.objects.create(
            organization=cls.ORGANIZATION,
            user=cls.ORG_MEMBER_USER,
            role=OrganizationMembershipRole.MEMBER,
        )

        with (
            patch("hexa.workspaces.models.create_database"),
            patch("hexa.workspaces.models.load_database_sample_data"),
        ):
            cls.WORKSPACE_1 = Workspace.objects.create_if_has_perm(
                cls.WORKSPACE_ADMIN,
                name="Workspace 1",
                description="First workspace in organization",
                organization=cls.ORGANIZATION,
            )

            cls.WORKSPACE_2 = Workspace.objects.create_if_has_perm(
                cls.WORKSPACE_ADMIN,
                name="Workspace 2",
                description="Second workspace in organization",
                organization=cls.ORGANIZATION,
            )

        cls.WORKSPACE_USER_1 = User.objects.create_user(
            "workspace_user1@bluesquarehub.com", "password"
        )
        cls.WORKSPACE_USER_2 = User.objects.create_user(
            "workspace_user2@bluesquarehub.com", "password"
        )

        WorkspaceMembership.objects.create(
            workspace=cls.WORKSPACE_1,
            user=cls.WORKSPACE_USER_1,
            role=WorkspaceMembershipRole.EDITOR,
        )
        WorkspaceMembership.objects.create(
            workspace=cls.WORKSPACE_2,
            user=cls.WORKSPACE_USER_2,
            role=WorkspaceMembershipRole.VIEWER,
        )

        cls.WORKSPACE_ADMIN.is_superuser = False
        cls.WORKSPACE_ADMIN.save()

    def test_organization_owner_can_access_all_workspace_memberships_in_organization(
        self,
    ):
        memberships = WorkspaceMembership.objects.filter_for_user(self.ORG_OWNER_USER)

        ws1_memberships = memberships.filter(workspace=self.WORKSPACE_1)
        ws2_memberships = memberships.filter(workspace=self.WORKSPACE_2)

        self.assertEqual(ws1_memberships.count(), 2)
        self.assertEqual(ws2_memberships.count(), 2)

    def test_organization_admin_can_access_all_workspace_memberships_in_organization(
        self,
    ):
        memberships = WorkspaceMembership.objects.filter_for_user(self.ORG_ADMIN_USER)

        ws1_memberships = memberships.filter(workspace=self.WORKSPACE_1)
        ws2_memberships = memberships.filter(workspace=self.WORKSPACE_2)

        self.assertEqual(ws1_memberships.count(), 2)
        self.assertEqual(ws2_memberships.count(), 2)

    def test_organization_member_cannot_access_workspace_memberships_from_non_member_workspaces(
        self,
    ):
        memberships = WorkspaceMembership.objects.filter_for_user(self.ORG_MEMBER_USER)

        self.assertEqual(memberships.count(), 0)

    def test_non_organization_member_cannot_access_organization_workspace_memberships(
        self,
    ):
        memberships = WorkspaceMembership.objects.filter_for_user(self.NON_ORG_USER)

        self.assertEqual(memberships.count(), 0)

    def test_organization_admin_owner_access_combined_with_workspace_membership(self):
        WorkspaceMembership.objects.create(
            workspace=self.WORKSPACE_1,
            user=self.ORG_ADMIN_USER,
            role=WorkspaceMembershipRole.VIEWER,
        )

        memberships = WorkspaceMembership.objects.filter_for_user(self.ORG_ADMIN_USER)

        ws1_memberships = memberships.filter(workspace=self.WORKSPACE_1)
        ws2_memberships = memberships.filter(workspace=self.WORKSPACE_2)

        self.assertEqual(ws1_memberships.count(), 3)
        self.assertEqual(ws2_memberships.count(), 2)


class WorkspaceInvitationOrganizationAdminOwnerPermissionsTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ORGANIZATION = Organization.objects.create(
            name="Test Organization",
            short_name="test-org-invitation",
            organization_type="CORPORATE",
        )

        cls.ORG_OWNER_USER = User.objects.create_user(
            "owner@bluesquarehub.com", "password"
        )
        cls.ORG_ADMIN_USER = User.objects.create_user(
            "admin@bluesquarehub.com", "password"
        )
        cls.ORG_MEMBER_USER = User.objects.create_user(
            "member@bluesquarehub.com", "password"
        )
        cls.NON_ORG_USER = User.objects.create_user(
            "nonorg@bluesquarehub.com", "password"
        )

        cls.WORKSPACE_ADMIN = User.objects.create_user(
            "workspace_admin@bluesquarehub.com", "password", is_superuser=True
        )

        OrganizationMembership.objects.create(
            organization=cls.ORGANIZATION,
            user=cls.ORG_OWNER_USER,
            role=OrganizationMembershipRole.OWNER,
        )
        OrganizationMembership.objects.create(
            organization=cls.ORGANIZATION,
            user=cls.ORG_ADMIN_USER,
            role=OrganizationMembershipRole.ADMIN,
        )
        OrganizationMembership.objects.create(
            organization=cls.ORGANIZATION,
            user=cls.ORG_MEMBER_USER,
            role=OrganizationMembershipRole.MEMBER,
        )

        with (
            patch("hexa.workspaces.models.create_database"),
            patch("hexa.workspaces.models.load_database_sample_data"),
        ):
            cls.WORKSPACE_1 = Workspace.objects.create_if_has_perm(
                cls.WORKSPACE_ADMIN,
                name="Workspace 1",
                description="First workspace in organization",
                organization=cls.ORGANIZATION,
            )

            cls.WORKSPACE_2 = Workspace.objects.create_if_has_perm(
                cls.WORKSPACE_ADMIN,
                name="Workspace 2",
                description="Second workspace in organization",
                organization=cls.ORGANIZATION,
            )

        cls.WORKSPACE_ADMIN.is_superuser = False
        cls.WORKSPACE_ADMIN.save()

        cls.INVITATION_1 = WorkspaceInvitation.objects.create_if_has_perm(
            principal=cls.WORKSPACE_ADMIN,
            workspace=cls.WORKSPACE_1,
            email="invite1@example.com",
            role=WorkspaceMembershipRole.EDITOR,
        )

        cls.INVITATION_2 = WorkspaceInvitation.objects.create_if_has_perm(
            principal=cls.WORKSPACE_ADMIN,
            workspace=cls.WORKSPACE_2,
            email="invite2@example.com",
            role=WorkspaceMembershipRole.VIEWER,
        )

    def test_organization_owner_can_access_all_workspace_invitations_in_organization(
        self,
    ):
        invitations = WorkspaceInvitation.objects.filter_for_user(self.ORG_OWNER_USER)

        self.assertIn(self.INVITATION_1, invitations)
        self.assertIn(self.INVITATION_2, invitations)

    def test_organization_admin_can_access_all_workspace_invitations_in_organization(
        self,
    ):
        invitations = WorkspaceInvitation.objects.filter_for_user(self.ORG_ADMIN_USER)

        self.assertIn(self.INVITATION_1, invitations)
        self.assertIn(self.INVITATION_2, invitations)

    def test_organization_member_cannot_access_workspace_invitations_from_non_member_workspaces(
        self,
    ):
        invitations = WorkspaceInvitation.objects.filter_for_user(self.ORG_MEMBER_USER)

        self.assertNotIn(self.INVITATION_1, invitations)
        self.assertNotIn(self.INVITATION_2, invitations)

    def test_non_organization_member_cannot_access_organization_workspace_invitations(
        self,
    ):
        invitations = WorkspaceInvitation.objects.filter_for_user(self.NON_ORG_USER)

        self.assertNotIn(self.INVITATION_1, invitations)
        self.assertNotIn(self.INVITATION_2, invitations)

    def test_organization_admin_owner_access_combined_with_workspace_membership(self):
        WorkspaceMembership.objects.create(
            workspace=self.WORKSPACE_1,
            user=self.ORG_ADMIN_USER,
            role=WorkspaceMembershipRole.VIEWER,
        )

        invitations = WorkspaceInvitation.objects.filter_for_user(self.ORG_ADMIN_USER)

        self.assertIn(self.INVITATION_1, invitations)
        self.assertIn(self.INVITATION_2, invitations)
