from datetime import timedelta
from unittest.mock import MagicMock, patch

import requests_mock
from django.contrib.sessions.backends.db import SessionStore
from django.contrib.sessions.models import Session
from django.core.exceptions import ValidationError
from django.core.signing import TimestampSigner
from django.test import override_settings
from django.utils import timezone
from django_otp.plugins.otp_email.models import EmailDevice

from hexa.core.test import GraphQLTestCase, TestCase
from hexa.git.exceptions import GitFileNotFound, GitFileTooLarge
from hexa.superset.models import SupersetInstance
from hexa.user_management.models import (
    User,
)
from hexa.webapps.models import GitWebapp, SupersetWebapp, Webapp
from hexa.webapps.tests.testutils import make_upstream, read_body
from hexa.workspaces.models import (
    WorkspaceMembership,
    WorkspaceMembershipRole,
)
from hexa.workspaces.tests.testutils import create_workspace


class SupersetDashboardViewAccessTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.WORKSPACE = create_workspace(
            name="Test Workspace",
        )
        cls.SUPERSET_INSTANCE = SupersetInstance.objects.create(
            name="Superset",
            url="https://superset.example.com",
            api_username="test",
            api_password="password",
            organization=cls.WORKSPACE.organization,
        )
        cls.USER_MEMBER = User.objects.create_user(
            "member@test.com",
            "password",
        )
        cls.USER_NON_MEMBER = User.objects.create_user(
            "nonmember@test.com",
            "password",
        )
        WorkspaceMembership.objects.create(
            user=cls.USER_MEMBER,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.ADMIN,
        )

        cls.WEBAPP_PRIVATE = SupersetWebapp.create_if_has_perm(
            principal=cls.USER_MEMBER,
            workspace=cls.WORKSPACE,
            superset_instance=cls.SUPERSET_INSTANCE,
            external_dashboard_id="ext-private",
            name="Private Dashboard",
            created_by=cls.USER_MEMBER,
            is_public=False,
        )
        cls.DASHBOARD_PRIVATE = cls.WEBAPP_PRIVATE.superset_dashboard

        cls.WEBAPP_PUBLIC = SupersetWebapp.create_if_has_perm(
            principal=cls.USER_MEMBER,
            workspace=cls.WORKSPACE,
            superset_instance=cls.SUPERSET_INSTANCE,
            external_dashboard_id="ext-public",
            name="Public Dashboard",
            created_by=cls.USER_MEMBER,
            is_public=True,
        )
        cls.DASHBOARD_PUBLIC = cls.WEBAPP_PUBLIC.superset_dashboard

    def _mock_superset(self, mocker):
        mocker.post(
            "https://superset.example.com/api/v1/security/login",
            json={"access_token": "token"},
        )
        mocker.get(
            "https://superset.example.com/api/v1/security/csrf_token/",
            headers={"Set-Cookie": "cookie"},
            json={"result": "csrf"},
        )
        mocker.post(
            "https://superset.example.com/api/v1/security/guest_token/",
            json={"token": "guest_token"},
        )

    def test_anonymous_cannot_view_private_superset_dashboard(self):
        url = f"/superset/dashboard/{self.DASHBOARD_PRIVATE.id}/"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)

    def test_non_member_cannot_view_private_superset_dashboard(self):
        self.client.force_login(self.USER_NON_MEMBER)
        url = f"/superset/dashboard/{self.DASHBOARD_PRIVATE.id}/"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)

    def test_member_can_view_private_superset_dashboard(self):
        self.client.force_login(self.USER_MEMBER)
        url = f"/superset/dashboard/{self.DASHBOARD_PRIVATE.id}/"
        with requests_mock.Mocker() as mocker:
            self._mock_superset(mocker)
            response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

    def test_anonymous_can_view_public_superset_dashboard(self):
        url = f"/superset/dashboard/{self.DASHBOARD_PUBLIC.id}/"
        with requests_mock.Mocker() as mocker:
            self._mock_superset(mocker)
            response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

    def test_superset_public_banner_href_has_utm(self):
        url = f"/superset/dashboard/{self.DASHBOARD_PUBLIC.id}/"
        with requests_mock.Mocker() as mocker:
            self._mock_superset(mocker)
            response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertIn("https://www.openhexa.com/?", body)
        self.assertIn("utm_content=superset", body)
        self.assertIn("utm_campaign=powered-by-openhexa-banner", body)
        self.assertIn("nofollow", body)

    def test_non_member_can_view_public_superset_dashboard(self):
        self.client.force_login(self.USER_NON_MEMBER)
        url = f"/superset/dashboard/{self.DASHBOARD_PUBLIC.id}/"
        with requests_mock.Mocker() as mocker:
            self._mock_superset(mocker)
            response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

    def test_public_superset_dashboard_of_archived_workspace_is_not_found(self):
        self.WORKSPACE.archived = True
        self.WORKSPACE.save()
        url = f"/superset/dashboard/{self.DASHBOARD_PUBLIC.id}/"
        with requests_mock.Mocker() as mocker:
            self._mock_superset(mocker)
            response = self.client.get(url)
        self.assertEqual(response.status_code, 404)
        self.assertFalse(mocker.called)


class IframeWebappAccessTest(GraphQLTestCase):
    WEBAPP_QUERY = """
        query Webapp($workspaceSlug: String!, $slug: String!) {
            webapp(workspaceSlug: $workspaceSlug, slug: $slug) {
                id
                name
            }
        }
    """

    @classmethod
    def setUpTestData(cls):
        cls.USER_ADMIN = User.objects.create_user(
            "admin@iframe-test.com",
            "password",
        )
        cls.USER_NON_MEMBER = User.objects.create_user(
            "nonmember@iframe-test.com",
            "password",
        )
        cls.WORKSPACE = create_workspace(name="Iframe Workspace")
        WorkspaceMembership.objects.create(
            user=cls.USER_ADMIN,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.ADMIN,
        )
        cls.WEBAPP_PRIVATE = Webapp.objects.create_if_has_perm(
            cls.USER_ADMIN,
            cls.WORKSPACE,
            name="Private Iframe",
            created_by=cls.USER_ADMIN,
            url="https://example.com",
            is_public=False,
        )
        cls.WEBAPP_PUBLIC = Webapp.objects.create_if_has_perm(
            cls.USER_ADMIN,
            cls.WORKSPACE,
            name="Public Iframe",
            created_by=cls.USER_ADMIN,
            url="https://example.com",
            is_public=True,
        )

    def _query_webapp(self, webapp):
        return self.run_query(
            self.WEBAPP_QUERY,
            variables={
                "workspaceSlug": self.WORKSPACE.slug,
                "slug": webapp.slug,
            },
        )

    def test_anonymous_cannot_access_private_webapp(self):
        result = self._query_webapp(self.WEBAPP_PRIVATE)
        self.assertIsNone(result["data"]["webapp"])

    def test_anonymous_can_access_public_webapp(self):
        result = self._query_webapp(self.WEBAPP_PUBLIC)
        self.assertIsNotNone(result["data"]["webapp"])
        self.assertEqual(result["data"]["webapp"]["name"], "Public Iframe")

    def test_non_member_cannot_access_private_webapp(self):
        self.client.force_login(self.USER_NON_MEMBER)
        result = self._query_webapp(self.WEBAPP_PRIVATE)
        self.assertIsNone(result["data"]["webapp"])

    def test_non_member_can_access_public_webapp(self):
        self.client.force_login(self.USER_NON_MEMBER)
        result = self._query_webapp(self.WEBAPP_PUBLIC)
        self.assertIsNotNone(result["data"]["webapp"])
        self.assertEqual(result["data"]["webapp"]["name"], "Public Iframe")

    def test_member_can_access_private_webapp(self):
        self.client.force_login(self.USER_ADMIN)
        result = self._query_webapp(self.WEBAPP_PRIVATE)
        self.assertIsNotNone(result["data"]["webapp"])
        self.assertEqual(result["data"]["webapp"]["name"], "Private Iframe")

    def test_member_can_access_public_webapp(self):
        self.client.force_login(self.USER_ADMIN)
        result = self._query_webapp(self.WEBAPP_PUBLIC)
        self.assertIsNotNone(result["data"]["webapp"])
        self.assertEqual(result["data"]["webapp"]["name"], "Public Iframe")


class WebappURLValidationTest(GraphQLTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user("xss@test.com", "password")
        cls.WORKSPACE = create_workspace(name="XSS Workspace")
        WorkspaceMembership.objects.create(
            user=cls.USER,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.ADMIN,
        )

    def test_create_webapp_with_javascript_url_rejected(self):
        with self.assertRaises(ValidationError):
            Webapp.objects.create_if_has_perm(
                self.USER,
                self.WORKSPACE,
                name="XSS Webapp",
                created_by=self.USER,
                url="javascript:alert('XSS')",
            )

    def test_create_webapp_with_data_url_rejected(self):
        with self.assertRaises(ValidationError):
            Webapp.objects.create_if_has_perm(
                self.USER,
                self.WORKSPACE,
                name="Data Webapp",
                created_by=self.USER,
                url="data:text/html,<script>alert('XSS')</script>",
            )

    def test_create_webapp_with_https_url_accepted(self):
        webapp = Webapp.objects.create_if_has_perm(
            self.USER,
            self.WORKSPACE,
            name="HTTPS Webapp",
            created_by=self.USER,
            url="https://example.com",
        )
        self.assertEqual(webapp.url, "https://example.com")

    def test_update_webapp_with_javascript_url_rejected(self):
        webapp = Webapp.objects.create_if_has_perm(
            self.USER,
            self.WORKSPACE,
            name="Safe Webapp",
            created_by=self.USER,
            url="https://example.com",
        )
        self.client.force_login(self.USER)
        result = self.run_query(
            """
            mutation UpdateWebapp($input: UpdateWebappInput!) {
                updateWebapp(input: $input) {
                    success
                    errors
                }
            }
            """,
            variables={
                "input": {
                    "id": str(webapp.id),
                    "source": {"iframe": {"url": "javascript:alert('XSS')"}},
                }
            },
        )
        self.assertFalse(result["data"]["updateWebapp"]["success"])
        self.assertIn("INVALID_URL", result["data"]["updateWebapp"]["errors"])
        webapp.refresh_from_db()
        self.assertEqual(webapp.url, "https://example.com")


@override_settings(
    WEBAPPS_DOMAIN="webapps.localhost:8000",
    ALLOWED_HOSTS=["*"],
)
class GitWebappServeViewTest(TestCase):
    SUBDOMAIN_BASE = "webapps.localhost:8000"

    @classmethod
    def setUpTestData(cls):
        cls.USER_MEMBER = User.objects.create_user(
            "servemember@test.com",
            "password",
        )
        cls.USER_NON_MEMBER = User.objects.create_user(
            "servenonmember@test.com",
            "password",
        )
        cls.WORKSPACE = create_workspace(
            name="Serve Workspace",
            slug="serve-workspace",
        )
        WorkspaceMembership.objects.create(
            user=cls.USER_MEMBER,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.ADMIN,
        )

        cls.PRIVATE_WEBAPP = GitWebapp.objects.create(
            workspace=cls.WORKSPACE,
            name="Private Git App",
            slug="private-git-app",
            subdomain="private-git-app",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER_MEMBER,
            repository="webapp-private",
            published_commit="sha-published",
            is_public=False,
        )

        cls.PUBLIC_WEBAPP = GitWebapp.objects.create(
            workspace=cls.WORKSPACE,
            name="Public Git App",
            slug="public-git-app",
            subdomain="public-git-app",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER_MEMBER,
            repository="webapp-public",
            published_commit="sha-public",
            is_public=True,
        )

        cls.UNPUBLISHED_WEBAPP = GitWebapp.objects.create(
            workspace=cls.WORKSPACE,
            name="Unpublished Git App",
            slug="unpublished-git-app",
            subdomain="unpublished-git-app",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER_MEMBER,
            repository="webapp-unpublished",
            is_public=True,
        )

    def _subdomain_host(self, webapp):
        return f"{webapp.subdomain}.{self.SUBDOMAIN_BASE}"

    def _get(self, webapp, path="/", **kwargs):
        return self.client.get(path, HTTP_HOST=self._subdomain_host(webapp), **kwargs)

    def _create_webapp_session(self, webapp, user):
        session = SessionStore()
        session.set_expiry(3600)
        session["user_id"] = str(user.pk)
        session["webapp_id"] = str(webapp.pk)
        session.create()
        self.client.cookies["hexa_webapp_session"] = session.session_key

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_public_webapp_can_be_framed_by_any_site(self, mock_get_client):
        mock_get_client.return_value.get_file.return_value = b"<html></html>"

        response = self._get(self.PUBLIC_WEBAPP)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Security-Policy"], "frame-ancestors *")
        self.assertNotIn("X-Frame-Options", response)

    @override_settings(
        BASE_URL="http://localhost:8000",
        NEW_FRONTEND_DOMAIN="http://localhost:3000",
        WEBAPPS_ADDITIONAL_FRAME_ANCESTORS=["http://localhost:3020"],
    )
    @patch("hexa.webapps.views.get_forgejo_client")
    def test_private_webapp_can_only_be_framed_by_openhexa(self, mock_get_client):
        mock_get_client.return_value.get_file.return_value = b"<html></html>"
        self._create_webapp_session(self.PRIVATE_WEBAPP, self.USER_MEMBER)

        response = self._get(self.PRIVATE_WEBAPP)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response["Content-Security-Policy"],
            "frame-ancestors 'self' http://localhost:8000 http://localhost:3000 "
            "http://localhost:3020",
        )
        self.assertNotIn("X-Frame-Options", response)

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_serve_index_html(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.return_value = b"<h1>Hello World</h1>"
        mock_get_client.return_value = mock_client

        self._create_webapp_session(self.PRIVATE_WEBAPP, self.USER_MEMBER)
        response = self._get(self.PRIVATE_WEBAPP)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"<h1>Hello World</h1>")
        self.assertEqual(response["Content-Type"], "text/html")

        mock_client.get_file.assert_called_once_with(
            "webapp-private",
            "index.html",
            "sha-published",
            org_slug=self.WORKSPACE.organization.slug,
        )

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_serve_css_file(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.stream_file.return_value = make_upstream(b"body { color: red; }")
        mock_get_client.return_value = mock_client

        self._create_webapp_session(self.PRIVATE_WEBAPP, self.USER_MEMBER)
        response = self._get(self.PRIVATE_WEBAPP, "/style.css")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(read_body(response), b"body { color: red; }")
        self.assertEqual(response["Content-Type"], "text/css")

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_serve_js_file(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.stream_file.return_value = make_upstream(b"console.log('hello');")
        mock_get_client.return_value = mock_client

        self._create_webapp_session(self.PRIVATE_WEBAPP, self.USER_MEMBER)
        response = self._get(self.PRIVATE_WEBAPP, "/script.js")

        self.assertEqual(response.status_code, 200)
        self.assertIn("javascript", response["Content-Type"])

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_serve_html_too_large_returns_error(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.side_effect = GitFileTooLarge("index.html", 108570598)
        mock_get_client.return_value = mock_client

        self._create_webapp_session(self.PRIVATE_WEBAPP, self.USER_MEMBER)
        response = self._get(self.PRIVATE_WEBAPP)

        self.assertEqual(response.status_code, 500)
        self.assertNotEqual(response.content, b"")

    def test_serve_nonexistent_webapp(self):
        response = self.client.get("/", HTTP_HOST=f"nonexistent.{self.SUBDOMAIN_BASE}")
        self.assertEqual(response.status_code, 404)

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_serve_unpublished_webapp(self, mock_get_client):
        response = self._get(self.UNPUBLISHED_WEBAPP)
        self.assertEqual(response.status_code, 404)

    def test_anonymous_redirected_to_auth_for_private_webapp(self):
        response = self._get(self.PRIVATE_WEBAPP)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/auth-token/", response["Location"])

    def test_non_member_redirected_to_auth_for_private_webapp(self):
        response = self._get(self.PRIVATE_WEBAPP)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/auth-token/", response["Location"])

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_member_can_access_private_webapp(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.return_value = b"<html>private</html>"
        mock_get_client.return_value = mock_client

        self._create_webapp_session(self.PRIVATE_WEBAPP, self.USER_MEMBER)
        response = self._get(self.PRIVATE_WEBAPP)
        self.assertEqual(response.status_code, 200)

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_anonymous_can_access_public_webapp(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.return_value = b"<html>public</html>"
        mock_get_client.return_value = mock_client

        response = self._get(self.PUBLIC_WEBAPP)
        self.assertEqual(response.status_code, 200)

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_non_member_can_access_public_webapp(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.return_value = b"<html>public</html>"
        mock_get_client.return_value = mock_client

        response = self._get(self.PUBLIC_WEBAPP)
        self.assertEqual(response.status_code, 200)

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_serve_file_not_found_in_forgejo(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.side_effect = GitFileNotFound("nonexistent.html")
        mock_get_client.return_value = mock_client

        self._create_webapp_session(self.PRIVATE_WEBAPP, self.USER_MEMBER)
        response = self._get(self.PRIVATE_WEBAPP, "/nonexistent.html")
        self.assertEqual(response.status_code, 404)

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_serve_nested_path(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.stream_file.return_value = make_upstream(
            b".icon { display: block; }"
        )
        mock_get_client.return_value = mock_client

        self._create_webapp_session(self.PRIVATE_WEBAPP, self.USER_MEMBER)
        response = self._get(self.PRIVATE_WEBAPP, "/assets/icons/style.css")

        self.assertEqual(response.status_code, 200)
        mock_client.stream_file.assert_called_once_with(
            "webapp-private",
            "assets/icons/style.css",
            "sha-published",
            org_slug=self.WORKSPACE.organization.slug,
            headers={},
        )

    def test_invalid_session_cookie_redirects_to_auth(self):
        self.client.cookies["hexa_webapp_session"] = "nonexistent-session-key"
        response = self._get(self.PRIVATE_WEBAPP)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/auth-token/", response["Location"])

    def test_session_for_wrong_webapp_redirects_to_auth(self):
        session = SessionStore()
        session.set_expiry(3600)
        session["user_id"] = str(self.USER_MEMBER.pk)
        session["webapp_id"] = str(self.PUBLIC_WEBAPP.pk)
        session.create()

        self.client.cookies["hexa_webapp_session"] = session.session_key
        response = self._get(self.PRIVATE_WEBAPP)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/auth-token/", response["Location"])

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_session_of_deactivated_user_redirects_to_auth(self, mock_get_client):
        mock_get_client.return_value.get_file.return_value = b"<html></html>"
        self._create_webapp_session(self.PRIVATE_WEBAPP, self.USER_MEMBER)
        User.objects.filter(pk=self.USER_MEMBER.pk).update(is_active=False)

        response = self._get(self.PRIVATE_WEBAPP)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/auth-token/", response["Location"])

    def test_graphql_proxy_on_public_subdomain_only_accepts_post(self):
        response = self.client.get(
            "/graphql/", HTTP_HOST=self._subdomain_host(self.PUBLIC_WEBAPP)
        )
        self.assertEqual(response.status_code, 405)


@override_settings(
    WEBAPPS_DOMAIN="webapps.localhost:8000",
    ALLOWED_HOSTS=["*"],
    BASE_URL="http://localhost:8000",
)
class AuthTokenViewTest(TestCase):
    SUBDOMAIN_BASE = "webapps.localhost:8000"

    @classmethod
    def setUpTestData(cls):
        cls.USER_MEMBER = User.objects.create_user(
            "authmember@test.com",
            "password",
        )
        cls.USER_NON_MEMBER = User.objects.create_user(
            "authnonmember@test.com",
            "password",
        )
        cls.WORKSPACE = create_workspace(
            name="Auth Workspace",
            slug="auth-workspace",
        )
        WorkspaceMembership.objects.create(
            user=cls.USER_MEMBER,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.ADMIN,
        )
        cls.PRIVATE_WEBAPP = GitWebapp.objects.create(
            workspace=cls.WORKSPACE,
            name="Auth Private App",
            slug="auth-private-app",
            subdomain="auth-private-app",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER_MEMBER,
            repository="webapp-auth",
            published_commit="sha-auth",
            is_public=False,
        )
        cls.PUBLIC_WEBAPP = GitWebapp.objects.create(
            workspace=cls.WORKSPACE,
            name="Auth Public App",
            slug="auth-public-app",
            subdomain="auth-public-app",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER_MEMBER,
            repository="webapp-auth-pub",
            published_commit="sha-pub",
            is_public=True,
        )

    def _auth_token_url(self, webapp):
        return f"/webapps/{webapp.pk}/auth-token/"

    def _webapp_url(self, webapp, path="/"):
        return f"http://{webapp.subdomain}.{self.SUBDOMAIN_BASE}{path}"

    def test_member_gets_token_redirect(self):
        self.client.force_login(self.USER_MEMBER)
        next_url = self._webapp_url(self.PRIVATE_WEBAPP)
        response = self.client.get(
            self._auth_token_url(self.PRIVATE_WEBAPP), {"next": next_url}
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("auth_token=", response["Location"])
        self.assertTrue(response["Location"].startswith(next_url))

    def test_non_member_forbidden(self):
        self.client.force_login(self.USER_NON_MEMBER)
        next_url = self._webapp_url(self.PRIVATE_WEBAPP)
        response = self.client.get(
            self._auth_token_url(self.PRIVATE_WEBAPP), {"next": next_url}
        )
        self.assertEqual(response.status_code, 403)

    def test_public_webapp_grants_token_to_anyone(self):
        self.client.force_login(self.USER_NON_MEMBER)
        next_url = self._webapp_url(self.PUBLIC_WEBAPP)
        response = self.client.get(
            self._auth_token_url(self.PUBLIC_WEBAPP), {"next": next_url}
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("auth_token=", response["Location"])

    def test_missing_next_parameter(self):
        self.client.force_login(self.USER_MEMBER)
        response = self.client.get(self._auth_token_url(self.PRIVATE_WEBAPP))
        self.assertEqual(response.status_code, 400)

    def test_mismatched_subdomain_rejected(self):
        self.client.force_login(self.USER_MEMBER)
        wrong_url = f"http://evil.{self.SUBDOMAIN_BASE}/"
        response = self.client.get(
            self._auth_token_url(self.PRIVATE_WEBAPP), {"next": wrong_url}
        )
        self.assertEqual(response.status_code, 400)


@override_settings(
    WEBAPPS_DOMAIN="webapps.localhost:8000",
    ALLOWED_HOSTS=["*"],
    BASE_URL="http://localhost:8000",
)
class MiddlewareAuthTokenExchangeTest(TestCase):
    SUBDOMAIN_BASE = "webapps.localhost:8000"

    @classmethod
    def setUpTestData(cls):
        cls.USER_MEMBER = User.objects.create_user(
            "mwmember@test.com",
            "password",
        )
        cls.USER_NON_MEMBER = User.objects.create_user(
            "mwnonmember@test.com",
            "password",
        )
        cls.WORKSPACE = create_workspace(
            name="MW Workspace",
            slug="mw-workspace",
        )
        WorkspaceMembership.objects.create(
            user=cls.USER_MEMBER,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.ADMIN,
        )
        cls.PRIVATE_WEBAPP = GitWebapp.objects.create(
            workspace=cls.WORKSPACE,
            name="MW Private App",
            slug="mw-private-app",
            subdomain="mw-private-app",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER_MEMBER,
            repository="webapp-mw",
            published_commit="sha-mw",
            is_public=False,
        )
        cls.OTHER_WEBAPP = GitWebapp.objects.create(
            workspace=cls.WORKSPACE,
            name="MW Other App",
            slug="mw-other-app",
            subdomain="mw-other-app",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER_MEMBER,
            repository="webapp-mw-other",
            published_commit="sha-other",
            is_public=False,
        )

    def _subdomain_host(self, webapp):
        return f"{webapp.subdomain}.{self.SUBDOMAIN_BASE}"

    def _sign_token(self, user, subdomain):
        signer = TimestampSigner()
        return signer.sign_object({"user_id": str(user.id), "subdomain": subdomain})

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_valid_token_creates_session_and_redirects(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.return_value = b"<html>ok</html>"
        mock_get_client.return_value = mock_client

        token = self._sign_token(self.USER_MEMBER, self.PRIVATE_WEBAPP.subdomain)

        host = self._subdomain_host(self.PRIVATE_WEBAPP)
        response = self.client.get(
            "/",
            {"auth_token": token},
            HTTP_HOST=host,
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/")
        self.assertIn("hexa_webapp_session", response.cookies)

        session_key = response.cookies["hexa_webapp_session"].value
        session = SessionStore(session_key=session_key)
        self.assertEqual(session["user_id"], str(self.USER_MEMBER.pk))
        self.assertEqual(session["webapp_id"], str(self.PRIVATE_WEBAPP.pk))

        response = self.client.get("/", HTTP_HOST=host)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"<html>ok</html>")

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_full_auth_flow_token_then_session(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.return_value = b"<html>private</html>"
        mock_get_client.return_value = mock_client

        token = self._sign_token(self.USER_MEMBER, self.PRIVATE_WEBAPP.subdomain)
        host = self._subdomain_host(self.PRIVATE_WEBAPP)

        response = self.client.get("/", {"auth_token": token}, HTTP_HOST=host)
        self.assertEqual(response.status_code, 302)
        self.assertIn("hexa_webapp_session", response.cookies)

        response = self.client.get("/", HTTP_HOST=host)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"<html>private</html>")

    def test_tampered_token_redirects_to_auth(self):
        response = self.client.get(
            "/",
            {"auth_token": "bad-token"},
            HTTP_HOST=self._subdomain_host(self.PRIVATE_WEBAPP),
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/auth-token/", response["Location"])

    def test_token_for_wrong_subdomain_forbidden(self):
        token = self._sign_token(self.USER_MEMBER, self.OTHER_WEBAPP.subdomain)
        response = self.client.get(
            "/",
            {"auth_token": token},
            HTTP_HOST=self._subdomain_host(self.PRIVATE_WEBAPP),
        )
        self.assertEqual(response.status_code, 403)

    def test_token_for_non_member_forbidden(self):
        token = self._sign_token(self.USER_NON_MEMBER, self.PRIVATE_WEBAPP.subdomain)
        response = self.client.get(
            "/",
            {"auth_token": token},
            HTTP_HOST=self._subdomain_host(self.PRIVATE_WEBAPP),
        )
        self.assertEqual(response.status_code, 403)

    def test_token_for_deactivated_user_redirects_to_auth(self):
        token = self._sign_token(self.USER_MEMBER, self.PRIVATE_WEBAPP.subdomain)
        User.objects.filter(pk=self.USER_MEMBER.pk).update(is_active=False)

        response = self.client.get(
            "/",
            {"auth_token": token},
            HTTP_HOST=self._subdomain_host(self.PRIVATE_WEBAPP),
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/auth-token/", response["Location"])
        self.assertNotIn("hexa_webapp_session", response.cookies)

    def test_token_preserves_query_params(self):
        token = self._sign_token(self.USER_MEMBER, self.PRIVATE_WEBAPP.subdomain)
        response = self.client.get(
            "/page",
            {"auth_token": token, "foo": "bar"},
            HTTP_HOST=self._subdomain_host(self.PRIVATE_WEBAPP),
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/page?foo=bar")


@override_settings(
    WEBAPPS_DOMAIN="webapps.localhost:8000",
    ALLOWED_HOSTS=["*"],
    BASE_URL="http://localhost:8000",
)
class PreviewSessionSubdomainTest(TestCase):
    """The session key lives as the first DNS label of the host. Third-party
    cookie blocking (Safari ITP, incognito, Firefox strict) can't break the
    iframe preview because no cookie is in the flow.
    """

    SUBDOMAIN_BASE = "webapps.localhost:8000"

    @classmethod
    def setUpTestData(cls):
        cls.USER_MEMBER = User.objects.create_user("psm@test.com", "password")
        cls.USER_NON_MEMBER = User.objects.create_user("psnm@test.com", "password")
        cls.WORKSPACE = create_workspace(name="PS Workspace", slug="ps-workspace")
        WorkspaceMembership.objects.create(
            user=cls.USER_MEMBER,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.ADMIN,
        )
        cls.PRIVATE_WEBAPP = GitWebapp.objects.create(
            workspace=cls.WORKSPACE,
            name="PS Private",
            slug="ps-private",
            subdomain="ps-private",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER_MEMBER,
            repository="webapp-ps",
            published_commit="sha-ps",
            is_public=False,
        )

    def _mint_session(self, user, webapp):
        session = SessionStore()
        session.set_expiry(3600)
        session["user_id"] = str(user.pk)
        session["webapp_id"] = str(webapp.pk)
        session.create()
        return session.session_key

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_session_key_subdomain_serves_content(self, mock_get_client):
        mock_get_client.return_value.get_file.return_value = b"<html>preview</html>"

        session_key = self._mint_session(self.USER_MEMBER, self.PRIVATE_WEBAPP)
        response = self.client.get(
            "/", HTTP_HOST=f"{session_key}.{self.SUBDOMAIN_BASE}"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"<html>preview</html>")

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_session_key_subdomain_serves_subresources_without_cookie(
        self, mock_get_client
    ):
        mock_get_client.return_value.stream_file.return_value = make_upstream(
            b"body { color: red; }"
        )

        session_key = self._mint_session(self.USER_MEMBER, self.PRIVATE_WEBAPP)
        response = self.client.get(
            "/style.css", HTTP_HOST=f"{session_key}.{self.SUBDOMAIN_BASE}"
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"color: red", read_body(response))

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_session_key_response_sets_referrer_policy(self, mock_get_client):
        mock_get_client.return_value.get_file.return_value = b"<html>preview</html>"

        session_key = self._mint_session(self.USER_MEMBER, self.PRIVATE_WEBAPP)
        response = self.client.get(
            "/", HTTP_HOST=f"{session_key}.{self.SUBDOMAIN_BASE}"
        )
        self.assertEqual(response.get("Referrer-Policy"), "no-referrer")

    def test_invalid_session_key_subdomain_falls_through_to_404(self):
        # 32 lowercase-alphanumeric chars that isn't a real session key
        fake_key = "z" * 32
        response = self.client.get("/", HTTP_HOST=f"{fake_key}.{self.SUBDOMAIN_BASE}")
        self.assertEqual(response.status_code, 404)

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_non_session_key_subdomain_uses_webapp_slug_lookup(self, mock_get_client):
        # Existing webapp slug lookup still works: subdomain doesn't match
        # the session-key pattern (has a hyphen, wrong length) so it falls
        # through to `Webapp.objects.get(subdomain=…)`.
        response = self.client.get(
            "/", HTTP_HOST=f"{self.PRIVATE_WEBAPP.subdomain}.{self.SUBDOMAIN_BASE}"
        )
        # Private webapp without a session → redirect to auth-token URL
        self.assertEqual(response.status_code, 302)
        self.assertIn("/auth-token/", response["Location"])

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_expired_session_key_subdomain_refuses_access(self, mock_get_client):
        """Once the underlying django_session row is past its expire_date,
        the session-key URL must stop serving content — Django's session
        loader filters on expire_date__gt=now, so our middleware falls
        through and returns 404.
        """
        mock_get_client.return_value.get_file.return_value = b"<html>preview</html>"

        session_key = self._mint_session(self.USER_MEMBER, self.PRIVATE_WEBAPP)

        # Sanity: it works while live.
        live = self.client.get("/", HTTP_HOST=f"{session_key}.{self.SUBDOMAIN_BASE}")
        self.assertEqual(live.status_code, 200)

        # Force expiry by backdating the row.
        Session.objects.filter(session_key=session_key).update(
            expire_date=timezone.now() - timedelta(minutes=1)
        )

        dead = self.client.get("/", HTTP_HOST=f"{session_key}.{self.SUBDOMAIN_BASE}")
        self.assertEqual(dead.status_code, 404)


@override_settings(
    WEBAPPS_DOMAIN="webapps.localhost:8000",
    ALLOWED_HOSTS=["*"],
)
class PoweredByBannerTest(TestCase):
    SUBDOMAIN_BASE = "webapps.localhost:8000"

    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user("banner@test.com", "password")
        cls.WORKSPACE = create_workspace(
            name="Banner Workspace",
            slug="banner-workspace",
        )
        WorkspaceMembership.objects.create(
            user=cls.USER,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.ADMIN,
        )

        cls.PUBLIC_STATIC = GitWebapp.objects.create(
            workspace=cls.WORKSPACE,
            name="Public Static",
            slug="public-static",
            subdomain="public-static",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER,
            repository="webapp-pub-static",
            published_commit="sha-pub",
            is_public=True,
            show_powered_by=True,
        )

        cls.PUBLIC_STATIC_NO_BANNER = GitWebapp.objects.create(
            workspace=cls.WORKSPACE,
            name="Public Static No Banner",
            slug="public-static-no-banner",
            subdomain="pub-static-no-banner",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER,
            repository="webapp-pub-no-banner",
            published_commit="sha-pub-nb",
            is_public=True,
            show_powered_by=False,
        )

        cls.PRIVATE_STATIC = GitWebapp.objects.create(
            workspace=cls.WORKSPACE,
            name="Private Static",
            slug="private-static",
            subdomain="private-static",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER,
            repository="webapp-priv-static",
            published_commit="sha-priv",
            is_public=False,
        )

        cls.PUBLIC_IFRAME = Webapp.objects.create(
            workspace=cls.WORKSPACE,
            name="Public Iframe",
            slug="public-iframe-banner",
            subdomain="public-iframe-banner",
            type=Webapp.WebappType.IFRAME,
            created_by=cls.USER,
            url="https://example.com",
            is_public=True,
            show_powered_by=True,
        )

        cls.PUBLIC_IFRAME_NO_BANNER = Webapp.objects.create(
            workspace=cls.WORKSPACE,
            name="Public Iframe No Banner",
            slug="pub-iframe-no-banner",
            subdomain="pub-iframe-no-banner",
            type=Webapp.WebappType.IFRAME,
            created_by=cls.USER,
            url="https://example.com",
            is_public=True,
            show_powered_by=False,
        )

    def _subdomain_host(self, webapp):
        return f"{webapp.subdomain}.{self.SUBDOMAIN_BASE}"

    def _create_webapp_session(self, webapp, user):
        session = SessionStore()
        session.set_expiry(3600)
        session["user_id"] = str(user.pk)
        session["webapp_id"] = str(webapp.pk)
        session.create()
        self.client.cookies["hexa_webapp_session"] = session.session_key

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_static_public_anonymous_has_banner(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.return_value = b"<html><body><h1>Hi</h1></body></html>"
        mock_get_client.return_value = mock_client

        response = self.client.get(
            "/", HTTP_HOST=self._subdomain_host(self.PUBLIC_STATIC)
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Powered by", response.content)
        self.assertIn(b"openhexa.com", response.content)

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_static_public_anonymous_show_powered_by_false_no_banner(
        self, mock_get_client
    ):
        mock_client = MagicMock()
        mock_client.get_file.return_value = b"<html><body><h1>Hi</h1></body></html>"
        mock_get_client.return_value = mock_client

        response = self.client.get(
            "/", HTTP_HOST=self._subdomain_host(self.PUBLIC_STATIC_NO_BANNER)
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b"Powered by", response.content)

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_static_private_authenticated_no_banner(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.return_value = b"<html><body><h1>Hi</h1></body></html>"
        mock_get_client.return_value = mock_client

        self._create_webapp_session(self.PRIVATE_STATIC, self.USER)
        response = self.client.get(
            "/", HTTP_HOST=self._subdomain_host(self.PRIVATE_STATIC)
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b"Powered by", response.content)

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_static_banner_not_injected_in_css(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.stream_file.return_value = make_upstream(b"body { color: red; }")
        mock_get_client.return_value = mock_client

        response = self.client.get(
            "/style.css", HTTP_HOST=self._subdomain_host(self.PUBLIC_STATIC)
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b"Powered by", read_body(response))

    def test_iframe_public_anonymous_has_banner(self):
        response = self.client.get(
            "/", HTTP_HOST=self._subdomain_host(self.PUBLIC_IFRAME)
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Powered by", response.content)
        self.assertIn(b"oh-banner", response.content)

    def test_iframe_public_anonymous_show_powered_by_false_no_banner(self):
        response = self.client.get(
            "/", HTTP_HOST=self._subdomain_host(self.PUBLIC_IFRAME_NO_BANNER)
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b"Powered by", response.content)

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_static_public_with_auth_token_no_banner(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.return_value = b"<html><body><h1>Hi</h1></body></html>"
        mock_get_client.return_value = mock_client

        signer = TimestampSigner()
        token = signer.sign_object(
            {"user_id": str(self.USER.id), "subdomain": self.PUBLIC_STATIC.subdomain}
        )
        response = self.client.get(
            "/",
            {"auth_token": token},
            HTTP_HOST=self._subdomain_host(self.PUBLIC_STATIC),
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b"Powered by", response.content)

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_static_banner_href_has_utm(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.return_value = b"<html><body><h1>Hi</h1></body></html>"
        mock_get_client.return_value = mock_client

        response = self.client.get(
            "/", HTTP_HOST=self._subdomain_host(self.PUBLIC_STATIC)
        )
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertIn("https://www.openhexa.com/?", body)
        self.assertIn("utm_campaign=powered-by-openhexa-banner", body)
        self.assertIn("utm_content=static", body)
        self.assertIn("utm_medium=referral", body)
        self.assertIn('rel="nofollow noopener noreferrer"', body)

    def test_iframe_banner_href_has_utm(self):
        response = self.client.get(
            "/", HTTP_HOST=self._subdomain_host(self.PUBLIC_IFRAME)
        )
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertIn("https://www.openhexa.com/?", body)
        self.assertIn("utm_content=iframe", body)
        self.assertIn("utm_campaign=powered-by-openhexa-banner", body)
        self.assertIn("nofollow", body)


@override_settings(
    WEBAPPS_DOMAIN="webapps.localhost:8000",
    ALLOWED_HOSTS=["*"],
)
class WebappCacheHeadersTest(TestCase):
    """Cache headers are the lever that makes preview content stay fresh: the
    ETag is bound to `published_commit` (so a new publish flips the validator
    immediately) and `Cache-Control: no-cache` forces clients to revalidate
    every request instead of trusting a time window. A matching
    `If-None-Match` is answered with 304 *before* hitting Forgejo.
    """

    SUBDOMAIN_BASE = "webapps.localhost:8000"

    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user("cache@test.com", "password")
        cls.WORKSPACE = create_workspace(
            name="Cache Workspace",
            slug="cache-workspace",
        )
        WorkspaceMembership.objects.create(
            user=cls.USER,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.ADMIN,
        )
        cls.PUBLIC_WEBAPP = GitWebapp.objects.create(
            workspace=cls.WORKSPACE,
            name="Cache Public",
            slug="cache-public",
            subdomain="cache-public",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER,
            repository="cache-public-repo",
            published_commit="sha-public-v1",
            is_public=True,
        )
        cls.PRIVATE_WEBAPP = GitWebapp.objects.create(
            workspace=cls.WORKSPACE,
            name="Cache Private",
            slug="cache-private",
            subdomain="cache-private",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER,
            repository="cache-private-repo",
            published_commit="sha-private-v1",
            is_public=False,
        )
        cls.UNPUBLISHED_WEBAPP = GitWebapp.objects.create(
            workspace=cls.WORKSPACE,
            name="Cache Unpublished",
            slug="cache-unpublished",
            subdomain="cache-unpublished",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER,
            repository="cache-unpublished-repo",
            is_public=True,
        )

    def _subdomain_host(self, webapp):
        return f"{webapp.subdomain}.{self.SUBDOMAIN_BASE}"

    def _create_webapp_session(self, webapp, user):
        session = SessionStore()
        session.set_expiry(3600)
        session["user_id"] = str(user.pk)
        session["webapp_id"] = str(webapp.pk)
        session.create()
        self.client.cookies["hexa_webapp_session"] = session.session_key

    def _get(self, webapp, path="/", **kwargs):
        return self.client.get(path, HTTP_HOST=self._subdomain_host(webapp), **kwargs)

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_response_carries_commit_etag_and_no_cache(self, mock_get_client):
        mock_get_client.return_value.get_file.return_value = b"<html>v1</html>"

        response = self._get(self.PUBLIC_WEBAPP)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["ETag"], 'W/"sha-public-v1"')
        self.assertEqual(response["Cache-Control"], "public, no-cache")

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_private_webapp_uses_private_cache_scope(self, mock_get_client):
        mock_get_client.return_value.get_file.return_value = b"<html>private</html>"

        self._create_webapp_session(self.PRIVATE_WEBAPP, self.USER)
        response = self._get(self.PRIVATE_WEBAPP)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Cache-Control"], "private, no-cache")
        self.assertEqual(response["ETag"], 'W/"sha-private-v1"')

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_matching_if_none_match_returns_304_without_forgejo_fetch(
        self, mock_get_client
    ):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        response = self._get(
            self.PUBLIC_WEBAPP,
            HTTP_IF_NONE_MATCH='W/"sha-public-v1"',
        )
        self.assertEqual(response.status_code, 304)
        # The whole point of the cache hit: skip the Forgejo round-trip.
        mock_client.get_file.assert_not_called()
        # A 304 stands in for the 200, so it repeats that answer's validator and
        # caching policy; a shared cache has nothing else to refresh its entry.
        self.assertEqual(response["ETag"], 'W/"sha-public-v1"')
        self.assertEqual(response["Cache-Control"], "public, no-cache")

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_stale_if_none_match_serves_fresh_content_with_new_etag(
        self, mock_get_client
    ):
        mock_get_client.return_value.get_file.return_value = b"<html>v1</html>"

        # Client cached an older commit; the server's current commit is v1.
        # Validator mismatch must fall through to a regular 200 with the
        # current ETag, not a stale 304.
        response = self._get(
            self.PUBLIC_WEBAPP,
            HTTP_IF_NONE_MATCH='W/"sha-public-v0"',
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["ETag"], 'W/"sha-public-v1"')
        # `assertIn` rather than `assertEqual` because the public+anonymous
        # path injects the "Powered by" banner into the HTML body.
        self.assertIn(b"<html>v1</html>", response.content)

    def test_unpublished_webapp_has_no_etag_or_cache_control(self):
        # Without a `published_commit` there is no validator to advertise,
        # so neither ETag nor Cache-Control should be set — a future publish
        # must be free to start a fresh cache lifecycle.
        response = self._get(self.UNPUBLISHED_WEBAPP)
        self.assertNotIn("ETag", response)
        self.assertNotIn("Cache-Control", response)


@override_settings(
    WEBAPPS_DOMAIN="webapps.localhost",
    BASE_HOSTNAME="localhost",
    ALLOWED_HOSTS=["*"],
    BASE_URL="http://localhost:8000",
)
class CustomDomainMiddlewareTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user("cdm@test.com", "password")
        cls.WORKSPACE = create_workspace(name="CDM Workspace")
        WorkspaceMembership.objects.create(
            user=cls.USER,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.ADMIN,
        )
        cls.PUBLIC_WEBAPP = GitWebapp.objects.create(
            workspace=cls.WORKSPACE,
            name="Custom Domain App",
            slug="custom-domain-app",
            subdomain="custom-domain-app",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER,
            repository="webapp-custom",
            published_commit="sha-custom",
            is_public=True,
            custom_domain="mycustomdomain.com",
        )
        cls.PRIVATE_WEBAPP = GitWebapp.objects.create(
            workspace=cls.WORKSPACE,
            name="Private Custom Domain App",
            slug="private-custom-domain-app",
            subdomain="private-custom-domain-app",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER,
            repository="webapp-private-custom",
            published_commit="sha-private-custom",
            is_public=False,
            custom_domain="privatecustomdomain.com",
        )

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_public_webapp_served_on_custom_domain(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.return_value = b"<html>custom</html>"
        mock_get_client.return_value = mock_client

        response = self.client.get("/", HTTP_HOST="mycustomdomain.com")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"<html>custom</html>", response.content)

    def test_private_webapp_redirects_to_auth_on_custom_domain(self):
        response = self.client.get("/", HTTP_HOST="privatecustomdomain.com")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/auth-token/", response["Location"])

    def test_unknown_custom_domain_passes_through(self):
        response = self.client.get("/", HTTP_HOST="unknowndomain.com")
        self.assertNotEqual(response.status_code, 200)

    def test_graphql_proxy_on_public_custom_domain_only_accepts_post(self):
        response = self.client.get("/graphql/", HTTP_HOST="mycustomdomain.com")
        self.assertEqual(response.status_code, 405)

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_public_webapp_on_custom_domain_can_be_framed_by_any_site(
        self, mock_get_client
    ):
        mock_get_client.return_value.get_file.return_value = b"<html>custom</html>"

        response = self.client.get("/", HTTP_HOST="mycustomdomain.com")
        self.assertEqual(response["Content-Security-Policy"], "frame-ancestors *")

    @override_settings(
        WEBAPPS_ADDITIONAL_FRAME_ANCESTORS=["http://localhost:3020"],
    )
    @patch("hexa.webapps.views.get_forgejo_client")
    def test_csp_header_includes_additional_frame_ancestors(self, mock_get_client):
        mock_get_client.return_value.get_file.return_value = b"<html>custom</html>"
        session = SessionStore()
        session["user_id"] = str(self.USER.pk)
        session["webapp_id"] = str(self.PRIVATE_WEBAPP.pk)
        session.create()
        self.client.cookies["hexa_webapp_session"] = session.session_key

        response = self.client.get("/", HTTP_HOST="privatecustomdomain.com")
        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "http://localhost:3020", response.get("Content-Security-Policy", "")
        )

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_main_hostname_not_intercepted(self, mock_get_client):
        self.client.get("/", HTTP_HOST="localhost")
        mock_get_client.assert_not_called()

    @patch("hexa.webapps.middlewares.Webapp.objects.get")
    def test_webapp_subdomain_not_intercepted(self, mock_get):
        self.client.get("/", HTTP_HOST="custom-domain-app.webapps.localhost")
        for call in mock_get.call_args_list:
            self.assertNotIn("custom_domain", call.kwargs)

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_private_webapp_valid_token_creates_session(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.return_value = b"<html>private</html>"
        mock_get_client.return_value = mock_client

        signer = TimestampSigner()
        token = signer.sign_object(
            {"user_id": str(self.USER.pk), "subdomain": self.PRIVATE_WEBAPP.subdomain}
        )
        response = self.client.get(
            "/", {"auth_token": token}, HTTP_HOST="privatecustomdomain.com"
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/")
        self.assertIn("hexa_webapp_session", response.cookies)

    @patch("hexa.webapps.views.get_forgejo_client")
    def test_private_webapp_valid_session_serves_content(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.get_file.return_value = b"<html>private</html>"
        mock_get_client.return_value = mock_client

        session = SessionStore()
        session.set_expiry(3600)
        session["user_id"] = str(self.USER.pk)
        session["webapp_id"] = str(self.PRIVATE_WEBAPP.pk)
        session.create()
        self.client.cookies["hexa_webapp_session"] = session.session_key

        response = self.client.get("/", HTTP_HOST="privatecustomdomain.com")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"<html>private</html>")

    def test_auth_token_view_accepts_custom_domain_next_url(self):
        self.client.force_login(self.USER)
        next_url = "http://privatecustomdomain.com/"
        response = self.client.get(
            f"/webapps/{self.PRIVATE_WEBAPP.pk}/auth-token/", {"next": next_url}
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("auth_token=", response["Location"])
        self.assertTrue(response["Location"].startswith(next_url))

    def test_auth_token_view_requires_verified_two_factor(self):
        self.client.force_login(self.USER)
        EmailDevice.objects.create(user=self.USER, name="default", confirmed=True)
        response = self.client.get(
            f"/webapps/{self.PRIVATE_WEBAPP.pk}/auth-token/",
            {"next": "http://privatecustomdomain.com/"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("auth_token=", response["Location"])


@override_settings(
    WEBAPPS_DOMAIN="webapps.localhost:8000",
    ALLOWED_HOSTS=["*"],
    BASE_URL="http://localhost:8000",
    BASE_HOSTNAME="localhost",
)
class ArchivedWorkspaceWebappTest(TestCase):
    """Archiving a workspace takes its webapps offline on every host serving them."""

    SUBDOMAIN_BASE = "webapps.localhost:8000"

    @classmethod
    def setUpTestData(cls):
        cls.USER_ADMIN = User.objects.create_user("archived@test.com", "password")
        cls.WORKSPACE = create_workspace(
            name="Archived Workspace", slug="archived-workspace"
        )
        WorkspaceMembership.objects.create(
            user=cls.USER_ADMIN,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.ADMIN,
        )
        cls.PUBLIC_WEBAPP = cls._create_webapp("archived-public", is_public=True)
        cls.PRIVATE_WEBAPP = cls._create_webapp("archived-private", is_public=False)

    @classmethod
    def _create_webapp(cls, slug, is_public):
        return GitWebapp.objects.create(
            workspace=cls.WORKSPACE,
            name=slug,
            slug=slug,
            subdomain=slug,
            custom_domain=f"{slug}.example.org",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER_ADMIN,
            repository=f"webapp-{slug}",
            published_commit="sha-published",
            is_public=is_public,
        )

    def setUp(self):
        patcher = patch("hexa.webapps.views.get_forgejo_client")
        patcher.start().return_value.get_file.return_value = b"<html></html>"
        self.addCleanup(patcher.stop)

        session = SessionStore()
        session.set_expiry(3600)
        session["user_id"] = str(self.USER_ADMIN.pk)
        session["webapp_id"] = str(self.PRIVATE_WEBAPP.pk)
        session.create()
        self.session_key = session.session_key

    def _archive_workspace(self):
        self.WORKSPACE.archived = True
        self.WORKSPACE.save()

    def _assert_goes_offline(self, host):
        self.assertEqual(self.client.get("/", HTTP_HOST=host).status_code, 200)

        self._archive_workspace()

        with self.subTest("page"):
            self.assertEqual(self.client.get("/", HTTP_HOST=host).status_code, 404)
        with self.subTest("graphql proxy"):
            response = self.client.post(
                "/graphql/",
                data={"query": "{ __typename }"},
                content_type="application/json",
                HTTP_HOST=host,
            )
            self.assertEqual(response.status_code, 404)

    def test_public_webapp_on_subdomain(self):
        self._assert_goes_offline(f"archived-public.{self.SUBDOMAIN_BASE}")

    def test_public_webapp_on_custom_domain(self):
        self._assert_goes_offline("archived-public.example.org")

    def test_private_webapp_with_existing_session_on_subdomain(self):
        self.client.cookies["hexa_webapp_session"] = self.session_key
        self._assert_goes_offline(f"archived-private.{self.SUBDOMAIN_BASE}")

    def test_private_webapp_with_existing_session_on_custom_domain(self):
        self.client.cookies["hexa_webapp_session"] = self.session_key
        self._assert_goes_offline("archived-private.example.org")

    def test_private_webapp_on_existing_preview_host(self):
        self._assert_goes_offline(f"{self.session_key}.{self.SUBDOMAIN_BASE}")

    def test_private_webapp_without_session_does_not_redirect_to_login(self):
        self._archive_workspace()
        response = self.client.get(
            "/", HTTP_HOST=f"archived-private.{self.SUBDOMAIN_BASE}"
        )
        self.assertEqual(response.status_code, 404)
