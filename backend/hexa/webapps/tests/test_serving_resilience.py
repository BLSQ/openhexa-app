from unittest.mock import MagicMock, patch

from django.test import override_settings

from hexa.core.test import TestCase
from hexa.git.exceptions import GitServerUnavailable
from hexa.user_management.models import User
from hexa.webapps.models import GitWebapp, Webapp
from hexa.workspaces.tests.testutils import create_workspace


@override_settings(WEBAPPS_DOMAIN="webapps.localhost:8000", ALLOWED_HOSTS=["*"])
class WebappServingResilienceTest(TestCase):
    """A slow or failing git server must not pin request workers."""

    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user("probe@test.com", "password")
        cls.WORKSPACE = create_workspace(name="Probe Workspace", slug="probe-ws")
        cls.WEBAPP = GitWebapp.objects.create(
            workspace=cls.WORKSPACE,
            name="Probe",
            slug="probe",
            subdomain="probe",
            type=Webapp.WebappType.STATIC,
            created_by=cls.USER,
            repository="probe-repo",
            published_commit="sha-probe-v1",
            is_public=True,
        )

    def setUp(self):
        patcher = patch("hexa.webapps.views.get_forgejo_client")
        self.client_mock = MagicMock()
        patcher.start().return_value = self.client_mock
        self.addCleanup(patcher.stop)

    def _get(self, path):
        return self.client.get(path, HTTP_HOST="probe.webapps.localhost:8000")

    def test_git_server_unavailable_while_streaming_a_file_is_503(self):
        self.client_mock.stream_file.side_effect = GitServerUnavailable("502")

        response = self._get("/assets/app.js")

        self.assertEqual(response.status_code, 503)
        self.assertIn("Retry-After", response)

    def test_git_server_unavailable_while_reading_html_is_503(self):
        self.client_mock.get_file.side_effect = GitServerUnavailable("timeout")

        response = self._get("/")

        self.assertEqual(response.status_code, 503)
        self.assertIn("Retry-After", response)

    def test_git_server_recovering_serves_again(self):
        self.client_mock.get_file.side_effect = [
            GitServerUnavailable("timeout"),
            b"<html></html>",
        ]

        self._get("/")
        response = self._get("/")

        self.assertEqual(response.status_code, 200)
