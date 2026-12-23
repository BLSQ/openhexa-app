from unittest.mock import ANY, patch

from config.schema import schema
from hexa.core.test import GraphQLTestCase
from hexa.user_management.models import User
from hexa.webapps.models import GitWebapp, Webapp
from hexa.webapps.schema.types import WEBAPP_OPEN_FIELDS
from hexa.workspaces.models import (
    WorkspaceMembership,
    WorkspaceMembershipRole,
)
from hexa.workspaces.tests.testutils import create_workspace


class WebappsTest(GraphQLTestCase):
    UPDATE_WEBAPP_SUBDOMAIN_MUTATION = """
        mutation updateWebapp($input: UpdateWebappInput!) {
            updateWebapp(input: $input) {
                success
                errors
                webapp {
                    id
                    subdomain
                }
            }
        }
    """

    @classmethod
    def setUpTestData(cls):
        cls.USER_ROOT = User.objects.create_user(
            "root@bluesquarehub.com",
            "standardpassword",
            is_superuser=True,
        )
        cls.WS1 = create_workspace(
            name="WS1",
            description="Workspace 1",
        )
        WorkspaceMembership.objects.create(
            user=cls.USER_ROOT,
            workspace=cls.WS1,
            role=WorkspaceMembershipRole.ADMIN,
        )
        cls.WEBAPP = Webapp.objects.create(
            name="Test Webapp",
            slug="test-webapp",
            subdomain="test-webapp",
            url="http://example.com",
            workspace=cls.WS1,
            created_by=cls.USER_ROOT,
        )

    def test_webapps_query(self):
        self.client.force_login(self.USER_ROOT)
        response = self.run_query(
            """
            query webapps($workspaceSlug: String, $page: Int, $perPage: Int) {
                webapps(workspaceSlug: $workspaceSlug, page: $page, perPage: $perPage) {
                    items {
                        id
                        name
                        url
                        isFavorite
                        permissions {
                            update
                            delete
                        }
                    }
                    pageNumber
                    totalPages
                    totalItems
                }
            }
            """,
            {"workspaceSlug": self.WS1.slug, "page": 1, "perPage": 10},
        )
        self.assertEqual(1, len(response["data"]["webapps"]["items"]))
        webapp = response["data"]["webapps"]["items"][0]
        self.assertEqual(str(self.WEBAPP.id), webapp["id"])
        self.assertEqual("Test Webapp", webapp["name"])
        self.assertEqual("http://example.com", webapp["url"])
        self.assertFalse(webapp["isFavorite"])
        self.assertTrue(webapp["permissions"]["update"])
        self.assertTrue(webapp["permissions"]["delete"])

    def test_create_webapp(self):
        self.client.force_login(self.USER_ROOT)
        response = self.run_query(
            """
            mutation createWebapp($input: CreateWebappInput!) {
                createWebapp(input: $input) {
                    success
                    errors
                    webapp {
                        id
                        name
                    }
                }
            }
            """,
            {
                "input": {
                    "name": "Test Webapp",
                    "workspaceSlug": self.WS1.slug,
                    "source": {"iframe": {"url": "http://newwebapp.com"}},
                }
            },
        )
        self.assertFalse(response["data"]["createWebapp"]["success"])
        self.assertEqual(response["data"]["createWebapp"]["errors"], ["ALREADY_EXISTS"])

        response = self.run_query(
            """
            mutation createWebapp($input: CreateWebappInput!) {
                createWebapp(input: $input) {
                    success
                    errors
                    webapp {
                        id
                        name
                    }
                }
            }
            """,
            {
                "input": {
                    "name": "New Webapp",
                    "workspaceSlug": self.WS1.slug,
                    "source": {"iframe": {"url": "http://newwebapp.com"}},
                }
            },
        )
        self.assertTrue(response["data"]["createWebapp"]["success"])
        self.assertEqual(
            response["data"]["createWebapp"]["webapp"]["name"], "New Webapp"
        )

    @patch("hexa.webapps.schema.mutations.track")
    def test_create_webapp_tracks_event(self, mock_track):
        self.client.force_login(self.USER_ROOT)
        response = self.run_query(
            """
            mutation createWebapp($input: CreateWebappInput!) {
                createWebapp(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "name": "Tracked Public Webapp",
                    "workspaceSlug": self.WS1.slug,
                    "isPublic": True,
                    "source": {"iframe": {"url": "http://trackedwebapp.com"}},
                }
            },
        )
        self.assertTrue(response["data"]["createWebapp"]["success"])
        mock_track.assert_called_once_with(
            ANY,
            "webapps.webapp_created",
            {
                "workspace": self.WS1.slug,
                "webapp_type": Webapp.WebappType.IFRAME,
                "is_public": True,
            },
        )

    @patch("hexa.webapps.schema.mutations.track")
    def test_create_webapp_permission_denied_does_not_track(self, mock_track):
        viewer = User.objects.create_user("viewer@bluesquarehub.com", "password")
        WorkspaceMembership.objects.create(
            user=viewer, workspace=self.WS1, role=WorkspaceMembershipRole.VIEWER
        )
        self.client.force_login(viewer)
        response = self.run_query(
            """
            mutation createWebapp($input: CreateWebappInput!) {
                createWebapp(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "name": "Denied Webapp",
                    "workspaceSlug": self.WS1.slug,
                    "source": {"iframe": {"url": "http://deniedwebapp.com"}},
                }
            },
        )
        self.assertEqual(
            {"success": False, "errors": ["PERMISSION_DENIED"]},
            response["data"]["createWebapp"],
        )
        mock_track.assert_not_called()

    def test_update_webapp(self):
        self.client.force_login(self.USER_ROOT)
        response = self.run_query(
            """
            mutation updateWebapp($input: UpdateWebappInput!) {
                updateWebapp(input: $input) {
                    success
                    errors
                    webapp {
                        id
                        name
                    }
                }
            }
            """,
            {
                "input": {
                    "id": str(self.WEBAPP.id),
                    "name": "Updated Webapp",
                    "source": {"iframe": {"url": "http://updatedwebapp.com"}},
                }
            },
        )
        self.assertTrue(response["data"]["updateWebapp"]["success"])
        self.assertEqual(
            "Updated Webapp", response["data"]["updateWebapp"]["webapp"]["name"]
        )
        self.WEBAPP.refresh_from_db()
        self.assertEqual("http://updatedwebapp.com", self.WEBAPP.url)

    UPDATE_WEBAPP_VISIBILITY_MUTATION = """
        mutation updateWebapp($input: UpdateWebappInput!) {
            updateWebapp(input: $input) {
                success
                errors
            }
        }
    """

    def _add_editor(self):
        editor = User.objects.create_user("editor@bluesquarehub.com", "password")
        WorkspaceMembership.objects.create(
            user=editor, workspace=self.WS1, role=WorkspaceMembershipRole.EDITOR
        )
        return editor

    def test_editor_cannot_make_someone_elses_webapp_public(self):
        self.client.force_login(self._add_editor())
        response = self.run_query(
            self.UPDATE_WEBAPP_VISIBILITY_MUTATION,
            {"input": {"id": str(self.WEBAPP.id), "isPublic": True}},
        )
        self.assertEqual(
            ["PERMISSION_DENIED"], response["data"]["updateWebapp"]["errors"]
        )
        self.WEBAPP.refresh_from_db()
        self.assertFalse(self.WEBAPP.is_public)

    def test_editor_cannot_make_someone_elses_webapp_private(self):
        self.WEBAPP.is_public = True
        self.WEBAPP.save()
        self.client.force_login(self._add_editor())
        response = self.run_query(
            self.UPDATE_WEBAPP_VISIBILITY_MUTATION,
            {"input": {"id": str(self.WEBAPP.id), "isPublic": False}},
        )
        self.assertEqual(
            ["PERMISSION_DENIED"], response["data"]["updateWebapp"]["errors"]
        )
        self.WEBAPP.refresh_from_db()
        self.assertTrue(self.WEBAPP.is_public)

    def test_editor_can_update_webapp_echoing_its_visibility(self):
        self.client.force_login(self._add_editor())
        response = self.run_query(
            self.UPDATE_WEBAPP_VISIBILITY_MUTATION,
            {
                "input": {
                    "id": str(self.WEBAPP.id),
                    "name": "Renamed",
                    "isPublic": False,
                }
            },
        )
        self.assertTrue(response["data"]["updateWebapp"]["success"])

    def test_author_editor_can_make_webapp_public(self):
        editor = self._add_editor()
        self.WEBAPP.created_by = editor
        self.WEBAPP.save()
        self.client.force_login(editor)
        response = self.run_query(
            self.UPDATE_WEBAPP_VISIBILITY_MUTATION,
            {"input": {"id": str(self.WEBAPP.id), "isPublic": True}},
        )
        self.assertTrue(response["data"]["updateWebapp"]["success"])
        self.WEBAPP.refresh_from_db()
        self.assertTrue(self.WEBAPP.is_public)

    def test_webapp_share_permission(self):
        query = """
            query webapp($workspaceSlug: String!, $slug: String!) {
                webapp(workspaceSlug: $workspaceSlug, slug: $slug) {
                    permissions { update share }
                }
            }
        """
        variables = {"workspaceSlug": self.WS1.slug, "slug": self.WEBAPP.slug}
        self.client.force_login(self._add_editor())
        response = self.run_query(query, variables)
        self.assertEqual(
            {"update": True, "share": False},
            response["data"]["webapp"]["permissions"],
        )
        self.client.force_login(self.USER_ROOT)
        response = self.run_query(query, variables)
        self.assertTrue(response["data"]["webapp"]["permissions"]["share"])

    def test_update_iframe_webapp_url_with_null_subdomain(self):
        """The web app form does not expose the subdomain for iframe webapps and
        sends ``subdomain: null``; this must not block the URL update.
        """
        self.client.force_login(self.USER_ROOT)
        response = self.run_query(
            """
            mutation updateWebapp($input: UpdateWebappInput!) {
                updateWebapp(input: $input) {
                    success
                    errors
                    webapp {
                        id
                    }
                }
            }
            """,
            {
                "input": {
                    "id": str(self.WEBAPP.id),
                    "subdomain": None,
                    "source": {"iframe": {"url": "http://newurl.com"}},
                }
            },
        )
        self.assertEqual([], response["data"]["updateWebapp"]["errors"])
        self.assertTrue(response["data"]["updateWebapp"]["success"])
        self.WEBAPP.refresh_from_db()
        self.assertEqual("http://newurl.com", self.WEBAPP.url)

    def test_update_webapp_subdomain(self):
        self.client.force_login(self.USER_ROOT)

        response = self.run_query(
            self.UPDATE_WEBAPP_SUBDOMAIN_MUTATION,
            {"input": {"id": str(self.WEBAPP.id), "subdomain": "my-webapp"}},
        )
        self.assertTrue(response["data"]["updateWebapp"]["success"])
        self.assertEqual(
            "my-webapp", response["data"]["updateWebapp"]["webapp"]["subdomain"]
        )
        self.WEBAPP.refresh_from_db()
        self.assertEqual(self.WEBAPP.subdomain, "my-webapp")

    def test_update_webapp_subdomain_null_is_noop(self):
        """An explicit ``subdomain: null`` means "leave it untouched" and must
        not error. The web app form sends it for iframe webapps that do not
        expose a subdomain field.
        """
        self.client.force_login(self.USER_ROOT)
        original_subdomain = self.WEBAPP.subdomain

        response = self.run_query(
            self.UPDATE_WEBAPP_SUBDOMAIN_MUTATION,
            {"input": {"id": str(self.WEBAPP.id), "subdomain": None}},
        )
        self.assertEqual([], response["data"]["updateWebapp"]["errors"])
        self.assertTrue(response["data"]["updateWebapp"]["success"])
        self.WEBAPP.refresh_from_db()
        self.assertEqual(self.WEBAPP.subdomain, original_subdomain)

    def test_update_webapp_subdomain_empty_is_rejected(self):
        self.client.force_login(self.USER_ROOT)
        original_subdomain = self.WEBAPP.subdomain

        response = self.run_query(
            self.UPDATE_WEBAPP_SUBDOMAIN_MUTATION,
            {"input": {"id": str(self.WEBAPP.id), "subdomain": ""}},
        )
        self.assertFalse(response["data"]["updateWebapp"]["success"])
        self.assertEqual(
            response["data"]["updateWebapp"]["errors"], ["SUBDOMAIN_REQUIRED"]
        )
        self.WEBAPP.refresh_from_db()
        self.assertEqual(self.WEBAPP.subdomain, original_subdomain)

    def test_update_webapp_subdomain_and_url_together(self):
        """A single mutation updating both the subdomain and the source URL must
        persist both changes.
        """
        self.client.force_login(self.USER_ROOT)
        response = self.run_query(
            """
            mutation updateWebapp($input: UpdateWebappInput!) {
                updateWebapp(input: $input) {
                    success
                    errors
                    webapp {
                        id
                    }
                }
            }
            """,
            {
                "input": {
                    "id": str(self.WEBAPP.id),
                    "subdomain": "combined-webapp",
                    "source": {"iframe": {"url": "http://combined.com"}},
                }
            },
        )
        self.assertEqual([], response["data"]["updateWebapp"]["errors"])
        self.assertTrue(response["data"]["updateWebapp"]["success"])
        self.WEBAPP.refresh_from_db()
        self.assertEqual("combined-webapp", self.WEBAPP.subdomain)
        self.assertEqual("http://combined.com", self.WEBAPP.url)

    def test_update_webapp_url_not_persisted_when_subdomain_invalid(self):
        """The resolver assigns the new URL before validating the subdomain. If
        the subdomain is rejected, the whole update must fail atomically and the
        URL must stay unchanged.
        """
        self.client.force_login(self.USER_ROOT)
        original_url = self.WEBAPP.url

        response = self.run_query(
            """
            mutation updateWebapp($input: UpdateWebappInput!) {
                updateWebapp(input: $input) {
                    success
                    errors
                    webapp {
                        id
                    }
                }
            }
            """,
            {
                "input": {
                    "id": str(self.WEBAPP.id),
                    "subdomain": "",
                    "source": {"iframe": {"url": "http://should-not-persist.com"}},
                }
            },
        )
        self.assertFalse(response["data"]["updateWebapp"]["success"])
        self.assertEqual(
            response["data"]["updateWebapp"]["errors"], ["SUBDOMAIN_REQUIRED"]
        )
        self.WEBAPP.refresh_from_db()
        self.assertEqual(original_url, self.WEBAPP.url)

    def test_update_iframe_webapp_invalid_url_rejected(self):
        self.client.force_login(self.USER_ROOT)
        original_url = self.WEBAPP.url

        response = self.run_query(
            """
            mutation updateWebapp($input: UpdateWebappInput!) {
                updateWebapp(input: $input) {
                    success
                    errors
                    webapp {
                        id
                    }
                }
            }
            """,
            {
                "input": {
                    "id": str(self.WEBAPP.id),
                    "source": {"iframe": {"url": "not-a-valid-url"}},
                }
            },
        )
        self.assertFalse(response["data"]["updateWebapp"]["success"])
        self.assertEqual(response["data"]["updateWebapp"]["errors"], ["INVALID_URL"])
        self.WEBAPP.refresh_from_db()
        self.assertEqual(original_url, self.WEBAPP.url)

    def test_update_webapp_subdomain_not_lowercase(self):
        self.client.force_login(self.USER_ROOT)
        original_subdomain = self.WEBAPP.subdomain
        response = self.run_query(
            self.UPDATE_WEBAPP_SUBDOMAIN_MUTATION,
            {"input": {"id": str(self.WEBAPP.id), "subdomain": "MyWebapp"}},
        )
        self.assertFalse(response["data"]["updateWebapp"]["success"])
        self.assertEqual(
            response["data"]["updateWebapp"]["errors"], ["SUBDOMAIN_NOT_LOWERCASE"]
        )
        self.WEBAPP.refresh_from_db()
        self.assertEqual(self.WEBAPP.subdomain, original_subdomain)

    def test_update_webapp_subdomain_too_short(self):
        self.client.force_login(self.USER_ROOT)
        original_subdomain = self.WEBAPP.subdomain
        response = self.run_query(
            self.UPDATE_WEBAPP_SUBDOMAIN_MUTATION,
            {"input": {"id": str(self.WEBAPP.id), "subdomain": "ab"}},
        )
        self.assertFalse(response["data"]["updateWebapp"]["success"])
        self.assertEqual(
            response["data"]["updateWebapp"]["errors"], ["SUBDOMAIN_TOO_SHORT"]
        )
        self.WEBAPP.refresh_from_db()
        self.assertEqual(self.WEBAPP.subdomain, original_subdomain)

    def test_update_webapp_subdomain_has_dots(self):
        self.client.force_login(self.USER_ROOT)
        original_subdomain = self.WEBAPP.subdomain
        response = self.run_query(
            self.UPDATE_WEBAPP_SUBDOMAIN_MUTATION,
            {"input": {"id": str(self.WEBAPP.id), "subdomain": "my.webapp"}},
        )
        self.assertFalse(response["data"]["updateWebapp"]["success"])
        self.assertEqual(
            response["data"]["updateWebapp"]["errors"], ["SUBDOMAIN_HAS_DOTS"]
        )
        self.WEBAPP.refresh_from_db()
        self.assertEqual(self.WEBAPP.subdomain, original_subdomain)

    def test_update_webapp_subdomain_reserved(self):
        self.client.force_login(self.USER_ROOT)
        original_subdomain = self.WEBAPP.subdomain
        response = self.run_query(
            self.UPDATE_WEBAPP_SUBDOMAIN_MUTATION,
            {"input": {"id": str(self.WEBAPP.id), "subdomain": "admin"}},
        )
        self.assertFalse(response["data"]["updateWebapp"]["success"])
        self.assertEqual(
            response["data"]["updateWebapp"]["errors"], ["SUBDOMAIN_RESERVED"]
        )
        self.WEBAPP.refresh_from_db()
        self.assertEqual(self.WEBAPP.subdomain, original_subdomain)

    def test_update_webapp_subdomain_invalid_format(self):
        self.client.force_login(self.USER_ROOT)
        original_subdomain = self.WEBAPP.subdomain
        response = self.run_query(
            self.UPDATE_WEBAPP_SUBDOMAIN_MUTATION,
            {"input": {"id": str(self.WEBAPP.id), "subdomain": "-invalid"}},
        )
        self.assertFalse(response["data"]["updateWebapp"]["success"])
        self.assertEqual(
            response["data"]["updateWebapp"]["errors"], ["SUBDOMAIN_INVALID_FORMAT"]
        )
        self.WEBAPP.refresh_from_db()
        self.assertEqual(self.WEBAPP.subdomain, original_subdomain)

    def test_update_webapp_subdomain_already_taken(self):
        self.client.force_login(self.USER_ROOT)
        original_subdomain = self.WEBAPP.subdomain
        other_webapp = Webapp.objects.create(
            name="Other Webapp",
            slug="other-webapp",
            url="http://other.com",
            workspace=self.WS1,
            created_by=self.USER_ROOT,
            subdomain="taken",
        )
        response = self.run_query(
            self.UPDATE_WEBAPP_SUBDOMAIN_MUTATION,
            {"input": {"id": str(self.WEBAPP.id), "subdomain": "taken"}},
        )
        self.assertFalse(response["data"]["updateWebapp"]["success"])
        self.assertEqual(
            response["data"]["updateWebapp"]["errors"], ["SUBDOMAIN_ALREADY_TAKEN"]
        )
        self.WEBAPP.refresh_from_db()
        self.assertEqual(self.WEBAPP.subdomain, original_subdomain)
        other_webapp.delete()

    def test_delete_webapp(self):
        self.client.force_login(self.USER_ROOT)
        response = self.run_query(
            """
            mutation deleteWebapp($input: DeleteWebappInput!) {
                deleteWebapp(input: $input) {
                    success
                    errors
                }
            }
            """,
            {"input": {"id": str(self.WEBAPP.id)}},
        )
        self.assertTrue(response["data"]["deleteWebapp"]["success"])
        self.assertFalse(Webapp.objects.filter(id=self.WEBAPP.id).exists())
        self.assertTrue(Webapp.all_objects.get(id=self.WEBAPP.id).is_deleted)

    def test_favorites(self):
        self.client.force_login(self.USER_ROOT)
        response = self.run_query(
            """
            mutation addToFavorites($input: AddToFavoritesInput!) {
                addToFavorites(input: $input) {
                    success
                    errors
                }
            }
            """,
            {"input": {"webappId": str(self.WEBAPP.id)}},
        )
        self.assertTrue(response["data"]["addToFavorites"]["success"])
        self.assertTrue(
            self.USER_ROOT.favorite_webapps.filter(id=self.WEBAPP.id).exists()
        )

        response = self.run_query(
            """
            mutation removeFromFavorites($input: RemoveFromFavoritesInput!) {
                removeFromFavorites(input: $input) {
                    success
                    errors
                }
            }
            """,
            {"input": {"webappId": str(self.WEBAPP.id)}},
        )
        self.assertTrue(response["data"]["removeFromFavorites"]["success"])
        self.assertFalse(
            self.USER_ROOT.favorite_webapps.filter(id=self.WEBAPP.id).exists()
        )


class PublicWebappWorkspaceTest(GraphQLTestCase):
    """A public web app is readable by anyone, its workspace is not."""

    QUERY = """
        query ($workspaceSlug: String!, $slug: String!) {
            webapp(workspaceSlug: $workspaceSlug, slug: $slug) {
                name
                workspace { %s }
            }
        }
    """

    @classmethod
    def setUpTestData(cls):
        cls.MEMBER = User.objects.create_user("member@bluesquarehub.com", "password")
        cls.OUTSIDER = User.objects.create_user(
            "outsider@bluesquarehub.com", "password"
        )
        cls.WORKSPACE = create_workspace(name="WS", description="Members only")
        WorkspaceMembership.objects.create(
            user=cls.MEMBER,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.ADMIN,
        )
        cls.WEBAPP = Webapp.objects.create(
            name="Public Webapp",
            slug="public-webapp",
            subdomain="public-webapp",
            url="http://example.com",
            workspace=cls.WORKSPACE,
            created_by=cls.MEMBER,
            is_public=True,
        )

    def query_workspace(self, fields):
        return self.run_query(
            self.QUERY % fields,
            {"workspaceSlug": self.WORKSPACE.slug, "slug": self.WEBAPP.slug},
        )

    def test_anonymous_visitor_reads_which_workspace_it_is(self):
        response = self.query_workspace("slug name")
        self.assertNotIn("errors", response)
        self.assertEqual(
            {"slug": self.WORKSPACE.slug, "name": "WS"},
            response["data"]["webapp"]["workspace"],
        )

    def test_anonymous_visitor_cannot_read_the_workspace_content(self):
        for fields in (
            "connections { slug }",
            "bucket { name objects { items { key } } }",
            "database { tables { items { name } } }",
            "datasets { items { id } }",
            "members { totalItems }",
            "permissions { update }",
        ):
            with self.subTest(fields=fields):
                response = self.query_workspace(fields)
                self.assertIn("errors", response)
                self.assertIsNone(response["data"]["webapp"])

    def test_anonymous_visitor_gets_null_for_optional_fields(self):
        response = self.query_workspace("description dockerImage")
        self.assertEqual(
            {"description": None, "dockerImage": None},
            response["data"]["webapp"]["workspace"],
        )

    def test_user_outside_the_workspace_cannot_read_its_content(self):
        self.client.force_login(self.OUTSIDER)
        response = self.query_workspace("slug connections { slug }")
        self.assertIn("errors", response)
        self.assertIsNone(response["data"]["webapp"])

    def test_member_reads_the_workspace(self):
        self.client.force_login(self.MEMBER)
        response = self.query_workspace("description connections { slug }")
        self.assertNotIn("errors", response)
        self.assertEqual(
            {"description": "Members only", "connections": []},
            response["data"]["webapp"]["workspace"],
        )


class PublicWebappFieldsTest(GraphQLTestCase):
    """Visitors of a public web app read what shows it, not what is behind it."""

    QUERY = """
        query ($workspaceSlug: String!, $slug: String!) {
            webapp(workspaceSlug: $workspaceSlug, slug: $slug) { %s }
        }
    """

    @classmethod
    def setUpTestData(cls):
        cls.MEMBER = User.objects.create_user("member@bluesquarehub.com", "password")
        cls.OUTSIDER = User.objects.create_user(
            "outsider@bluesquarehub.com", "password"
        )
        cls.WORKSPACE = create_workspace(name="WS")
        WorkspaceMembership.objects.create(
            user=cls.MEMBER,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.ADMIN,
        )
        cls.WEBAPP = Webapp.objects.create(
            name="Public Webapp",
            slug="public-webapp",
            subdomain="public-webapp",
            url="http://example.com",
            workspace=cls.WORKSPACE,
            created_by=cls.MEMBER,
            is_public=True,
        )

    def query_webapp(self, fields):
        return self.run_query(
            self.QUERY % fields,
            {"workspaceSlug": self.WORKSPACE.slug, "slug": self.WEBAPP.slug},
        )

    def test_every_field_outside_the_open_ones_is_guarded(self):
        fields = schema.type_map["Webapp"].fields
        unguarded = {
            name
            for name, field in fields.items()
            if not getattr(field.resolve, "is_guarded", False)
        }
        self.assertEqual(WEBAPP_OPEN_FIELDS, unguarded)

    def test_anonymous_visitor_reads_what_the_play_page_needs(self):
        response = self.query_webapp(
            "slug name type url serveUrl isPublic showPoweredBy pointsToOpenhexaWebapp"
        )
        self.assertNotIn("errors", response)
        self.assertEqual("Public Webapp", response["data"]["webapp"]["name"])
        self.assertEqual("http://example.com", response["data"]["webapp"]["url"])

    def test_public_webapp_of_an_archived_workspace_is_not_found(self):
        self.WORKSPACE.archived = True
        self.WORKSPACE.save()
        for user in (None, self.OUTSIDER, self.MEMBER):
            if user:
                self.client.force_login(user)
            with self.subTest(user=user):
                response = self.query_webapp("name description")
                self.assertNotIn("errors", response)
                self.assertIsNone(response["data"]["webapp"])

    def test_outsiders_cannot_read_the_author_or_the_source(self):
        for user in (None, self.OUTSIDER):
            if user:
                self.client.force_login(user)
            for fields in ("createdBy { email }", "source { __typename }"):
                with self.subTest(user=user, fields=fields):
                    response = self.query_webapp(fields)
                    self.assertIn("errors", response)
                    self.assertIsNone(response["data"]["webapp"])

    @patch("hexa.git.mixins.get_forgejo_client")
    def test_outsiders_get_no_files_or_history(self, mock_get_client):
        mock_get_client.return_value.get_commits.return_value = []
        mock_get_client.return_value.get_repository_files.return_value = []
        GitWebapp.objects.create(
            workspace=self.WORKSPACE,
            name="Public Static Webapp",
            slug="public-static-webapp",
            subdomain="public-static-webapp",
            type=Webapp.WebappType.STATIC,
            created_by=self.MEMBER,
            repository="public-static-webapp",
            is_public=True,
        )

        def query():
            return self.run_query(
                self.QUERY % "files { path } versions { items { id } }",
                {"workspaceSlug": self.WORKSPACE.slug, "slug": "public-static-webapp"},
            )["data"]["webapp"]

        for user in (None, self.OUTSIDER):
            if user:
                self.client.force_login(user)
            with self.subTest(user=user):
                self.assertEqual({"files": None, "versions": None}, query())
        mock_get_client.assert_not_called()

        self.client.force_login(self.MEMBER)
        self.assertEqual({"files": [], "versions": {"items": []}}, query())

    def test_member_reads_the_author(self):
        self.client.force_login(self.MEMBER)
        response = self.query_webapp("createdBy { email } source { __typename }")
        self.assertNotIn("errors", response)
        self.assertEqual(
            {"email": self.MEMBER.email}, response["data"]["webapp"]["createdBy"]
        )
