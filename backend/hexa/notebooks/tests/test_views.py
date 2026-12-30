import hmac

from django.test import override_settings
from django.urls import reverse

from hexa.core.test import TestCase
from hexa.notebooks.models import NotebookSession
from hexa.user_management.models import User
from hexa.workspaces.authentication import (
    IdentityToken,
    MembershipToken,
    NotebookToken,
    WorkspaceToken,
)
from hexa.workspaces.tests.testutils import create_workspace


class ViewsTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.USER_JANE = User.objects.create_user(
            "jane@bluesquarehub.com",
            "janerocks2",
            is_superuser=True,
        )

    def test_credentials_200(self):
        self.client.force_login(self.USER_JANE)
        response = self.client.post(
            reverse(
                "notebooks:credentials",
            ),
        )
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(
            response.content,
            {
                "username": "jane@bluesquarehub.com",
                "env": {"GIT_EXTENSION_ENABLED": "false"},
                "files": {},
            },
        )

    def test_credentials_401(self):
        response = self.client.post(reverse("notebooks:credentials"))

        self.assertEqual(response.status_code, 401)
        response_data = response.json()
        self.assertEqual(0, len(response_data))

    def test_authenticate_200(self):
        self.client.force_login(self.USER_JANE)
        response = self.client.post(
            reverse(
                "notebooks:authenticate",
            ),
        )
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(
            response.content,
            {
                "username": "jane@bluesquarehub.com",
            },
        )

    def test_authenticate_302(self):
        response = self.client.post(
            reverse(
                "notebooks:authenticate",
            ),
        )
        self.assertRedirects(
            response,
            "/login?next={}".format(
                reverse(
                    "notebooks:authenticate",
                )
            ),
            fetch_redirect_response=False,
        )

    def test_default_credentials_200(self):
        self.client.force_login(self.USER_JANE)
        response = self.client.post(
            reverse(
                "notebooks:default-credentials",
            ),
        )

        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(
            response.content,
            {
                "username": "jane@bluesquarehub.com",
                "env": {"GIT_EXTENSION_ENABLED": "false"},
                "files": {},
            },
        )

    def test_default_credentials_302(self):
        response = self.client.post(
            reverse(
                "notebooks:default-credentials",
            ),
        )
        self.assertRedirects(
            response,
            "/login?next={}".format(
                reverse(
                    "notebooks:default-credentials",
                )
            ),
            fetch_redirect_response=False,
        )

    def test_credentials_ignore_every_kind_of_workspace_token(self):
        """Tokens only work on the API: here, their holder is anonymous."""
        workspace = create_workspace(self.USER_JANE, name="Workspace")
        membership = workspace.workspacemembership_set.get(user=self.USER_JANE)
        session, key = NotebookSession.objects.start(
            user=self.USER_JANE, workspace=workspace
        )
        for token in (
            MembershipToken(membership),
            IdentityToken(self.USER_JANE, workspace),
            NotebookToken(session, key),
        ):
            for view, status in (("credentials", 401), ("default-credentials", 302)):
                with self.subTest(token=token.TYPE, view=view):
                    response = self.client.post(
                        reverse(f"notebooks:{view}"),
                        HTTP_AUTHORIZATION=f"Bearer {token.sign()}",
                    )
                    self.assertEqual(status, response.status_code)


@override_settings(HUB_API_TOKEN="hub-secret")
class EndSessionTest(TestCase):
    PROOF = hmac.new(b"hub-secret", b"notebook-session-end", "sha256").hexdigest()

    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user(
            "nb-user@bluesquarehub.com", "password", is_superuser=True
        )
        cls.WORKSPACE = create_workspace(cls.USER, name="Notebook Workspace")
        cls.OTHER_WORKSPACE = create_workspace(cls.USER, name="Other Workspace")

    def start_server(self, workspace=None):
        session, key = NotebookSession.objects.start(
            user=self.USER, workspace=workspace or self.WORKSPACE
        )
        return session, NotebookToken(session, key).sign()

    def end(self, proof=PROOF, **data):
        return self.client.post(
            reverse("notebooks:end-session"),
            data={
                "username": self.USER.email,
                "workspace": self.WORKSPACE.slug,
                **data,
            },
            HTTP_X_HUB_TOKEN=proof,
        )

    def test_ends_the_session_of_the_given_token(self):
        session, token = self.start_server()

        response = self.end(token=token)

        self.assertEqual(200, response.status_code)
        self.assertFalse(NotebookSession.objects.filter(id=session.id).exists())
        self.assertIsNone(WorkspaceToken.authenticate(token))

    def test_a_late_stop_keeps_the_session_of_the_next_start(self):
        _, previous = self.start_server()
        current_session, current = self.start_server()

        self.assertEqual(200, self.end(token=previous).status_code)

        self.assertTrue(NotebookSession.objects.filter(id=current_session.id).exists())
        self.assertIsNotNone(WorkspaceToken.authenticate(current))

    def test_ends_the_session_of_the_user_and_workspace_without_a_notebook_token(self):
        other_session, _ = self.start_server(self.OTHER_WORKSPACE)

        for data in ({}, {"token": ""}, {"token": "not-a-notebook-token"}):
            with self.subTest(data=data):
                session, _ = self.start_server()
                self.assertEqual(200, self.end(**data).status_code)
                self.assertFalse(NotebookSession.objects.filter(id=session.id).exists())

        self.assertTrue(NotebookSession.objects.filter(id=other_session.id).exists())

    def test_succeeds_without_a_session(self):
        self.assertEqual(200, self.end().status_code)
        self.assertEqual(200, self.end(username="nobody@bluesquarehub.com").status_code)

    def test_refused_unless_the_hub_asks(self):
        session, token = self.start_server()

        for proof in ("", "hub-secret", self.PROOF[:-1]):
            with self.subTest(proof=proof):
                self.assertEqual(403, self.end(proof=proof, token=token).status_code)

        # A proof made for the credentials cannot end sessions.
        credentials_proof = hmac.new(
            b"hub-secret", b"workspace-credentials", "sha256"
        ).hexdigest()
        self.assertEqual(403, self.end(proof=credentials_proof).status_code)
        self.assertTrue(NotebookSession.objects.filter(id=session.id).exists())

    @override_settings(HUB_API_TOKEN="")
    def test_refused_without_a_configured_hub(self):
        proof = hmac.new(b"", b"notebook-session-end", "sha256").hexdigest()
        self.assertEqual(403, self.end(proof=proof).status_code)

    def test_requires_username_and_workspace(self):
        for field in ("username", "workspace"):
            with self.subTest(field=field):
                self.assertEqual(400, self.end(**{field: ""}).status_code)
