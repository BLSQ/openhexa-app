import re
from unittest.mock import ANY, MagicMock, patch
from urllib.parse import urlparse

import responses
from django.contrib.sessions.backends.db import SessionStore
from django.test import override_settings

from hexa.core.test import GraphQLTestCase
from hexa.git.exceptions import GitFileNotFound, GitFileTooLarge
from hexa.git.forgejo import ForgejoAPIError, ForgejoClient
from hexa.user_management.models import User
from hexa.webapps.models import GitWebapp, Webapp
from hexa.workspaces.models import (
    WorkspaceMembership,
    WorkspaceMembershipRole,
)
from hexa.workspaces.tests.testutils import create_workspace

CREATE_WEBAPP_MUTATION = """
    mutation createWebapp($input: CreateWebappInput!) {
        createWebapp(input: $input) {
            success
            errors
            webapp {
                id
                name
                type
                url
            }
        }
    }
"""

UPDATE_WEBAPP_MUTATION = """
    mutation updateWebapp($input: UpdateWebappInput!) {
        updateWebapp(input: $input) {
            success
            errors
            webapp {
                id
                source {
                    ... on GitSource {
                        publishedVersion
                    }
                }
            }
        }
    }
"""

WEBAPP_QUERY = """
    query webapp($workspaceSlug: String!, $slug: String!) {
        webapp(workspaceSlug: $workspaceSlug, slug: $slug) {
            id
            name
            type
            url
            previewUrl
            source {
                ... on GitSource {
                    repository
                    publishedVersion
                }
                ... on IframeSource {
                    url
                }
            }
            versions(page: 1, perPage: 10) {
                items {
                    id
                    message
                    authorName
                    authorEmail
                    date
                }
                page
            }
            files {
                id
                name
                path
                type
                content
                parentId
                autoSelect
                language
                lineCount
            }
        }
    }
"""


EDIT_WEBAPP_FILE_MUTATION = """
    mutation editWebappFile($input: EditWebappFileInput!) {
        editWebappFile(input: $input) {
            success
            errors
            webapp {
                id
            }
        }
    }
"""


COMMIT_DIFF_QUERY = """
    query webappCommitDiff($workspaceSlug: String!, $slug: String!, $ref: String!) {
        webapp(workspaceSlug: $workspaceSlug, slug: $slug) {
            id
            commitDiff(ref: $ref) {
                id
                message
                authorName
                authorEmail
                date
                rawDiff
            }
        }
    }
"""


class GitWebappCreateTest(GraphQLTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user(
            "gitwebapp@test.com",
            "password",
            is_superuser=True,
        )
        cls.WS = create_workspace(
            name="Git WS",
            slug="git-ws",
        )
        WorkspaceMembership.objects.create(
            user=cls.USER,
            workspace=cls.WS,
            role=WorkspaceMembershipRole.ADMIN,
        )

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_create_static_webapp(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.create_organization.return_value = {"username": "no-org"}
        mock_client.create_org_repository.return_value = {"name": "webapp-abc"}
        mock_client.get_commits.return_value = [{"id": "auto-init-sha"}]
        mock_client.commit_files.return_value = "sha-initial"
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        response = self.run_query(
            CREATE_WEBAPP_MUTATION,
            {
                "input": {
                    "name": "My Static App",
                    "workspaceSlug": self.WS.slug,
                    "source": {
                        "static": [
                            {"path": "index.html", "content": "<h1>Hello</h1>"},
                        ]
                    },
                }
            },
        )

        result = response["data"]["createWebapp"]
        self.assertTrue(result["success"])
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["webapp"]["name"], "My Static App")
        self.assertEqual(result["webapp"]["type"], "STATIC")

        mock_client.create_org_repository.assert_called_once()
        mock_client.commit_files.assert_called_once()

        webapp = GitWebapp.objects.get(pk=result["webapp"]["id"])
        self.assertEqual(webapp.type, Webapp.WebappType.STATIC)
        self.assertTrue(webapp.repository.startswith("git-ws-webapp-"))
        self.assertEqual(webapp.published_commit, "sha-initial")

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_create_static_webapp_empty_files(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.create_organization.return_value = {"username": "no-org"}
        mock_client.create_org_repository.return_value = {"name": "webapp-def"}
        mock_client.get_commits.return_value = [{"id": "initial-static-sha"}]
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        response = self.run_query(
            CREATE_WEBAPP_MUTATION,
            {
                "input": {
                    "name": "My Empty Static App",
                    "workspaceSlug": self.WS.slug,
                    "source": {"static": []},
                }
            },
        )

        result = response["data"]["createWebapp"]
        self.assertTrue(result["success"])
        self.assertEqual(result["webapp"]["type"], "STATIC")

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_create_static_webapp_permission_denied(self, mock_get_client):
        viewer = User.objects.create_user("gitviewer@test.com", "password")
        WorkspaceMembership.objects.create(
            user=viewer,
            workspace=self.WS,
            role=WorkspaceMembershipRole.VIEWER,
        )

        self.client.force_login(viewer)
        response = self.run_query(
            CREATE_WEBAPP_MUTATION,
            {
                "input": {
                    "name": "Denied App",
                    "workspaceSlug": self.WS.slug,
                    "source": {"static": [{"path": "index.html", "content": "test"}]},
                }
            },
        )

        result = response["data"]["createWebapp"]
        self.assertFalse(result["success"])
        self.assertIn("PERMISSION_DENIED", result["errors"])
        mock_get_client.assert_not_called()

    @patch("hexa.webapps.schema.mutations.track")
    @patch("hexa.git.mixins.get_forgejo_client")
    def test_create_static_webapp_tracks_event(self, mock_get_client, mock_track):
        mock_client = MagicMock()
        mock_client.create_organization.return_value = {"username": "no-org"}
        mock_client.create_org_repository.return_value = {"name": "webapp-tracked"}
        mock_client.get_commits.return_value = [{"id": "auto-init-sha"}]
        mock_client.commit_files.return_value = "sha-tracked"
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        response = self.run_query(
            CREATE_WEBAPP_MUTATION,
            {
                "input": {
                    "name": "Tracked Static App",
                    "workspaceSlug": self.WS.slug,
                    "isPublic": False,
                    "source": {
                        "static": [
                            {"path": "index.html", "content": "<h1>Tracked</h1>"},
                        ]
                    },
                }
            },
        )
        self.assertTrue(response["data"]["createWebapp"]["success"])
        mock_track.assert_called_once_with(
            ANY,
            "webapps.webapp_created",
            {
                "workspace": self.WS.slug,
                "webapp_type": Webapp.WebappType.STATIC,
                "is_public": False,
            },
        )

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_create_static_webapp_url_is_serve_endpoint(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.create_organization.return_value = {}
        mock_client.create_org_repository.return_value = {"name": "webapp-x"}
        mock_client.get_commits.return_value = [{"id": "auto-init-sha"}]
        mock_client.commit_files.return_value = "sha-url-test"
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        response = self.run_query(
            CREATE_WEBAPP_MUTATION,
            {
                "input": {
                    "name": "URL Test App",
                    "workspaceSlug": self.WS.slug,
                    "source": {
                        "static": [{"path": "index.html", "content": "<h1>Test</h1>"}]
                    },
                }
            },
        )

        result = response["data"]["createWebapp"]
        self.assertTrue(result["success"])
        webapp = Webapp.objects.get(pk=result["webapp"]["id"])
        self.assertEqual(result["webapp"]["url"], webapp.serve_url)


class GitWebappUpdateFilesTest(GraphQLTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user(
            "commituser@test.com",
            "password",
        )
        cls.WS = create_workspace(
            name="Commit WS",
            slug="commit-ws",
        )
        WorkspaceMembership.objects.create(
            user=cls.USER,
            workspace=cls.WS,
            role=WorkspaceMembershipRole.ADMIN,
        )
        cls.GIT_WEBAPP = GitWebapp.objects.create(
            workspace=cls.WS,
            name="Commit Test App",
            slug="commit-test-app",
            subdomain="commit-test-app",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER,
            repository="webapp-commitrepo",
        )

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_update_files_success(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.commit_files.return_value = "sha123abc"
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        response = self.run_query(
            UPDATE_WEBAPP_MUTATION,
            {
                "input": {
                    "id": str(self.GIT_WEBAPP.id),
                    "files": [
                        {"path": "index.html", "content": "<h1>Hello</h1>"},
                        {"path": "style.css", "content": "body { color: red; }"},
                    ],
                }
            },
        )

        result = response["data"]["updateWebapp"]
        self.assertTrue(result["success"])

        self.GIT_WEBAPP.refresh_from_db()
        self.assertEqual(self.GIT_WEBAPP.published_commit, "sha123abc")

        mock_client.commit_files.assert_called_once_with(
            "webapp-commitrepo",
            [
                {
                    "path": "index.html",
                    "content": "<h1>Hello</h1>",
                    "encoding": "TEXT",
                },
                {
                    "path": "style.css",
                    "content": "body { color: red; }",
                    "encoding": "TEXT",
                },
            ],
            "Update webapp content",
            self.USER.display_name or self.USER.email,
            self.USER.email,
            org_slug=self.WS.organization.slug,
            delete_paths=None,
        )

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_update_files_uses_provided_commit_message(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.commit_files.return_value = "sha-msg"
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        response = self.run_query(
            UPDATE_WEBAPP_MUTATION,
            {
                "input": {
                    "id": str(self.GIT_WEBAPP.id),
                    "files": [{"path": "index.html", "content": "<h1>Hello</h1>"}],
                    "commitMessage": "Add a dark theme toggle",
                }
            },
        )

        self.assertTrue(response["data"]["updateWebapp"]["success"])
        self.assertEqual(
            mock_client.commit_files.call_args.args[2], "Add a dark theme toggle"
        )

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_update_files_blank_commit_message_falls_back_to_default(
        self, mock_get_client
    ):
        mock_client = MagicMock()
        mock_client.commit_files.return_value = "sha-blank"
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        response = self.run_query(
            UPDATE_WEBAPP_MUTATION,
            {
                "input": {
                    "id": str(self.GIT_WEBAPP.id),
                    "files": [{"path": "index.html", "content": "<h1>Hello</h1>"}],
                    "commitMessage": "   ",
                }
            },
        )

        self.assertTrue(response["data"]["updateWebapp"]["success"])
        self.assertEqual(
            mock_client.commit_files.call_args.args[2], "Update webapp content"
        )

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_update_files_to_delete_propagates(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.commit_files.return_value = "sha-del"
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        response = self.run_query(
            UPDATE_WEBAPP_MUTATION,
            {
                "input": {
                    "id": str(self.GIT_WEBAPP.id),
                    "filesToDelete": ["old.js", "legacy/style.css"],
                }
            },
        )

        result = response["data"]["updateWebapp"]
        self.assertTrue(result["success"])

        mock_client.commit_files.assert_called_once_with(
            "webapp-commitrepo",
            [],
            "Update webapp content",
            self.USER.display_name or self.USER.email,
            self.USER.email,
            org_slug=self.WS.organization.slug,
            delete_paths=["old.js", "legacy/style.css"],
        )

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_update_files_base64_encoding_propagates(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.commit_files.return_value = "sha-b64"
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        response = self.run_query(
            UPDATE_WEBAPP_MUTATION,
            {
                "input": {
                    "id": str(self.GIT_WEBAPP.id),
                    "files": [
                        {
                            "path": "logo.png",
                            "content": "iVBORw0KGgo=",
                            "encoding": "BASE64",
                        },
                    ],
                }
            },
        )

        result = response["data"]["updateWebapp"]
        self.assertTrue(result["success"])

        mock_client.commit_files.assert_called_once_with(
            "webapp-commitrepo",
            [
                {
                    "path": "logo.png",
                    "content": "iVBORw0KGgo=",
                    "encoding": "BASE64",
                },
            ],
            "Update webapp content",
            self.USER.display_name or self.USER.email,
            self.USER.email,
            org_slug=self.WS.organization.slug,
            delete_paths=None,
        )

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_update_files_permission_denied(self, mock_get_client):
        viewer = User.objects.create_user("commitviewer@test.com", "password")
        WorkspaceMembership.objects.create(
            user=viewer,
            workspace=self.WS,
            role=WorkspaceMembershipRole.VIEWER,
        )

        self.client.force_login(viewer)
        response = self.run_query(
            UPDATE_WEBAPP_MUTATION,
            {
                "input": {
                    "id": str(self.GIT_WEBAPP.id),
                    "files": [{"path": "index.html", "content": "test"}],
                }
            },
        )

        result = response["data"]["updateWebapp"]
        self.assertFalse(result["success"])
        self.assertIn("PERMISSION_DENIED", result["errors"])
        mock_get_client.assert_not_called()

    def test_update_files_webapp_not_found(self):
        self.client.force_login(self.USER)
        response = self.run_query(
            UPDATE_WEBAPP_MUTATION,
            {
                "input": {
                    "id": "00000000-0000-0000-0000-000000000000",
                    "files": [{"path": "index.html", "content": "test"}],
                }
            },
        )

        result = response["data"]["updateWebapp"]
        self.assertFalse(result["success"])
        self.assertIn("WEBAPP_NOT_FOUND", result["errors"])

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_update_files_forgejo_error(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.commit_files.side_effect = ForgejoAPIError(
            "POST", "http://forgejo/api", 500, "internal error"
        )
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        response = self.run_query(
            UPDATE_WEBAPP_MUTATION,
            {
                "input": {
                    "id": str(self.GIT_WEBAPP.id),
                    "files": [{"path": "index.html", "content": "test"}],
                }
            },
        )

        result = response["data"]["updateWebapp"]
        self.assertFalse(result["success"])
        self.assertIn("SAVE_FAILED", result["errors"])


class GitWebappEditFileTest(GraphQLTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user("edituser@test.com", "password")
        cls.WS = create_workspace(name="Edit WS", slug="edit-ws")
        WorkspaceMembership.objects.create(
            user=cls.USER,
            workspace=cls.WS,
            role=WorkspaceMembershipRole.ADMIN,
        )
        cls.GIT_WEBAPP = GitWebapp.objects.create(
            workspace=cls.WS,
            name="Edit Test App",
            slug="edit-test-app",
            subdomain="edit-test-app",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER,
            repository="webapp-editrepo",
        )

    def _run(self, mutation_input):
        self.client.force_login(self.USER)
        return self.run_query(
            EDIT_WEBAPP_FILE_MUTATION,
            {"input": {"id": str(self.GIT_WEBAPP.id), **mutation_input}},
        )["data"]["editWebappFile"]

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_edit_file_success(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.return_value = b"<h1>old title</h1>\n<p>keep me</p>"
        mock_client.commit_files.return_value = "sha-edit"
        mock_get_client.return_value = mock_client

        result = self._run(
            {
                "path": "index.html",
                "oldString": "<h1>old title</h1>",
                "newString": "<h1>new title</h1>",
            }
        )

        self.assertTrue(result["success"], result)
        mock_client.get_file.assert_called_once_with(
            "webapp-editrepo",
            "index.html",
            ref="main",
            org_slug=self.WS.organization.slug,
        )
        mock_client.commit_files.assert_called_once_with(
            "webapp-editrepo",
            [
                {
                    "path": "index.html",
                    "content": "<h1>new title</h1>\n<p>keep me</p>",
                    "encoding": "TEXT",
                }
            ],
            "Edit index.html",
            self.USER.display_name or self.USER.email,
            self.USER.email,
            org_slug=self.WS.organization.slug,
            delete_paths=None,
        )

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_edit_file_replace_all(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.return_value = b"a foo b foo c"
        mock_client.commit_files.return_value = "sha-all"
        mock_get_client.return_value = mock_client

        result = self._run(
            {
                "path": "app.js",
                "oldString": "foo",
                "newString": "bar",
                "replaceAll": True,
            }
        )

        self.assertTrue(result["success"], result)
        self.assertEqual(
            mock_client.commit_files.call_args[0][1],
            [{"path": "app.js", "content": "a bar b bar c", "encoding": "TEXT"}],
        )

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_edit_file_not_unique(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.return_value = b"foo and foo"
        mock_get_client.return_value = mock_client

        result = self._run({"path": "app.js", "oldString": "foo", "newString": "bar"})

        self.assertFalse(result["success"])
        self.assertIn("STRING_NOT_UNIQUE", result["errors"])
        mock_client.commit_files.assert_not_called()

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_edit_file_string_not_found(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.return_value = b"nothing here"
        mock_get_client.return_value = mock_client

        result = self._run(
            {"path": "app.js", "oldString": "missing", "newString": "bar"}
        )

        self.assertFalse(result["success"])
        self.assertIn("STRING_NOT_FOUND", result["errors"])
        mock_client.commit_files.assert_not_called()

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_edit_file_no_change(self, mock_get_client):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        result = self._run({"path": "app.js", "oldString": "same", "newString": "same"})

        self.assertFalse(result["success"])
        self.assertIn("NO_CHANGE", result["errors"])
        mock_client.get_file.assert_not_called()

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_edit_file_binary(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.return_value = b"\xff\xfe\x00binary"
        mock_get_client.return_value = mock_client

        result = self._run({"path": "logo.png", "oldString": "x", "newString": "y"})

        self.assertFalse(result["success"])
        self.assertIn("BINARY_FILE", result["errors"])
        mock_client.commit_files.assert_not_called()

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_edit_file_path_not_found(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.side_effect = GitFileNotFound("missing.html")
        mock_get_client.return_value = mock_client

        result = self._run({"path": "missing.html", "oldString": "x", "newString": "y"})

        self.assertFalse(result["success"])
        self.assertIn("PATH_NOT_FOUND", result["errors"])
        mock_client.commit_files.assert_not_called()

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_edit_file_too_large(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.side_effect = GitFileTooLarge("data.csv", 108570598)
        mock_get_client.return_value = mock_client

        result = self._run({"path": "data.csv", "oldString": "x", "newString": "y"})

        self.assertFalse(result["success"])
        self.assertIn("FILE_TOO_LARGE", result["errors"])
        mock_client.commit_files.assert_not_called()

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_edit_file_permission_denied(self, mock_get_client):
        mock_get_client.return_value = MagicMock()
        viewer = User.objects.create_user("editviewer@test.com", "password")
        WorkspaceMembership.objects.create(
            user=viewer,
            workspace=self.WS,
            role=WorkspaceMembershipRole.VIEWER,
        )

        self.client.force_login(viewer)
        result = self.run_query(
            EDIT_WEBAPP_FILE_MUTATION,
            {
                "input": {
                    "id": str(self.GIT_WEBAPP.id),
                    "path": "index.html",
                    "oldString": "x",
                    "newString": "y",
                }
            },
        )["data"]["editWebappFile"]

        self.assertFalse(result["success"])
        self.assertIn("PERMISSION_DENIED", result["errors"])


class GitWebappPublishVersionTest(GraphQLTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user(
            "publishuser@test.com",
            "password",
        )
        cls.WS = create_workspace(
            name="Publish WS",
            slug="publish-ws",
        )
        WorkspaceMembership.objects.create(
            user=cls.USER,
            workspace=cls.WS,
            role=WorkspaceMembershipRole.ADMIN,
        )
        cls.GIT_WEBAPP = GitWebapp.objects.create(
            workspace=cls.WS,
            name="Publish Test App",
            slug="publish-test-app",
            subdomain="publish-test-app",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER,
            repository="webapp-publishrepo",
        )

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_publish_version_success(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.commit_exists.return_value = True
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        response = self.run_query(
            UPDATE_WEBAPP_MUTATION,
            {
                "input": {
                    "id": str(self.GIT_WEBAPP.id),
                    "publishedVersionId": "abc123def456",
                }
            },
        )

        result = response["data"]["updateWebapp"]
        self.assertTrue(result["success"])
        self.assertEqual(result["errors"], [])

        source = result["webapp"]["source"]
        self.assertEqual(source["publishedVersion"], "abc123def456")

        self.GIT_WEBAPP.refresh_from_db()
        self.assertEqual(self.GIT_WEBAPP.published_commit, "abc123def456")

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_publish_version_can_change(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.commit_exists.return_value = True
        mock_get_client.return_value = mock_client

        self.GIT_WEBAPP.published_commit = "old-sha"
        self.GIT_WEBAPP.save()

        self.client.force_login(self.USER)
        response = self.run_query(
            UPDATE_WEBAPP_MUTATION,
            {
                "input": {
                    "id": str(self.GIT_WEBAPP.id),
                    "publishedVersionId": "new-sha-789",
                }
            },
        )

        result = response["data"]["updateWebapp"]
        self.assertTrue(result["success"])

        self.GIT_WEBAPP.refresh_from_db()
        self.assertEqual(self.GIT_WEBAPP.published_commit, "new-sha-789")

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_publish_version_not_found(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.commit_exists.return_value = False
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        response = self.run_query(
            UPDATE_WEBAPP_MUTATION,
            {
                "input": {
                    "id": str(self.GIT_WEBAPP.id),
                    "publishedVersionId": "nonexistent-sha",
                }
            },
        )

        result = response["data"]["updateWebapp"]
        self.assertFalse(result["success"])
        self.assertIn("VERSION_NOT_FOUND", result["errors"])

    def test_publish_version_permission_denied(self):
        viewer = User.objects.create_user("publishviewer@test.com", "password")
        WorkspaceMembership.objects.create(
            user=viewer,
            workspace=self.WS,
            role=WorkspaceMembershipRole.VIEWER,
        )

        self.client.force_login(viewer)
        response = self.run_query(
            UPDATE_WEBAPP_MUTATION,
            {
                "input": {
                    "id": str(self.GIT_WEBAPP.id),
                    "publishedVersionId": "unauthorized",
                }
            },
        )

        result = response["data"]["updateWebapp"]
        self.assertFalse(result["success"])
        self.assertIn("PERMISSION_DENIED", result["errors"])

    def test_publish_version_webapp_not_found(self):
        self.client.force_login(self.USER)
        response = self.run_query(
            UPDATE_WEBAPP_MUTATION,
            {
                "input": {
                    "id": "00000000-0000-0000-0000-000000000000",
                    "publishedVersionId": "not-found",
                }
            },
        )

        result = response["data"]["updateWebapp"]
        self.assertFalse(result["success"])
        self.assertIn("WEBAPP_NOT_FOUND", result["errors"])


class GitWebappQueryTest(GraphQLTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user(
            "queryuser@test.com",
            "password",
        )
        cls.WS = create_workspace(
            name="Query WS",
            slug="query-ws",
        )
        WorkspaceMembership.objects.create(
            user=cls.USER,
            workspace=cls.WS,
            role=WorkspaceMembershipRole.ADMIN,
        )
        cls.GIT_WEBAPP = GitWebapp.objects.create(
            workspace=cls.WS,
            name="Query Test App",
            slug="query-test-app",
            subdomain="query-test-app",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER,
            repository="webapp-queryrepo",
            published_commit="published-sha",
        )

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_query_git_webapp_source(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_commits.return_value = []
        mock_client.get_repository_files.return_value = []
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        response = self.run_query(
            WEBAPP_QUERY,
            {
                "workspaceSlug": self.WS.slug,
                "slug": "query-test-app",
            },
        )

        webapp = response["data"]["webapp"]
        self.assertIsNotNone(webapp)
        self.assertEqual(webapp["name"], "Query Test App")
        self.assertEqual(webapp["type"], "STATIC")
        self.assertEqual(webapp["url"], self.GIT_WEBAPP.serve_url)
        self.assertEqual(webapp["source"]["repository"], "webapp-queryrepo")
        self.assertEqual(webapp["source"]["publishedVersion"], "published-sha")

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_query_git_webapp_versions(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_commits.return_value = [
            {
                "id": "abc123",
                "message": "initial commit",
                "author_name": "Test User",
                "author_email": "test@example.com",
                "date": "2024-01-01T00:00:00Z",
            },
        ]
        mock_client.get_repository_files.return_value = []
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        response = self.run_query(
            WEBAPP_QUERY,
            {
                "workspaceSlug": self.WS.slug,
                "slug": "query-test-app",
            },
        )

        versions = response["data"]["webapp"]["versions"]
        self.assertIsNotNone(versions)
        self.assertEqual(versions["page"], 1)
        self.assertEqual(len(versions["items"]), 1)
        self.assertEqual(versions["items"][0]["id"], "abc123")
        self.assertEqual(versions["items"][0]["message"], "initial commit")
        self.assertEqual(versions["items"][0]["authorName"], "Test User")

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_query_git_webapp_files(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_commits.return_value = []
        mock_client.get_repository_files.return_value = [
            {
                "path": "index.html",
                "type": "file",
                "content": "<h1>Hello</h1>",
                "encoding": "TEXT",
            },
            {
                "path": "style.css",
                "type": "file",
                "content": "body { color: red; }",
                "encoding": "TEXT",
            },
        ]
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        response = self.run_query(
            WEBAPP_QUERY,
            {
                "workspaceSlug": self.WS.slug,
                "slug": "query-test-app",
            },
        )

        files = response["data"]["webapp"]["files"]
        self.assertIsNotNone(files)
        self.assertEqual(len(files), 2)

        file_paths = {f["path"] for f in files}
        self.assertIn("index.html", file_paths)
        self.assertIn("style.css", file_paths)

        index_file = next(f for f in files if f["path"] == "index.html")
        self.assertEqual(index_file["name"], "index.html")
        self.assertEqual(index_file["type"], "file")
        self.assertEqual(index_file["content"], "<h1>Hello</h1>")
        self.assertTrue(index_file["autoSelect"])
        self.assertEqual(index_file["language"], "html")

        css_file = next(f for f in files if f["path"] == "style.css")
        self.assertFalse(css_file["autoSelect"])
        self.assertEqual(css_file["language"], "css")

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_query_git_webapp_files_base64(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_commits.return_value = []
        mock_client.get_repository_files.return_value = [
            {
                "path": "logo.png",
                "type": "file",
                "content": "iVBORw0KGgo=",
                "encoding": "BASE64",
            },
        ]
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        response = self.run_query(
            WEBAPP_QUERY,
            {"workspaceSlug": self.WS.slug, "slug": "query-test-app"},
        )

        files = response["data"]["webapp"]["files"]
        self.assertEqual(len(files), 1)
        logo = files[0]
        self.assertEqual(logo["path"], "logo.png")
        self.assertEqual(logo["content"], "iVBORw0KGgo=")
        self.assertIsNone(logo["language"])
        self.assertIsNone(logo["lineCount"])

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_query_git_webapp_files_with_directories(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_commits.return_value = []
        mock_client.get_repository_files.return_value = [
            {"path": "assets", "type": "directory", "content": None},
            {"path": "index.html", "type": "file", "content": "<html></html>"},
            {"path": "assets/style.css", "type": "file", "content": "body {}"},
            {
                "path": "assets/script.js",
                "type": "file",
                "content": "console.log('hi');",
            },
        ]
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        response = self.run_query(
            WEBAPP_QUERY,
            {
                "workspaceSlug": self.WS.slug,
                "slug": "query-test-app",
            },
        )

        files = response["data"]["webapp"]["files"]
        self.assertIsNotNone(files)

        dirs = [f for f in files if f["type"] == "directory"]
        self.assertEqual(len(dirs), 1)
        self.assertEqual(dirs[0]["name"], "assets")
        self.assertEqual(dirs[0]["path"], "assets")
        self.assertIsNone(dirs[0]["parentId"])

        css_file = next(f for f in files if f["path"] == "assets/style.css")
        self.assertEqual(css_file["parentId"], "assets")

    def test_query_iframe_webapp_no_versions(self):
        Webapp.objects.create(
            workspace=self.WS,
            name="Iframe App",
            slug="iframe-app",
            subdomain="iframe-app",
            type=Webapp.WebappType.IFRAME,
            created_by=self.USER,
            url="https://example.com",
        )

        self.client.force_login(self.USER)
        response = self.run_query(
            WEBAPP_QUERY,
            {
                "workspaceSlug": self.WS.slug,
                "slug": "iframe-app",
            },
        )

        webapp = response["data"]["webapp"]
        self.assertIsNone(webapp["versions"])
        self.assertIsNone(webapp["files"])

    @override_settings(WEBAPPS_DOMAIN="webapps.localhost:8000")
    @patch("hexa.git.mixins.get_forgejo_client")
    def test_preview_url_returns_session_key_subdomain(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_commits.return_value = []
        mock_client.get_repository_files.return_value = []
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        response = self.run_query(
            WEBAPP_QUERY,
            {
                "workspaceSlug": self.WS.slug,
                "slug": "query-test-app",
            },
        )

        webapp = response["data"]["webapp"]
        preview_url = webapp["previewUrl"]
        parsed = urlparse(preview_url)

        # The first DNS label should be the Django session key, not the
        # webapp's own slug — that's how the iframe authenticates without
        # a third-party cookie.
        host_labels = parsed.hostname.split(".", 1)
        session_key, rest = host_labels[0], host_labels[1]
        self.assertEqual(rest, "webapps.localhost")
        self.assertNotEqual(session_key, self.GIT_WEBAPP.subdomain)
        self.assertEqual(parsed.query, "")  # no auth_token in URL anymore

        session = SessionStore(session_key=session_key)
        self.assertEqual(session.get("user_id"), str(self.USER.pk))
        self.assertEqual(session.get("webapp_id"), str(self.GIT_WEBAPP.pk))

    @override_settings(
        WEBAPPS_DOMAIN="webapps.localhost:8000",
        ALLOWED_HOSTS=["*"],
    )
    @patch("hexa.webapps.views.get_forgejo_client")
    @patch("hexa.git.mixins.get_forgejo_client")
    def test_preview_url_round_trip_serves_webapp(
        self, mock_mixin_client, mock_view_client
    ):
        """End-to-end: fetching `previewUrl` via GraphQL and then GETing that
        URL must return the webapp content. Guards against regressions where
        the GraphQL resolver and the subdomain middleware drift apart.
        """
        mock_mixin_client.return_value.get_commits.return_value = []
        mock_mixin_client.return_value.get_repository_files.return_value = []
        mock_view_client.return_value.get_file.return_value = b"<html>preview</html>"

        self.client.force_login(self.USER)

        # 1. Get previewUrl from GraphQL
        preview_url = self.run_query(
            WEBAPP_QUERY,
            {"workspaceSlug": self.WS.slug, "slug": "query-test-app"},
        )["data"]["webapp"]["previewUrl"]

        # 2. Follow that URL against the webapp host
        parsed = urlparse(preview_url)
        response = self.client.get(parsed.path or "/", HTTP_HOST=parsed.netloc)

        # 3. Content served, no redirect, no auth dance
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"<html>preview</html>")

    @override_settings(WEBAPPS_DOMAIN="webapps.localhost:8000")
    @patch("hexa.git.mixins.get_forgejo_client")
    def test_preview_url_reuses_existing_session(self, mock_get_client):
        """A second GraphQL resolve for the same (user, webapp) should return
        the same session key rather than inserting another django_session row.
        """
        mock_client = MagicMock()
        mock_client.get_commits.return_value = []
        mock_client.get_repository_files.return_value = []
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        first = self.run_query(
            WEBAPP_QUERY,
            {"workspaceSlug": self.WS.slug, "slug": "query-test-app"},
        )["data"]["webapp"]["previewUrl"]

        second = self.run_query(
            WEBAPP_QUERY,
            {"workspaceSlug": self.WS.slug, "slug": "query-test-app"},
        )["data"]["webapp"]["previewUrl"]

        self.assertEqual(first, second)

    def test_preview_url_is_not_given_to_anonymous_visitors(self):
        self.GIT_WEBAPP.is_public = True
        self.GIT_WEBAPP.save()

        # A preview URL carries a session: only the workspace gets one.
        response = self.run_query(
            """
            query ($workspaceSlug: String!, $slug: String!) {
                webapp(workspaceSlug: $workspaceSlug, slug: $slug) { previewUrl }
            }
            """,
            {
                "workspaceSlug": self.WS.slug,
                "slug": "query-test-app",
            },
        )

        self.assertIn("errors", response)
        self.assertIsNone(response["data"]["webapp"])

        self.GIT_WEBAPP.is_public = False
        self.GIT_WEBAPP.save()


class GitWebappDeleteTest(GraphQLTestCase):
    DELETE_MUTATION = """
        mutation deleteWebapp($input: DeleteWebappInput!) {
            deleteWebapp(input: $input) {
                success
                errors
            }
        }
    """

    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user(
            "deleteuser@test.com",
            "password",
        )
        cls.WS = create_workspace(
            name="Delete WS",
            slug="delete-ws",
        )
        WorkspaceMembership.objects.create(
            user=cls.USER,
            workspace=cls.WS,
            role=WorkspaceMembershipRole.ADMIN,
        )

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_delete_git_webapp(self, mock_get_client):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        git_webapp = GitWebapp.objects.create(
            workspace=self.WS,
            name="To Delete",
            slug="to-delete",
            subdomain="to-delete",
            type=Webapp.WebappType.STATIC,
            created_by=self.USER,
            repository="webapp-todelete",
        )
        webapp_id = str(git_webapp.id)

        self.client.force_login(self.USER)
        response = self.run_query(
            self.DELETE_MUTATION,
            {"input": {"id": webapp_id}},
        )

        result = response["data"]["deleteWebapp"]
        self.assertTrue(result["success"])
        self.assertFalse(Webapp.objects.filter(id=webapp_id).exists())
        mock_client.archive_repository.assert_called_once_with(
            self.WS.organization.slug, "webapp-todelete"
        )


class GitWebappCommitDiffTest(GraphQLTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user("difftestuser@test.com", "password")
        cls.WS = create_workspace(name="Diff WS", slug="diff-ws")
        WorkspaceMembership.objects.create(
            user=cls.USER,
            workspace=cls.WS,
            role=WorkspaceMembershipRole.ADMIN,
        )
        cls.GIT_WEBAPP = GitWebapp.objects.create(
            workspace=cls.WS,
            name="Diff Test App",
            slug="diff-test-app",
            subdomain="diff-test-app",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER,
            repository="webapp-diffrepo",
            published_commit="abc123",
        )

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_commit_diff_success(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_commit.return_value = {
            "id": "abc123",
            "message": "Update homepage",
            "author_name": "Test User",
            "author_email": "test@example.com",
            "date": "2024-01-02T00:00:00Z",
        }
        mock_client.get_commit_diff.return_value = (
            "diff --git a/index.html b/index.html\n"
            "index abc..def 100644\n"
            "--- a/index.html\n"
            "+++ b/index.html\n"
            "@@ -1 +1 @@\n"
            "-<h1>Hello</h1>\n"
            "+<h1>Updated</h1>\n"
        )
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        response = self.run_query(
            COMMIT_DIFF_QUERY,
            {"workspaceSlug": self.WS.slug, "slug": "diff-test-app", "ref": "abc123"},
        )

        diff = response["data"]["webapp"]["commitDiff"]
        self.assertIsNotNone(diff)
        self.assertEqual(diff["id"], "abc123")
        self.assertEqual(diff["message"], "Update homepage")
        self.assertEqual(diff["authorName"], "Test User")
        self.assertEqual(diff["authorEmail"], "test@example.com")
        self.assertIn("diff --git", diff["rawDiff"])
        self.assertIn("+<h1>Updated</h1>", diff["rawDiff"])

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_commit_diff_initial_commit_all_added(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_commit.return_value = {
            "id": "firstsha",
            "message": "Initial commit",
            "author_name": "Test User",
            "author_email": "test@example.com",
            "date": "2024-01-01T00:00:00Z",
        }
        mock_client.get_commit_diff.return_value = (
            "diff --git a/index.html b/index.html\n"
            "new file mode 100644\n"
            "index 0000000..abc1234\n"
            "--- /dev/null\n"
            "+++ b/index.html\n"
            "@@ -0,0 +1 @@\n"
            "+<h1>Hello</h1>\n"
        )
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        response = self.run_query(
            COMMIT_DIFF_QUERY,
            {"workspaceSlug": self.WS.slug, "slug": "diff-test-app", "ref": "firstsha"},
        )

        diff = response["data"]["webapp"]["commitDiff"]
        self.assertIsNotNone(diff)
        self.assertIn("diff --git", diff["rawDiff"])
        self.assertIn("new file mode", diff["rawDiff"])

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_commit_diff_forgejo_error_returns_null(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_commit.side_effect = ForgejoAPIError(
            "GET", "http://forgejo/api", 404, "not found"
        )
        mock_get_client.return_value = mock_client

        self.client.force_login(self.USER)
        response = self.run_query(
            COMMIT_DIFF_QUERY,
            {
                "workspaceSlug": self.WS.slug,
                "slug": "diff-test-app",
                "ref": "nonexistent",
            },
        )

        self.assertIsNone(response["data"]["webapp"]["commitDiff"])

    def test_commit_diff_iframe_webapp_returns_null(self):
        Webapp.objects.create(
            workspace=self.WS,
            name="Iframe For Diff",
            slug="iframe-for-diff",
            subdomain="iframe-for-diff",
            type=Webapp.WebappType.IFRAME,
            created_by=self.USER,
            url="https://example.com",
        )

        self.client.force_login(self.USER)
        response = self.run_query(
            COMMIT_DIFF_QUERY,
            {"workspaceSlug": self.WS.slug, "slug": "iframe-for-diff", "ref": "anyref"},
        )

        self.assertIsNone(response["data"]["webapp"]["commitDiff"])


READ_WEBAPP_FILE_QUERY = """
    query readWebappFile($workspaceSlug: String!, $webappSlug: String!, $path: String!, $startLine: Int, $endLine: Int) {
        readWebappFile(workspaceSlug: $workspaceSlug, webappSlug: $webappSlug, path: $path, startLine: $startLine, endLine: $endLine) {
            success
            errors
            path
            content
            startLine
            endLine
            totalLines
        }
    }
"""


class ReadWebappFileTest(GraphQLTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user("readfile@test.com", "password")
        cls.OUTSIDER = User.objects.create_user(
            "readfile-outsider@test.com", "password"
        )
        cls.WS = create_workspace(name="Read File WS", slug="read-file-ws")
        WorkspaceMembership.objects.create(
            user=cls.USER,
            workspace=cls.WS,
            role=WorkspaceMembershipRole.ADMIN,
        )
        cls.GIT_WEBAPP = GitWebapp.objects.create(
            workspace=cls.WS,
            name="Read File App",
            slug="read-file-app",
            subdomain="read-file-app",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER,
            repository="webapp-readfilerepo",
        )

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_read_webapp_file(self, mock_get_client):
        mock_get_client.return_value.get_file.return_value = b"<h1>Hello</h1>"

        self.client.force_login(self.USER)
        response = self.run_query(
            READ_WEBAPP_FILE_QUERY,
            {
                "workspaceSlug": self.WS.slug,
                "webappSlug": "read-file-app",
                "path": "index.html",
            },
        )

        result = response["data"]["readWebappFile"]
        self.assertTrue(result["success"], result)
        self.assertEqual(result["path"], "index.html")
        self.assertEqual(result["content"], "<h1>Hello</h1>")
        self.assertIsNone(result["startLine"])
        self.assertIsNone(result["totalLines"])

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_read_webapp_file_line_range(self, mock_get_client):
        content = "\n".join(f"line {i}" for i in range(1, 11))
        mock_get_client.return_value.get_file.return_value = content.encode("utf-8")

        self.client.force_login(self.USER)
        response = self.run_query(
            READ_WEBAPP_FILE_QUERY,
            {
                "workspaceSlug": self.WS.slug,
                "webappSlug": "read-file-app",
                "path": "big.js",
                "startLine": 3,
                "endLine": 5,
            },
        )

        result = response["data"]["readWebappFile"]
        self.assertTrue(result["success"], result)
        self.assertEqual(result["content"], "line 3\nline 4\nline 5")
        self.assertEqual(result["startLine"], 3)
        self.assertEqual(result["endLine"], 5)
        self.assertEqual(result["totalLines"], 10)

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_read_webapp_file_line_range_clamped(self, mock_get_client):
        content = "one\ntwo\nthree"
        mock_get_client.return_value.get_file.return_value = content.encode("utf-8")

        self.client.force_login(self.USER)
        response = self.run_query(
            READ_WEBAPP_FILE_QUERY,
            {
                "workspaceSlug": self.WS.slug,
                "webappSlug": "read-file-app",
                "path": "small.txt",
                "startLine": 2,
                "endLine": 99,
            },
        )

        result = response["data"]["readWebappFile"]
        self.assertTrue(result["success"], result)
        self.assertEqual(result["content"], "two\nthree")
        self.assertEqual(result["startLine"], 2)
        self.assertEqual(result["endLine"], 3)
        self.assertEqual(result["totalLines"], 3)

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_read_webapp_file_with_a_tilde_in_its_name(self, mock_get_client):
        mock_get_client.return_value.get_file.return_value = b"old"

        self.client.force_login(self.USER)
        response = self.run_query(
            READ_WEBAPP_FILE_QUERY,
            {
                "workspaceSlug": self.WS.slug,
                "webappSlug": "read-file-app",
                "path": "backup~.txt",
            },
        )

        result = response["data"]["readWebappFile"]
        self.assertTrue(result["success"], result)
        self.assertEqual(result["content"], "old")

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_read_webapp_file_not_found(self, mock_get_client):
        mock_get_client.return_value.get_file.side_effect = GitFileNotFound(
            "missing.html"
        )

        self.client.force_login(self.USER)
        response = self.run_query(
            READ_WEBAPP_FILE_QUERY,
            {
                "workspaceSlug": self.WS.slug,
                "webappSlug": "read-file-app",
                "path": "missing.html",
            },
        )

        result = response["data"]["readWebappFile"]
        self.assertFalse(result["success"])
        self.assertEqual(result["errors"], ["PATH_NOT_FOUND"])

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_read_webapp_file_binary(self, mock_get_client):
        mock_get_client.return_value.get_file.return_value = bytes(range(256))

        self.client.force_login(self.USER)
        response = self.run_query(
            READ_WEBAPP_FILE_QUERY,
            {
                "workspaceSlug": self.WS.slug,
                "webappSlug": "read-file-app",
                "path": "logo.png",
            },
        )

        result = response["data"]["readWebappFile"]
        self.assertFalse(result["success"])
        self.assertEqual(result["errors"], ["BINARY_FILE"])

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_read_webapp_file_too_large(self, mock_get_client):
        mock_get_client.return_value.get_file.side_effect = GitFileTooLarge(
            "data.csv", 108570598
        )

        self.client.force_login(self.USER)
        response = self.run_query(
            READ_WEBAPP_FILE_QUERY,
            {
                "workspaceSlug": self.WS.slug,
                "webappSlug": "read-file-app",
                "path": "data.csv",
            },
        )

        result = response["data"]["readWebappFile"]
        self.assertFalse(result["success"])
        self.assertEqual(result["errors"], ["FILE_TOO_LARGE"])

    def test_read_webapp_file_no_access(self):
        self.client.force_login(self.OUTSIDER)
        response = self.run_query(
            READ_WEBAPP_FILE_QUERY,
            {
                "workspaceSlug": self.WS.slug,
                "webappSlug": "read-file-app",
                "path": "index.html",
            },
        )

        result = response["data"]["readWebappFile"]
        self.assertFalse(result["success"])
        self.assertEqual(result["errors"], ["WEBAPP_NOT_FOUND"])


WEBAPP_FILES_AT_REF_QUERY = """
    query webappFilesAtRef($workspaceSlug: String!, $slug: String!, $ref: String) {
        webapp(workspaceSlug: $workspaceSlug, slug: $slug) {
            files(ref: $ref) {
                path
            }
        }
    }
"""

FORGEJO_URL = "http://forgejo-test:3000"
REF_TRAVERSAL = "../../../../../repos/search?limit=50#"
PATH_TRAVERSAL = "../../../other-org/other-repo/contents/query.sql"


@patch(
    "hexa.git.mixins.get_forgejo_client",
    new=lambda **_: ForgejoClient(url=FORGEJO_URL, username="admin", password="admin"),
)
class GitWebappTraversalTest(GraphQLTestCase):
    """A workspace member must not reach other Forgejo endpoints or repositories by
    putting `..` in a ref or path: the web app's own repository is all they can read.
    """

    @classmethod
    def setUpTestData(cls):
        cls.VIEWER = User.objects.create_user("traversal-viewer@test.com", "password")
        cls.EDITOR = User.objects.create_user("traversal-editor@test.com", "password")
        cls.WS = create_workspace(name="Traversal WS", slug="traversal-ws")
        WorkspaceMembership.objects.create(
            user=cls.VIEWER, workspace=cls.WS, role=WorkspaceMembershipRole.VIEWER
        )
        WorkspaceMembership.objects.create(
            user=cls.EDITOR, workspace=cls.WS, role=WorkspaceMembershipRole.EDITOR
        )
        cls.GIT_WEBAPP = GitWebapp.objects.create(
            workspace=cls.WS,
            name="Traversal App",
            slug="traversal-app",
            subdomain="traversal-app",
            type=Webapp.WebappType.STATIC,
            created_by=cls.EDITOR,
            repository="webapp-traversalrepo",
            published_commit="abc123",
        )

    def setUp(self):
        super().setUp()
        self.forgejo = responses.RequestsMock(assert_all_requests_are_fired=False)
        self.forgejo.start()
        self.addCleanup(self.forgejo.stop)
        self.forgejo.get(re.compile(r".*"), json={}, status=404)

    def assertRequestsStayInTheRepository(self):
        prefix = f"/api/v1/repos/{self.GIT_WEBAPP.git_org.slug}/{self.GIT_WEBAPP.repository}/"
        for call in self.forgejo.calls:
            url = urlparse(call.request.url)
            self.assertTrue(url.path.startswith(prefix), url.path)
            self.assertNotIn("limit=50", url.query)

    def test_commit_diff_ref_cannot_leave_the_repository(self):
        self.client.force_login(self.VIEWER)
        for ref in [REF_TRAVERSAL, "..", "."]:
            with self.subTest(ref=ref):
                response = self.run_query(
                    COMMIT_DIFF_QUERY,
                    {
                        "workspaceSlug": self.WS.slug,
                        "slug": "traversal-app",
                        "ref": ref,
                    },
                )

                self.assertIsNone(response["data"]["webapp"]["commitDiff"])
        self.assertRequestsStayInTheRepository()

    def test_files_ref_cannot_leave_the_repository(self):
        self.client.force_login(self.VIEWER)
        for ref in [REF_TRAVERSAL, ".."]:
            with self.subTest(ref=ref):
                response = self.run_query(
                    WEBAPP_FILES_AT_REF_QUERY,
                    {
                        "workspaceSlug": self.WS.slug,
                        "slug": "traversal-app",
                        "ref": ref,
                    },
                )

                self.assertEqual(response["data"]["webapp"]["files"], [])
        self.assertRequestsStayInTheRepository()

    def test_read_webapp_file_refuses_a_path_that_climbs_out(self):
        self.client.force_login(self.VIEWER)
        response = self.run_query(
            READ_WEBAPP_FILE_QUERY,
            {
                "workspaceSlug": self.WS.slug,
                "webappSlug": "traversal-app",
                "path": PATH_TRAVERSAL,
            },
        )

        result = response["data"]["readWebappFile"]
        self.assertFalse(result["success"])
        self.assertEqual(result["errors"], ["PATH_NOT_FOUND"])
        self.assertIsNone(result["content"])
        self.assertEqual(len(self.forgejo.calls), 0)

    def test_edit_webapp_file_refuses_a_path_that_climbs_out(self):
        self.client.force_login(self.EDITOR)
        response = self.run_query(
            EDIT_WEBAPP_FILE_MUTATION,
            {
                "input": {
                    "id": str(self.GIT_WEBAPP.id),
                    "path": PATH_TRAVERSAL,
                    "oldString": "a",
                    "newString": "b",
                }
            },
        )

        result = response["data"]["editWebappFile"]
        self.assertFalse(result["success"])
        self.assertEqual(result["errors"], ["PATH_NOT_FOUND"])
        self.assertEqual(len(self.forgejo.calls), 0)
