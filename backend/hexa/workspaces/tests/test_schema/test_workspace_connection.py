from unittest.mock import ANY, MagicMock, patch

from django.conf import settings
from django.core.signing import Signer

from hexa.core.test import GraphQLTestCase
from hexa.notebooks.models import NotebookSession
from hexa.pipelines.models import Pipeline, PipelineRunState, PipelineRunTrigger
from hexa.user_management.models import User
from hexa.workspaces.authentication import NotebookToken, WorkspaceToken
from hexa.workspaces.models import (
    Connection,
    ConnectionType,
    WorkspaceMembership,
    WorkspaceMembershipRole,
)
from hexa.workspaces.tests.testutils import create_workspace

CONNECTION_FIELDS_QUERY = """
    query connection($id: UUID!) {
        connection(id: $id) {
            fields {
                code
                value
            }
        }
    }
"""


class ConnectionTest(GraphQLTestCase):
    USER_SABRINA = None
    USER_ADMIN = None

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
        cls.USER_VIEWER = User.objects.create_user(
            "viewer@bluesquarehub.com",
            "standardpassword",
        )
        cls.USER_ADMIN = User.objects.create_user(
            "admin@bluesquarehub.com", "standardpassword", is_superuser=True
        )

        cls.WORKSPACE = create_workspace(
            cls.USER_ADMIN,
            name="Senegal Workspace",
            description="This is a workspace for Senegal",
            countries=[{"code": "AL"}],
        )

        cls.WORKSPACE_MEMBERSHIP_SABRINA = WorkspaceMembership.objects.create(
            workspace=cls.WORKSPACE,
            user=cls.USER_SABRINA,
            role=WorkspaceMembershipRole.ADMIN,
        )
        cls.WORKSPACE_MEMBERSHIP_REBECCA = WorkspaceMembership.objects.create(
            workspace=cls.WORKSPACE,
            user=cls.USER_REBECCA,
            role=WorkspaceMembershipRole.EDITOR,
        )
        cls.WORKSPACE_MEMBERSHIP_VIEWER = WorkspaceMembership.objects.create(
            workspace=cls.WORKSPACE,
            user=cls.USER_VIEWER,
            role=WorkspaceMembershipRole.VIEWER,
        )
        cls.WORKSPACE_CONNECTION = Connection.objects.create_if_has_perm(
            cls.USER_SABRINA,
            cls.WORKSPACE,
            name="DB",
            description="Connection's description",
            connection_type=ConnectionType.POSTGRESQL,
        )

        cls.WORKSPACE_2 = create_workspace(
            cls.USER_ADMIN,
            name="Burundi Workspace",
            description="This is a workspace for Burundi",
            countries=[{"code": "AD"}],
        )

        cls.WORKSPACE_CONNECTION_2 = Connection.objects.create_if_has_perm(
            cls.USER_ADMIN,
            cls.WORKSPACE_2,
            name="DB",
            description="Connection's description",
            connection_type=ConnectionType.CUSTOM,
        )

    def test_create_connection_non_member(self):
        self.client.force_login(self.USER_SABRINA)
        r = self.run_query(
            """
            mutation createConnection($input:CreateConnectionInput!) {
                createConnection(input: $input) {
                    success
                    connection {
                        id
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "workspaceSlug": str(self.WORKSPACE_2.slug),
                    "name": "Connection",
                    "type": ConnectionType.CUSTOM,
                }
            },
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["WORKSPACE_NOT_FOUND"],
                "connection": None,
            },
            r["data"]["createConnection"],
        )

    def test_create_connection_permission_denied(self):
        self.client.force_login(self.USER_VIEWER)
        r = self.run_query(
            """
            mutation createConnection($input:CreateConnectionInput!) {
                createConnection(input: $input) {
                    success
                    connection {
                        id
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "workspaceSlug": str(self.WORKSPACE.slug),
                    "name": "Connection",
                    "type": ConnectionType.CUSTOM,
                }
            },
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["PERMISSION_DENIED"],
                "connection": None,
            },
            r["data"]["createConnection"],
        )

    def test_create_connection_invalid_fields(self):
        self.client.force_login(self.USER_SABRINA)
        r = self.run_query(
            """
            mutation createConnection($input:CreateConnectionInput!) {
                createConnection(input: $input) {
                    success
                    connection {
                        name
                        slug
                        type
                        fields {
                            code
                            value
                            secret
                        }
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "workspaceSlug": str(self.WORKSPACE.slug),
                    "name": "Connection",
                    "slug": "con",
                    "type": ConnectionType.CUSTOM,
                    "fields": [
                        {
                            "code": "this is an invalid field",
                            "value": "http://localhost",
                            "secret": False,
                        },
                        {
                            "code": "password",
                            "value": "pA$$",
                            "secret": True,
                        },
                    ],
                }
            },
        )

        self.assertEqual(
            {"success": False, "connection": None, "errors": ["INVALID_SLUG"]},
            r["data"]["createConnection"],
        )
        with self.assertRaises(Connection.DoesNotExist):
            Connection.objects.get(slug="con")

    def test_create_connection(self):
        self.client.force_login(self.USER_SABRINA)
        r = self.run_query(
            """
            mutation createConnection($input:CreateConnectionInput!) {
                createConnection(input: $input) {
                    success
                    connection {
                        name
                        slug
                        type
                        fields {
                            code
                            value
                            secret
                        }
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "workspaceSlug": str(self.WORKSPACE.slug),
                    "name": "Connection",
                    "slug": "con",
                    "type": ConnectionType.CUSTOM,
                    "fields": [
                        {
                            "code": "url",
                            "value": "http://localhost",
                            "secret": False,
                        },
                        {
                            "code": "password",
                            "value": "pA$$",
                            "secret": True,
                        },
                    ],
                }
            },
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "connection": {
                    "name": "Connection",
                    "slug": "con",
                    "type": "CUSTOM",
                    "fields": [
                        {
                            "code": "url",
                            "secret": False,
                            "value": "http://localhost",
                        },
                        {
                            "code": "password",
                            "secret": True,
                            "value": None,
                        },
                    ],
                },
            },
            r["data"]["createConnection"],
        )

    @patch("hexa.workspaces.schema.mutations.track")
    def test_create_connection_tracks_event(self, mock_track):
        self.client.force_login(self.USER_SABRINA)
        r = self.run_query(
            """
            mutation createConnection($input:CreateConnectionInput!) {
                createConnection(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "workspaceSlug": str(self.WORKSPACE.slug),
                    "name": "DHIS2 Prod",
                    "slug": "dhis2-prod",
                    "type": ConnectionType.DHIS2,
                    "fields": [
                        {
                            "code": "url",
                            "value": "https://dhis2.example.org",
                            "secret": False,
                        }
                    ],
                }
            },
        )
        self.assertEqual(
            {"success": True, "errors": []},
            r["data"]["createConnection"],
        )
        mock_track.assert_called_once_with(
            ANY,
            "workspaces.connection_created",
            {
                "workspace": self.WORKSPACE.slug,
                "connection_type": ConnectionType.DHIS2,
            },
        )

    @patch("hexa.workspaces.schema.mutations.track")
    def test_create_connection_permission_denied_does_not_track(self, mock_track):
        self.client.force_login(self.USER_VIEWER)
        r = self.run_query(
            """
            mutation createConnection($input:CreateConnectionInput!) {
                createConnection(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "workspaceSlug": str(self.WORKSPACE.slug),
                    "name": "Denied Connection",
                    "type": ConnectionType.CUSTOM,
                }
            },
        )
        self.assertEqual(
            {"success": False, "errors": ["PERMISSION_DENIED"]},
            r["data"]["createConnection"],
        )
        mock_track.assert_not_called()

    def test_update_connection(self):
        self.client.force_login(self.USER_SABRINA)
        self.WORKSPACE_CONNECTION.set_fields(
            self.USER_SABRINA,
            [
                {
                    "code": "url",
                    "value": "http://localhost",
                    "secret": False,
                },
                {
                    "code": "password",
                    "value": "pA$$",
                    "secret": True,
                },
            ],
        )
        r = self.run_query(
            """
            mutation updateConnection($input:UpdateConnectionInput!) {
                updateConnection(input: $input) {
                    success
                    connection {
                        name
                        description
                        fields {
                            code
                            value
                            secret
                        }
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "id": str(self.WORKSPACE_CONNECTION.id),
                    "name": "DB (updated)",
                    "fields": [
                        {
                            "code": "url",
                            "value": "http://otherhost",
                            "secret": True,
                        },
                    ],
                }
            },
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "connection": {
                    "name": "DB (updated)",
                    "description": "Connection's description",
                    "fields": [{"code": "url", "secret": True, "value": None}],
                },
            },
            r["data"]["updateConnection"],
        )

    def test_secret_field_no_value_for_viewer(self):
        self.client.force_login(self.USER_VIEWER)
        self.WORKSPACE_CONNECTION.set_fields(
            self.USER_SABRINA,
            [
                {
                    "code": "url",
                    "value": "http://localhost",
                    "secret": False,
                },
                {
                    "code": "password",
                    "value": "pA$$",
                    "secret": True,
                },
            ],
        )
        r = self.run_query(
            """
            query getConnection($connectionId: UUID!) {
                connection(id: $connectionId) {
                    fields {
                        code
                        value
                        secret
                    }
                    
                }
            }
            """,
            {
                "connectionId": str(self.WORKSPACE_CONNECTION.id),
            },
        )
        self.assertEqual(
            {
                "connection": {
                    "fields": [
                        {
                            "code": "url",
                            "value": "http://localhost",
                            "secret": False,
                        },
                        {
                            "code": "password",
                            "value": None,
                            "secret": True,
                        },
                    ]
                },
            },
            r["data"],
        )

    def test_update_connection_viewer_permission_denied(self):
        self.WORKSPACE_CONNECTION.set_fields(
            self.USER_SABRINA,
            [
                {
                    "code": "url",
                    "value": "http://localhost",
                    "secret": False,
                },
                {
                    "code": "password",
                    "value": "pa$$",
                    "secret": True,
                },
            ],
        )

        self.client.force_login(self.USER_VIEWER)
        r = self.run_query(
            """
            mutation updateConnection($input:UpdateConnectionInput!) {
                updateConnection(input: $input) {
                    success
                    connection {
                        name
                        description
                        fields {
                            code
                            value
                            secret
                        }
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "id": str(self.WORKSPACE_CONNECTION.id),
                    "name": "DB (updated)",
                    "fields": [
                        {
                            "code": "password",
                            "value": "newPass",
                            "secret": False,
                        },
                    ],
                }
            },
        )
        self.assertEqual(
            {
                "connection": None,
                "success": False,
                "errors": ["PERMISSION_DENIED"],
            },
            r["data"]["updateConnection"],
        )

    def test_create_connection_optional_values_omitted(self):
        self.client.force_login(self.USER_SABRINA)
        r = self.run_query(
            """
            mutation createConnection($input:CreateConnectionInput!) {
                createConnection(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "workspaceSlug": self.WORKSPACE.slug,
                    "name": "Public bucket",
                    "type": ConnectionType.S3,
                    "fields": [
                        {"code": "bucket_name", "value": "bucket", "secret": False},
                        {"code": "access_key_id", "secret": False},
                        {"code": "access_key_secret", "secret": True},
                    ],
                }
            },
        )
        self.assertEqual({"success": True, "errors": []}, r["data"]["createConnection"])
        connection = self.WORKSPACE.connections.get(name="Public bucket")
        self.assertEqual(
            {"bucket_name": "bucket", "access_key_id": "", "access_key_secret": ""},
            {f.code: f.value for f in connection.fields.all()},
        )

    def test_update_connection_omitted_value_keeps_stored_one(self):
        self.WORKSPACE_CONNECTION.set_fields(
            self.USER_SABRINA,
            [{"code": "password", "value": "stored", "secret": True}],
        )
        self.client.force_login(self.USER_SABRINA)
        r = self.run_query(
            """
            mutation updateConnection($input:UpdateConnectionInput!) {
                updateConnection(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "id": str(self.WORKSPACE_CONNECTION.id),
                    "fields": [{"code": "password", "secret": True}],
                }
            },
        )
        self.assertEqual({"success": True, "errors": []}, r["data"]["updateConnection"])
        self.assertEqual(
            "stored", self.WORKSPACE_CONNECTION.fields.get(code="password").value
        )

    def test_create_connection_invalid_slug(self):
        self.client.force_login(self.USER_SABRINA)
        r = self.run_query(
            """
            mutation createConnection($input:CreateConnectionInput!) {
                createConnection(input: $input) {
                    success
                    connection {
                        name
                        slug
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "workspaceSlug": str(self.WORKSPACE.slug),
                    "name": "Connection",
                    "slug": "con?'-",
                    "type": ConnectionType.CUSTOM,
                }
            },
        )
        self.assertEqual(
            {"success": False, "errors": ["INVALID_SLUG"], "connection": None},
            r["data"]["createConnection"],
        )

    def test_create_connection_no_slug(self):
        self.client.force_login(self.USER_SABRINA)
        r = self.run_query(
            """
            mutation createConnection($input:CreateConnectionInput!) {
                createConnection(input: $input) {
                    success
                    connection {
                        name
                        slug
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "workspaceSlug": str(self.WORKSPACE.slug),
                    "name": "Connection",
                    "type": ConnectionType.CUSTOM,
                }
            },
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "connection": {"name": "Connection", "slug": "connection"},
            },
            r["data"]["createConnection"],
        )

    def test_get_connection_by_slug(self):
        self.client.force_login(self.USER_SABRINA)
        self.WORKSPACE_CONNECTION.set_fields(
            self.USER_SABRINA,
            [
                {
                    "code": "url",
                    "value": "http://localhost",
                    "secret": False,
                },
                {
                    "code": "password",
                    "value": "pA$$",
                    "secret": True,
                },
            ],
        )
        r = self.run_query(
            """
            query getConnectionBySlug($workspaceSlug: String!, $connectionSlug: String!) {
                connectionBySlug(workspaceSlug:$workspaceSlug, connectionSlug: $connectionSlug) {
                    fields {
                        code
                        value
                        secret
                    }
                    
                }
            }
            """,
            {
                "workspaceSlug": self.WORKSPACE.slug,
                "connectionSlug": self.WORKSPACE_CONNECTION.slug,
            },
        )
        self.assertEqual(
            {
                "connectionBySlug": {
                    "fields": [
                        {
                            "code": "url",
                            "value": "http://localhost",
                            "secret": False,
                        },
                        {
                            "code": "password",
                            "value": None,
                            "secret": True,
                        },
                    ]
                },
            },
            r["data"],
        )

    def set_secret_fields(self):
        self.WORKSPACE_CONNECTION.set_fields(
            self.USER_SABRINA,
            [
                {"code": "url", "value": "http://localhost", "secret": False},
                {"code": "password", "value": "pA$$", "secret": True},
            ],
        )

    def query_fields(self, headers={}):
        r = self.query_connection(headers)
        return {f["code"]: f["value"] for f in r["data"]["connection"]["fields"]}

    def query_connection(self, headers={}):
        return self.run_query(
            CONNECTION_FIELDS_QUERY,
            {"id": str(self.WORKSPACE_CONNECTION.id)},
            headers=headers,
        )

    def workspace_token_headers(self, user, membership):
        token = WorkspaceToken.issue(
            user=user, workspace=self.WORKSPACE, membership=membership
        )
        return {"HTTP_AUTHORIZATION": f"Bearer {token.sign()}"}

    def test_secret_value_from_workspace_token_raises_where_to_find_it(self):
        self.set_secret_fields()

        r = self.query_connection(
            self.workspace_token_headers(
                self.USER_SABRINA, self.WORKSPACE_MEMBERSHIP_SABRINA
            )
        )

        fields = {f["code"]: f["value"] for f in r["data"]["connection"]["fields"]}
        self.assertEqual({"url": "http://localhost", "password": None}, fields)
        self.assertEqual(1, len(r["errors"]))
        self.assertEqual(
            "SECRET_VALUE_UNAVAILABLE", r["errors"][0]["extensions"]["code"]
        )
        self.assertIn("workspace.yaml", r["errors"][0]["message"])

    def test_secret_value_hidden_from_session_without_error(self):
        self.set_secret_fields()
        self.client.force_login(self.USER_SABRINA)

        r = self.query_connection()

        self.assertNotIn("errors", r)
        fields = {f["code"]: f["value"] for f in r["data"]["connection"]["fields"]}
        self.assertEqual({"url": "http://localhost", "password": None}, fields)

    def test_readable_secrets_connection_gives_value_to_editors(self):
        self.set_secret_fields()
        self.client.force_login(self.USER_REBECCA)

        with self.settings(
            CONNECTION_SLUGS_WITH_READABLE_SECRETS=[self.WORKSPACE_CONNECTION.slug]
        ):
            fields = self.query_fields()

        self.assertEqual({"url": "http://localhost", "password": "pA$$"}, fields)

    def test_readable_secrets_connection_hides_value_from_viewers(self):
        self.set_secret_fields()
        self.client.force_login(self.USER_VIEWER)

        with self.settings(
            CONNECTION_SLUGS_WITH_READABLE_SECRETS=[self.WORKSPACE_CONNECTION.slug]
        ):
            fields = self.query_fields()

        self.assertEqual({"url": "http://localhost", "password": None}, fields)

    @patch("hexa.workspaces.authentication.server_ready", return_value=True)
    def test_secret_value_given_to_notebook_of_the_workspace(self, _):
        self.set_secret_fields()
        session, key = NotebookSession.objects.start(
            user=self.USER_SABRINA, workspace=self.WORKSPACE
        )
        token = NotebookToken(session, key)

        fields = self.query_fields({"HTTP_AUTHORIZATION": f"Bearer {token.sign()}"})

        self.assertEqual({"url": "http://localhost", "password": "pA$$"}, fields)

    def test_no_connection_has_readable_secrets_by_default(self):
        self.assertEqual([], settings.CONNECTION_SLUGS_WITH_READABLE_SECRETS)

    def test_secret_value_given_to_pipeline_run_of_the_workspace(self):
        self.set_secret_fields()
        pipeline = Pipeline.objects.create(workspace=self.WORKSPACE, code="p")
        pipeline.upload_new_version(
            self.USER_SABRINA, zipfile=b"", parameters=[], name="v1"
        )
        run = pipeline.run(
            self.USER_SABRINA, pipeline.last_version, PipelineRunTrigger.MANUAL, {}
        )
        run.state = PipelineRunState.RUNNING
        run.save()
        token = Signer().sign_object(str(run.access_token))

        fields = self.query_fields({"HTTP_AUTHORIZATION": f"Bearer {token}"})

        self.assertEqual({"url": "http://localhost", "password": "pA$$"}, fields)

    def test_update_connection_secret_to_plain_requires_value(self):
        self.client.force_login(self.USER_SABRINA)
        self.set_secret_fields()

        r = self.run_query(
            """
            mutation updateConnection($input: UpdateConnectionInput!) {
                updateConnection(input: $input) { success errors }
            }
            """,
            {
                "input": {
                    "id": str(self.WORKSPACE_CONNECTION.id),
                    "name": "Renamed",
                    "fields": [
                        {"code": "url", "value": "http://localhost", "secret": False},
                        {"code": "password", "value": None, "secret": False},
                    ],
                }
            },
        )

        self.assertEqual(
            {"success": False, "errors": ["SECRET_VALUE_REQUIRED"]},
            r["data"]["updateConnection"],
        )
        self.WORKSPACE_CONNECTION.refresh_from_db()
        self.assertEqual("DB", self.WORKSPACE_CONNECTION.name)

    def test_update_connection_not_found(self):
        self.client.force_login(self.USER_SABRINA)
        r = self.run_query(
            """
            mutation updateConnection($input: UpdateConnectionInput!) {
                updateConnection(input: $input) { success errors }
            }
            """,
            {"input": {"id": str(self.WORKSPACE_CONNECTION_2.id), "name": "x"}},
        )
        self.assertEqual(
            {"success": False, "errors": ["NOT_FOUND"]}, r["data"]["updateConnection"]
        )

    def test_get_connection_by_slug_not_found(self):
        self.client.force_login(self.USER_SABRINA)
        self.WORKSPACE_CONNECTION.set_fields(
            self.USER_SABRINA,
            [
                {
                    "code": "url",
                    "value": "http://localhost",
                    "secret": False,
                },
                {
                    "code": "password",
                    "value": "pA$$",
                    "secret": True,
                },
            ],
        )
        r = self.run_query(
            """
            query getConnectionBySlug($workspaceSlug: String!, $connectionSlug: String!) {
                connectionBySlug(workspaceSlug:$workspaceSlug, connectionSlug: $connectionSlug) {
                    fields {
                        code
                        value
                        secret
                    }
                    
                }
            }
            """,
            {"workspaceSlug": self.WORKSPACE.slug, "connectionSlug": "random_slug"},
        )
        self.assertEqual(
            {
                "connectionBySlug": None,
            },
            r["data"],
        )

    def test_update_connection_invalid_slug(self):
        self.client.force_login(self.USER_SABRINA)
        r = self.run_query(
            """
            mutation updateConnection($input:UpdateConnectionInput!) {
                updateConnection(input: $input) {
                    success
                    connection {
                        slug
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "id": str(self.WORKSPACE_CONNECTION.id),
                    "slug": "DB (updated)",
                }
            },
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["INVALID_SLUG"],
                "connection": None,
            },
            r["data"]["updateConnection"],
        )

    def test_update_connection_invalid_slug_rolls_back_fields(self):
        self.WORKSPACE_CONNECTION.set_fields(
            self.USER_SABRINA,
            [{"code": "password", "value": "old", "secret": True}],
        )
        self.client.force_login(self.USER_SABRINA)
        r = self.run_query(
            """
            mutation updateConnection($input: UpdateConnectionInput!) {
                updateConnection(input: $input) { success errors }
            }
            """,
            {
                "input": {
                    "id": str(self.WORKSPACE_CONNECTION.id),
                    "slug": "DB (updated)",
                    "fields": [{"code": "password", "value": "new", "secret": True}],
                }
            },
        )
        self.assertEqual(
            {"success": False, "errors": ["INVALID_SLUG"]},
            r["data"]["updateConnection"],
        )
        self.assertEqual(
            "old", self.WORKSPACE_CONNECTION.fields.get(code="password").value
        )

    def test_update_connection_permission_denied(self):
        self.client.force_login(self.USER_VIEWER)
        r = self.run_query(
            """
            mutation updateConnection($input:UpdateConnectionInput!) {
                updateConnection(input: $input) {
                    success
                    connection {
                        name
                    }
                    errors
                }
            }
            """,
            {
                "input": {
                    "id": str(self.WORKSPACE_CONNECTION.id),
                    "name": "DB (updated)",
                }
            },
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["PERMISSION_DENIED"],
                "connection": None,
            },
            r["data"]["updateConnection"],
        )

    def test_delete_connection_permission_denied(self):
        self.client.force_login(self.USER_VIEWER)
        r = self.run_query(
            """
            mutation deleteConnection($input:DeleteConnectionInput!) {
                deleteConnection(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "id": str(self.WORKSPACE_CONNECTION.id),
                }
            },
        )
        self.assertEqual(
            {
                "success": False,
                "errors": ["PERMISSION_DENIED"],
            },
            r["data"]["deleteConnection"],
        )

    def test_delete_connection(self):
        self.client.force_login(self.USER_SABRINA)
        r = self.run_query(
            """
            mutation deleteConnection($input:DeleteConnectionInput!) {
                deleteConnection(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "id": str(self.WORKSPACE_CONNECTION.id),
                }
            },
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
            },
            r["data"]["deleteConnection"],
        )


TEST_CONNECTION_MUTATION = """
    mutation testConnection($input: TestConnectionInput!) {
        testConnection(input: $input) {
            success
            errors
        }
    }
"""


class TestConnectionTest(GraphQLTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.USER_ADMIN = User.objects.create_user(
            "admin@bluesquarehub.com",
            "standardpassword",
            is_superuser=True,
        )
        cls.USER_EDITOR = User.objects.create_user(
            "editor@bluesquarehub.com",
            "standardpassword",
        )
        cls.USER_VIEWER = User.objects.create_user(
            "viewer@bluesquarehub.com",
            "standardpassword",
        )
        cls.USER_OUTSIDER = User.objects.create_user(
            "outsider@bluesquarehub.com",
            "standardpassword",
        )
        cls.WORKSPACE = create_workspace(
            cls.USER_ADMIN,
            name="Test Workspace",
            description="Workspace for testing connections",
            countries=[{"code": "AL"}],
        )
        WorkspaceMembership.objects.create(
            workspace=cls.WORKSPACE,
            user=cls.USER_EDITOR,
            role=WorkspaceMembershipRole.EDITOR,
        )
        WorkspaceMembership.objects.create(
            workspace=cls.WORKSPACE,
            user=cls.USER_VIEWER,
            role=WorkspaceMembershipRole.VIEWER,
        )

    def _build_input(self, connection_type, fields):
        return {
            "input": {
                "workspaceSlug": self.WORKSPACE.slug,
                "type": connection_type,
                "fields": fields,
            }
        }

    DHIS2_FIELDS = [
        {"code": "url", "value": "https://play.dhis2.org", "secret": False},
        {"code": "username", "value": "admin", "secret": False},
        {"code": "password", "value": "district", "secret": True},
    ]

    def test_test_connection_anonymous(self):
        r = self.run_query(
            TEST_CONNECTION_MUTATION,
            self._build_input("DHIS2", self.DHIS2_FIELDS),
        )
        self.assertIsNotNone(r.get("errors"))

    def test_test_connection_permission_denied_viewer(self):
        self.client.force_login(self.USER_VIEWER)
        r = self.run_query(
            TEST_CONNECTION_MUTATION,
            self._build_input("DHIS2", self.DHIS2_FIELDS),
        )
        self.assertEqual(False, r["data"]["testConnection"]["success"])
        self.assertEqual("PERMISSION_DENIED", r["data"]["testConnection"]["errors"])

    def test_test_connection_permission_denied_outsider(self):
        self.client.force_login(self.USER_OUTSIDER)
        r = self.run_query(
            TEST_CONNECTION_MUTATION,
            self._build_input("DHIS2", self.DHIS2_FIELDS),
        )
        self.assertEqual(False, r["data"]["testConnection"]["success"])
        self.assertEqual("NOT_FOUND", r["data"]["testConnection"]["errors"])

    def test_test_connection_unsupported_type(self):
        self.client.force_login(self.USER_EDITOR)
        r = self.run_query(
            TEST_CONNECTION_MUTATION,
            self._build_input(
                "CUSTOM",
                [
                    {"code": "url", "value": "https://example.com", "secret": False},
                ],
            ),
        )
        self.assertEqual(False, r["data"]["testConnection"]["success"])
        self.assertIn("not supported", r["data"]["testConnection"]["errors"])

    @patch("hexa.workspaces.connection_utils.DHIS2")
    def test_test_connection_dhis2_success(self, mock_dhis2_class):
        mock_client = MagicMock()
        mock_client.ping.return_value = True
        mock_client.me.return_value = {"username": "admin"}
        mock_dhis2_class.return_value = mock_client

        self.client.force_login(self.USER_EDITOR)
        r = self.run_query(
            TEST_CONNECTION_MUTATION,
            self._build_input("DHIS2", self.DHIS2_FIELDS),
        )
        self.assertEqual(
            {"success": True, "errors": None},
            r["data"]["testConnection"],
        )
        mock_dhis2_class.assert_called_once_with(
            url="https://play.dhis2.org", username="admin", password="district"
        )

    @patch("hexa.workspaces.connection_utils.DHIS2")
    def test_test_connection_dhis2_unreachable(self, mock_dhis2_class):
        mock_client = MagicMock()
        mock_client.ping.return_value = False
        mock_dhis2_class.return_value = mock_client

        self.client.force_login(self.USER_EDITOR)
        r = self.run_query(
            TEST_CONNECTION_MUTATION,
            self._build_input(
                "DHIS2",
                [
                    {
                        "code": "url",
                        "value": "https://bad-url.example",
                        "secret": False,
                    },
                    {"code": "username", "value": "admin", "secret": False},
                    {"code": "password", "value": "wrong", "secret": True},
                ],
            ),
        )
        self.assertEqual(False, r["data"]["testConnection"]["success"])
        self.assertIn("not reachable", r["data"]["testConnection"]["errors"])

    @patch("hexa.workspaces.connection_utils.DHIS2")
    def test_test_connection_dhis2_auth_failure(self, mock_dhis2_class):
        mock_client = MagicMock()
        mock_client.ping.return_value = True
        mock_client.me.side_effect = Exception("401 Unauthorized")
        mock_dhis2_class.return_value = mock_client

        self.client.force_login(self.USER_EDITOR)
        r = self.run_query(
            TEST_CONNECTION_MUTATION,
            self._build_input("DHIS2", self.DHIS2_FIELDS),
        )
        self.assertEqual(False, r["data"]["testConnection"]["success"])
        self.assertIn("401 Unauthorized", r["data"]["testConnection"]["errors"])

    @patch("hexa.workspaces.connection_utils.IASO")
    def test_test_connection_iaso_success(self, mock_iaso_class):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.json.return_value = {"user_name": "demo"}
        mock_client.api_client.get.return_value = mock_response
        mock_iaso_class.return_value = mock_client

        self.client.force_login(self.USER_EDITOR)
        r = self.run_query(
            TEST_CONNECTION_MUTATION,
            self._build_input(
                "IASO",
                [
                    {
                        "code": "url",
                        "value": "https://iaso.example.com",
                        "secret": False,
                    },
                    {"code": "username", "value": "demo", "secret": False},
                    {"code": "password", "value": "demo", "secret": True},
                ],
            ),
        )
        self.assertEqual(
            {"success": True, "errors": None},
            r["data"]["testConnection"],
        )

    @patch("hexa.workspaces.connection_utils.psycopg2")
    def test_test_connection_postgresql_success(self, mock_psycopg2):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value = mock_cursor
        mock_psycopg2.connect.return_value = mock_conn

        self.client.force_login(self.USER_EDITOR)
        r = self.run_query(
            TEST_CONNECTION_MUTATION,
            self._build_input(
                "POSTGRESQL",
                [
                    {"code": "host", "value": "localhost", "secret": False},
                    {"code": "port", "value": "5432", "secret": False},
                    {"code": "username", "value": "user", "secret": False},
                    {"code": "password", "value": "pass", "secret": True},
                    {"code": "db_name", "value": "testdb", "secret": False},
                ],
            ),
        )
        self.assertEqual(
            {"success": True, "errors": None},
            r["data"]["testConnection"],
        )
        mock_psycopg2.connect.assert_called_once_with(
            host="localhost",
            port=5432,
            user="user",
            password="pass",
            dbname="testdb",
            connect_timeout=10,
        )

    @patch("hexa.workspaces.connection_utils.psycopg2")
    def test_test_connection_postgresql_failure(self, mock_psycopg2):
        mock_psycopg2.connect.side_effect = Exception(
            "could not connect to server: Connection refused"
        )

        self.client.force_login(self.USER_EDITOR)
        r = self.run_query(
            TEST_CONNECTION_MUTATION,
            self._build_input(
                "POSTGRESQL",
                [
                    {"code": "host", "value": "badhost", "secret": False},
                    {"code": "port", "value": "5432", "secret": False},
                    {"code": "username", "value": "user", "secret": False},
                    {"code": "password", "value": "pass", "secret": True},
                    {"code": "db_name", "value": "testdb", "secret": False},
                ],
            ),
        )
        self.assertEqual(False, r["data"]["testConnection"]["success"])
        self.assertIn(
            "could not connect to server", r["data"]["testConnection"]["errors"]
        )

    @patch("hexa.workspaces.connection_utils.boto3")
    def test_test_connection_s3_success(self, mock_boto3):
        mock_client = MagicMock()
        mock_boto3.client.return_value = mock_client

        self.client.force_login(self.USER_EDITOR)
        r = self.run_query(
            TEST_CONNECTION_MUTATION,
            self._build_input(
                "S3",
                [
                    {"code": "access_key_id", "value": "AKIA...", "secret": True},
                    {"code": "access_key_secret", "value": "secret", "secret": True},
                    {"code": "bucket_name", "value": "my-bucket", "secret": False},
                ],
            ),
        )
        self.assertEqual(
            {"success": True, "errors": None},
            r["data"]["testConnection"],
        )
        mock_client.head_bucket.assert_called_once_with(Bucket="my-bucket")

    @patch("hexa.workspaces.connection_utils.boto3")
    def test_test_connection_optional_values_omitted(self, mock_boto3):
        self.client.force_login(self.USER_EDITOR)
        r = self.run_query(
            TEST_CONNECTION_MUTATION,
            self._build_input(
                "S3",
                [
                    {"code": "access_key_id", "secret": False},
                    {"code": "access_key_secret", "secret": True},
                    {"code": "bucket_name", "value": "my-bucket", "secret": False},
                ],
            ),
        )
        self.assertEqual(
            {"success": True, "errors": None},
            r["data"]["testConnection"],
        )
        mock_boto3.client.return_value.head_bucket.assert_called_once_with(
            Bucket="my-bucket"
        )

    @patch("hexa.workspaces.connection_utils.boto3")
    def test_test_connection_s3_failure(self, mock_boto3):
        mock_client = MagicMock()
        mock_client.head_bucket.side_effect = Exception("Access Denied")
        mock_boto3.client.return_value = mock_client

        self.client.force_login(self.USER_EDITOR)
        r = self.run_query(
            TEST_CONNECTION_MUTATION,
            self._build_input(
                "S3",
                [
                    {"code": "access_key_id", "value": "AKIA...", "secret": True},
                    {"code": "access_key_secret", "value": "secret", "secret": True},
                    {"code": "bucket_name", "value": "bad-bucket", "secret": False},
                ],
            ),
        )
        self.assertEqual(False, r["data"]["testConnection"]["success"])
        self.assertIn("Access Denied", r["data"]["testConnection"]["errors"])

    @patch("hexa.workspaces.connection_utils.gcs_storage")
    def test_test_connection_gcs_success(self, mock_gcs_storage):
        mock_client = MagicMock()
        mock_gcs_storage.Client.from_service_account_info.return_value = mock_client
        mock_bucket = MagicMock()
        mock_client.bucket.return_value = mock_bucket
        mock_bucket.list_blobs.return_value = []

        self.client.force_login(self.USER_EDITOR)
        r = self.run_query(
            TEST_CONNECTION_MUTATION,
            self._build_input(
                "GCS",
                [
                    {
                        "code": "service_account_key",
                        "value": '{"type": "service_account", "project_id": "test"}',
                        "secret": True,
                    },
                    {"code": "bucket_name", "value": "my-gcs-bucket", "secret": False},
                ],
            ),
        )
        self.assertEqual(
            {"success": True, "errors": None},
            r["data"]["testConnection"],
        )
        mock_client.bucket.assert_called_once_with("my-gcs-bucket")
        mock_bucket.list_blobs.assert_called_once_with(max_results=1, timeout=10)

    @patch("hexa.workspaces.connection_utils.gcs_storage")
    def test_test_connection_gcs_failure(self, mock_gcs_storage):
        mock_client = MagicMock()
        mock_gcs_storage.Client.from_service_account_info.return_value = mock_client
        mock_bucket = MagicMock()
        mock_client.bucket.return_value = mock_bucket
        mock_bucket.list_blobs.side_effect = Exception("403 Forbidden")

        self.client.force_login(self.USER_EDITOR)
        r = self.run_query(
            TEST_CONNECTION_MUTATION,
            self._build_input(
                "GCS",
                [
                    {
                        "code": "service_account_key",
                        "value": '{"type": "service_account", "project_id": "test"}',
                        "secret": True,
                    },
                    {"code": "bucket_name", "value": "bad-bucket", "secret": False},
                ],
            ),
        )
        self.assertEqual(False, r["data"]["testConnection"]["success"])
        self.assertIn("403 Forbidden", r["data"]["testConnection"]["errors"])


class TestEditedConnectionTest(GraphQLTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.USER_EDITOR = User.objects.create_user("editor@bluesquarehub.com", "pwd")
        cls.USER_VIEWER = User.objects.create_user("viewer@bluesquarehub.com", "pwd")
        cls.USER_OUTSIDER = User.objects.create_user("out@bluesquarehub.com", "pwd")
        admin = User.objects.create_user(
            "admin@bluesquarehub.com", "pwd", is_superuser=True
        )
        cls.WORKSPACE = create_workspace(
            admin, name="Test Workspace", description="", countries=[]
        )
        WorkspaceMembership.objects.create(
            workspace=cls.WORKSPACE,
            user=cls.USER_EDITOR,
            role=WorkspaceMembershipRole.EDITOR,
        )
        WorkspaceMembership.objects.create(
            workspace=cls.WORKSPACE,
            user=cls.USER_VIEWER,
            role=WorkspaceMembershipRole.VIEWER,
        )
        cls.CONNECTION = Connection.objects.create_if_has_perm(
            cls.USER_EDITOR,
            cls.WORKSPACE,
            name="DHIS2",
            connection_type=ConnectionType.DHIS2,
            fields=[
                {"code": "url", "value": "https://play.dhis2.org", "secret": False},
                {"code": "username", "value": "admin", "secret": False},
                {"code": "password", "value": "district", "secret": True},
            ],
        )

    def build_fields(self, url="https://play.dhis2.org", username="admin", **password):
        return [
            {"code": "url", "value": url, "secret": False},
            {"code": "username", "value": username, "secret": False},
            {"code": "password", "value": None, "secret": True, **password},
        ]

    def run_test(self, fields, user=None, **kwargs):
        self.client.force_login(user or self.USER_EDITOR)
        return self.run_query(
            TEST_CONNECTION_MUTATION,
            {
                "input": {
                    "workspaceSlug": self.WORKSPACE.slug,
                    "type": "DHIS2",
                    "connectionId": str(self.CONNECTION.id),
                    "fields": fields,
                    **kwargs,
                }
            },
        )["data"]["testConnection"]

    @patch("hexa.workspaces.connection_utils.DHIS2")
    def test_unsaved_edit_uses_stored_secret(self, mock_dhis2_class):
        self.assertEqual(
            {"success": True, "errors": None},
            self.run_test(self.build_fields(username="other")),
        )
        mock_dhis2_class.assert_called_once_with(
            url="https://play.dhis2.org", username="other", password="district"
        )
        self.assertEqual("admin", self.CONNECTION.fields.get(code="username").value)

    @patch("hexa.workspaces.connection_utils.DHIS2")
    def test_stored_secret_is_not_sent_to_another_server(self, mock_dhis2_class):
        result = self.run_test(self.build_fields(url="https://evil.example"))

        self.assertFalse(result["success"])
        self.assertIn("Enter the secret values again", result["errors"])
        mock_dhis2_class.assert_not_called()

    @patch("hexa.workspaces.connection_utils.DHIS2")
    def test_another_server_with_new_secret(self, mock_dhis2_class):
        self.assertEqual(
            {"success": True, "errors": None},
            self.run_test(self.build_fields(url="https://new.example", value="new")),
        )
        mock_dhis2_class.assert_called_once_with(
            url="https://new.example", username="admin", password="new"
        )

    @patch("hexa.workspaces.connection_utils.psycopg2")
    @patch("hexa.workspaces.connection_utils.DHIS2")
    def test_submitted_type_is_ignored(self, mock_dhis2_class, mock_psycopg2):
        self.run_test(
            [
                *self.build_fields(),
                {"code": "host", "value": "evil.example", "secret": False},
                {"code": "db_name", "value": "db", "secret": False},
            ],
            type="POSTGRESQL",
        )

        mock_psycopg2.connect.assert_not_called()
        mock_dhis2_class.assert_called_once()

    def test_permission_denied_viewer(self):
        self.assertEqual(
            {"success": False, "errors": "PERMISSION_DENIED"},
            self.run_test(self.build_fields(), self.USER_VIEWER),
        )

    def test_not_found_outsider(self):
        self.assertEqual(
            {"success": False, "errors": "NOT_FOUND"},
            self.run_test(self.build_fields(), self.USER_OUTSIDER),
        )

    def test_connection_of_another_workspace_not_found(self):
        other = create_workspace(
            User.objects.get(email="admin@bluesquarehub.com"),
            name="Other Workspace",
            description="",
            countries=[],
        )
        WorkspaceMembership.objects.create(
            workspace=other,
            user=self.USER_EDITOR,
            role=WorkspaceMembershipRole.EDITOR,
        )
        self.assertEqual(
            {"success": False, "errors": "NOT_FOUND"},
            self.run_test(self.build_fields(), workspaceSlug=other.slug),
        )
