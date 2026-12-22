import time
from datetime import timedelta
from unittest.mock import patch

from django.conf import settings
from django.core.signing import Signer
from django.test import TestCase, override_settings
from django.utils import timezone

from hexa.notebooks.models import NotebookSession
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
)
from hexa.workspaces.tests.testutils import create_workspace


class WorkspaceTokenAuthenticationTest(TestCase):
    NOW = 1700000000

    @classmethod
    def setUpTestData(cls):
        cls.ORG = Organization.objects.create(name="Auth Org")
        cls.MEMBER = User.objects.create_user("member@openhexa.org", "password")
        cls.ORG_ADMIN = User.objects.create_user("orgadmin@openhexa.org", "password")
        cls.OUTSIDER = User.objects.create_user("outsider@openhexa.org", "password")
        OrganizationMembership.objects.create(
            organization=cls.ORG,
            user=cls.ORG_ADMIN,
            role=OrganizationMembershipRole.ADMIN,
        )
        cls.WORKSPACE = create_workspace(
            cls.ORG_ADMIN,
            name="Auth Workspace",
            organization=cls.ORG,
        )
        WorkspaceMembership.objects.filter(
            workspace=cls.WORKSPACE, user=cls.ORG_ADMIN
        ).delete()
        cls.MEMBERSHIP = WorkspaceMembership.objects.create(
            workspace=cls.WORKSPACE,
            user=cls.MEMBER,
            role=WorkspaceMembershipRole.EDITOR,
        )

    def test_issue_returns_membership_token_for_members(self):
        token = WorkspaceToken.issue(
            user=self.MEMBER, workspace=self.WORKSPACE, membership=self.MEMBERSHIP
        )
        self.assertIsInstance(token, MembershipToken)

    def test_issue_returns_identity_token_without_membership(self):
        token = WorkspaceToken.issue(
            user=self.ORG_ADMIN, workspace=self.WORKSPACE, membership=None
        )
        self.assertIsInstance(token, IdentityToken)

    def test_membership_token_round_trip(self):
        signed = WorkspaceToken.issue(
            user=self.MEMBER, workspace=self.WORKSPACE, membership=self.MEMBERSHIP
        ).sign()
        self.assertEqual(
            Signer().unsign_object(signed), str(self.MEMBERSHIP.access_token)
        )
        token = WorkspaceToken.authenticate(signed)
        self.assertEqual((token.user, token.workspace), (self.MEMBER, self.WORKSPACE))

    def test_fingerprint_is_stable_across_authentications(self):
        """The fingerprint identifies the token, not the moment it was looked at."""
        for user, membership in (
            (self.MEMBER, self.MEMBERSHIP),
            (self.ORG_ADMIN, None),
        ):
            with self.subTest(user=user.email):
                issued = WorkspaceToken.issue(
                    user=user, workspace=self.WORKSPACE, membership=membership
                )
                signed = issued.sign()
                fingerprints = {
                    issued.fingerprint,
                    WorkspaceToken.authenticate(signed).fingerprint,
                    WorkspaceToken.authenticate(signed).fingerprint,
                }
                self.assertEqual(1, len(fingerprints))

    def test_identity_tokens_of_the_same_user_have_distinct_fingerprints(self):
        """Two notebook sessions are two tokens, even for the same user and workspace."""
        fingerprints = set()
        for issued_at in (self.NOW, self.NOW + 1):
            with patch("time.time", return_value=issued_at):
                token = WorkspaceToken.issue(
                    user=self.ORG_ADMIN, workspace=self.WORKSPACE, membership=None
                )
                token.sign()
            fingerprints.add(token.fingerprint)
        self.assertEqual(2, len(fingerprints))

    def test_identity_token_payload(self):
        with patch("time.time", return_value=self.NOW):
            payload = IdentityToken(self.ORG_ADMIN, self.WORKSPACE).payload()
        self.assertEqual(
            {
                "type": "identity",
                "workspace_id": str(self.WORKSPACE.id),
                "user_id": str(self.ORG_ADMIN.id),
                "issued_at": self.NOW,
            },
            payload,
        )

    def test_identity_token_round_trip(self):
        signed = WorkspaceToken.issue(
            user=self.ORG_ADMIN, workspace=self.WORKSPACE, membership=None
        ).sign()
        token = WorkspaceToken.authenticate(signed)
        self.assertEqual(
            (token.user, token.workspace), (self.ORG_ADMIN, self.WORKSPACE)
        )

    def sign_identity_payload(self, user, **overrides):
        payload = IdentityToken(user, self.WORKSPACE).payload()
        return Signer().sign_object({**payload, **overrides})

    def test_identity_token_rejected_when_expired(self):
        expired_at = (
            int(time.time()) - settings.WORKSPACE_IDENTITY_TOKEN_EXPIRE_SECONDS - 1
        )
        signed = self.sign_identity_payload(self.ORG_ADMIN, issued_at=expired_at)
        self.assertIsNone(WorkspaceToken.authenticate(signed))

    def test_identity_token_accepted_just_before_expiry(self):
        issued_at = (
            int(time.time()) - settings.WORKSPACE_IDENTITY_TOKEN_EXPIRE_SECONDS + 60
        )
        signed = self.sign_identity_payload(self.ORG_ADMIN, issued_at=issued_at)
        token = WorkspaceToken.authenticate(signed)
        self.assertEqual(
            (token.user, token.workspace), (self.ORG_ADMIN, self.WORKSPACE)
        )

    def test_identity_token_rejected_when_access_revoked(self):
        signed = WorkspaceToken.issue(
            user=self.ORG_ADMIN, workspace=self.WORKSPACE, membership=None
        ).sign()
        OrganizationMembership.objects.filter(
            organization=self.ORG, user=self.ORG_ADMIN
        ).delete()
        self.assertIsNone(WorkspaceToken.authenticate(signed))

    def test_membership_token_rejected_for_deactivated_user(self):
        signed = WorkspaceToken.issue(
            user=self.MEMBER, workspace=self.WORKSPACE, membership=self.MEMBERSHIP
        ).sign()
        self.MEMBER.is_active = False
        self.MEMBER.save()
        self.assertIsNone(WorkspaceToken.authenticate(signed))

    def test_identity_token_rejected_for_deactivated_user(self):
        signed = WorkspaceToken.issue(
            user=self.ORG_ADMIN, workspace=self.WORKSPACE, membership=None
        ).sign()
        self.ORG_ADMIN.is_active = False
        self.ORG_ADMIN.save()
        self.assertIsNone(WorkspaceToken.authenticate(signed))

    def test_identity_token_rejected_for_deleted_user(self):
        signed = WorkspaceToken.issue(
            user=self.OUTSIDER, workspace=self.WORKSPACE, membership=None
        ).sign()
        self.OUTSIDER.delete()
        self.assertIsNone(WorkspaceToken.authenticate(signed))

    def test_tampered_token_rejected(self):
        signed = WorkspaceToken.issue(
            user=self.MEMBER, workspace=self.WORKSPACE, membership=self.MEMBERSHIP
        ).sign()
        self.assertIsNone(WorkspaceToken.authenticate(signed + "tampered"))
        self.assertIsNone(WorkspaceToken.authenticate("not-a-token"))

    def test_unknown_membership_token_rejected(self):
        self.assertIsNone(
            WorkspaceToken.authenticate(Signer().sign_object("does-not-exist"))
        )

    def test_unknown_payload_format_rejected(self):
        self.assertIsNone(
            WorkspaceToken.authenticate(
                Signer().sign_object({"type": "not-a-token-type"})
            )
        )
        self.assertIsNone(WorkspaceToken.authenticate(Signer().sign_object([1, 2])))


class NotebookTokenTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ORG = Organization.objects.create(name="Notebook Org")
        cls.ADMIN = User.objects.create_user("nb-admin@openhexa.org", "password")
        OrganizationMembership.objects.create(
            organization=cls.ORG, user=cls.ADMIN, role=OrganizationMembershipRole.ADMIN
        )
        cls.EDITOR = User.objects.create_user("nb-editor@openhexa.org", "password")
        cls.WORKSPACE = create_workspace(
            cls.ADMIN, name="Notebook Workspace", organization=cls.ORG
        )
        cls.MEMBERSHIP = WorkspaceMembership.objects.create(
            workspace=cls.WORKSPACE,
            user=cls.EDITOR,
            role=WorkspaceMembershipRole.EDITOR,
        )

    def start_server(self):
        session, key = NotebookSession.objects.start(
            user=self.EDITOR, workspace=self.WORKSPACE
        )
        return NotebookToken(session, key).sign()

    def test_round_trip(self):
        token = WorkspaceToken.authenticate(self.start_server())

        self.assertIsInstance(token, NotebookToken)
        self.assertEqual((token.user, token.workspace), (self.EDITOR, self.WORKSPACE))

    def test_starting_a_server_ends_the_previous_token(self):
        previous = self.start_server()
        current = self.start_server()

        self.assertIsNone(WorkspaceToken.authenticate(previous))
        self.assertIsNotNone(WorkspaceToken.authenticate(current))

    def test_rejected_once_the_user_left_the_workspace(self):
        signed = self.start_server()
        self.MEMBERSHIP.delete()

        self.assertIsNone(WorkspaceToken.authenticate(signed))

    def test_key_is_stored_hashed(self):
        session, key = NotebookSession.objects.start(
            user=self.EDITOR, workspace=self.WORKSPACE
        )
        session.refresh_from_db()

        self.assertNotIn(key, session.key_hash)
        self.assertEqual(NotebookSession.hash_key(key), session.key_hash)

    def test_rejected_with_the_stored_hash_as_key(self):
        session, _ = NotebookSession.objects.start(
            user=self.EDITOR, workspace=self.WORKSPACE
        )
        forged = Signer().sign_object({"type": "notebook", "key": session.key_hash})

        self.assertIsNone(WorkspaceToken.authenticate(forged))

    def test_rejected_without_a_string_key(self):
        self.start_server()
        for key in (None, 1, ["x"]):
            with self.subTest(key=key):
                forged = Signer().sign_object({"type": "notebook", "key": key})
                self.assertIsNone(WorkspaceToken.authenticate(forged))

    @override_settings(NOTEBOOK_TOKEN_EXPIRE_SECONDS=60)
    def test_expires_after_a_while(self):
        signed = self.start_server()
        session = NotebookSession.objects.get(user=self.EDITOR)

        session.started_at = timezone.now() - timedelta(seconds=59)
        session.save()
        self.assertIsNotNone(WorkspaceToken.authenticate(signed))

        session.started_at = timezone.now() - timedelta(seconds=61)
        session.save()
        self.assertIsNone(WorkspaceToken.authenticate(signed))

    def test_key_of(self):
        session, key = NotebookSession.objects.start(
            user=self.EDITOR, workspace=self.WORKSPACE
        )
        signed = NotebookToken(session, key).sign()
        session.delete()

        self.assertEqual(key, NotebookToken.key_of(signed))
        for raw in (
            "garbage",
            signed + "x",
            MembershipToken(self.MEMBERSHIP).sign(),
            Signer().sign_object({"type": "notebook", "key": 1}),
        ):
            with self.subTest(raw=raw):
                self.assertIsNone(NotebookToken.key_of(raw))
