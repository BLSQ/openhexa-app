from unittest.mock import patch

from hexa.assistant.instructions import InstructionSet
from hexa.assistant.models import Conversation, Message, ToolInvocation
from hexa.core.test import GraphQLTestCase
from hexa.datasets.models import Dataset, DatasetVersion, DatasetVisibility
from hexa.pipelines.models import Pipeline
from hexa.user_management.models import (
    Organization,
    OrganizationMembership,
    OrganizationMembershipRole,
    User,
)
from hexa.webapps.models import Webapp
from hexa.workspaces.authentication import WorkspaceToken
from hexa.workspaces.models import (
    TokenScopeVerdict,
    WorkspaceInvitation,
    WorkspaceMembership,
    WorkspaceMembershipRole,
    WorkspaceTokenUsage,
)
from hexa.workspaces.tests.testutils import create_workspace

REFUSED = "WORKSPACE_TOKEN_OUT_OF_SCOPE"


class WorkspaceTokenEnforcementTest(GraphQLTestCase):
    """What the API answers to a workspace token, sent as the SDKs send it."""

    @classmethod
    def setUpTestData(cls):
        cls.SUPERUSER = User.objects.create_user(
            "root@openhexa.org", "password", is_superuser=True, is_staff=True
        )
        cls.ORGANIZATION = Organization.objects.create(name="Org")
        cls.SCOPE = create_workspace(
            cls.SUPERUSER, name="Scope", organization=cls.ORGANIZATION
        )
        cls.OTHER = create_workspace(
            cls.SUPERUSER, name="Other", organization=cls.ORGANIZATION
        )
        cls.FOREIGN = create_workspace(
            cls.SUPERUSER, name="Foreign", organization=cls.ORGANIZATION
        )
        # Not a member of the organization, like most people using linked datasets.
        cls.EDITOR = User.objects.create_user("editor@openhexa.org", "password")
        for workspace in (cls.SCOPE, cls.OTHER):
            WorkspaceMembership.objects.create(
                user=cls.EDITOR,
                workspace=workspace,
                role=WorkspaceMembershipRole.EDITOR,
            )
        cls.PIPELINE = Pipeline.objects.create(
            workspace=cls.OTHER, name="Other pipeline", code="other-pipeline"
        )
        cls.OWN_PIPELINE = Pipeline.objects.create(
            workspace=cls.SCOPE, name="Own pipeline", code="own-pipeline"
        )
        cls.LINKED = Dataset.objects.create_if_has_perm(
            cls.SUPERUSER, cls.OTHER, name="Linked", description=""
        )
        cls.LINKED.link(cls.SUPERUSER, cls.SCOPE)
        cls.VERSION = DatasetVersion.objects.create_if_has_perm(
            cls.SUPERUSER, dataset=cls.LINKED, name="v1", changelog=""
        )

    def as_token(self, query, variables=None, user=None):
        user = user or self.EDITOR
        return self.run_query(
            query, variables, headers={"HTTP_AUTHORIZATION": self.bearer(user)}
        )

    def bearer(self, user):
        token = WorkspaceToken.issue(
            user=user,
            workspace=self.SCOPE,
            membership=WorkspaceMembership.objects.filter(
                user=user, workspace=self.SCOPE
            ).first(),
        )
        return f"Bearer {token.sign()}"

    def last_usage(self):
        return WorkspaceTokenUsage.objects.order_by("-created_at").first()

    def assert_refused(self, response):
        [error] = response["errors"]
        self.assertEqual(REFUSED, error["extensions"]["code"])
        self.assertIn(self.SCOPE.slug, error["message"])
        self.assertEqual(TokenScopeVerdict.BLOCKED, self.last_usage().verdict)

    def test_linked_datasets_keep_working(self):
        """The calls that make up nearly all the legitimate cross-workspace traffic."""
        dataset, version = self.LINKED, self.VERSION
        for query, variables, expected in (
            (
                "query ($id: ID!) { dataset(id: $id) { id } }",
                {"id": str(dataset.id)},
                {"dataset": {"id": str(dataset.id)}},
            ),
            (
                "query ($id: ID!) { datasetVersion(id: $id) { id } }",
                {"id": str(version.id)},
                {"datasetVersion": {"id": str(version.id)}},
            ),
            (
                """query ($workspace: String!, $dataset: String!) {
                    datasetLinkBySlug(workspaceSlug: $workspace, datasetSlug: $dataset) {
                        dataset { id }
                    }
                }""",
                {"workspace": self.OTHER.slug, "dataset": dataset.slug},
                {"datasetLinkBySlug": {"dataset": {"id": str(dataset.id)}}},
            ),
            (
                """query ($slug: String!) {
                    workspace(slug: $slug) { datasets { items { dataset { id } } } }
                }""",
                {"slug": self.SCOPE.slug},
                {
                    "workspace": {
                        "datasets": {"items": [{"dataset": {"id": str(dataset.id)}}]}
                    }
                },
            ),
        ):
            response = self.as_token(query, variables)
            self.assertNotIn("errors", response)
            self.assertEqual(expected, response["data"])
            self.assertEqual(
                TokenScopeVerdict.CROSS_REACHABLE, self.last_usage().verdict
            )

    def test_organization_datasets_keep_working_for_its_members(self):
        OrganizationMembership.objects.create(
            organization=self.ORGANIZATION,
            user=self.EDITOR,
            role=OrganizationMembershipRole.MEMBER,
        )
        shared = Dataset.objects.create_if_has_perm(
            self.SUPERUSER, self.OTHER, name="Shared", description=""
        )
        Dataset.objects.filter(pk=shared.pk).update(
            visibility=DatasetVisibility.ORGANIZATION
        )
        response = self.as_token(
            "query ($id: ID!) { dataset(id: $id) { id } }", {"id": str(shared.id)}
        )
        self.assertEqual({"dataset": {"id": str(shared.id)}}, response["data"])

    def test_only_its_workspace_is_listed(self):
        for user in (self.EDITOR, self.SUPERUSER):
            response = self.as_token(
                "query { workspaces { items { slug } } }", user=user
            )
            self.assertEqual(
                [{"slug": self.SCOPE.slug}], response["data"]["workspaces"]["items"]
            )
            self.assertEqual(TokenScopeVerdict.IN_SCOPE, self.last_usage().verdict)

    def test_listing_another_workspace_is_empty_and_recorded(self):
        response = self.as_token(
            "query ($slug: String) { pipelines(workspaceSlug: $slug) { items { id } } }",
            {"slug": self.OTHER.slug},
        )
        self.assertEqual([], response["data"]["pipelines"]["items"])
        self.assertEqual(TokenScopeVerdict.BLOCKED, self.last_usage().verdict)

    def test_an_attempt_tells_whether_the_owner_has_access(self):
        query = "query ($slug: String!) { workspace(slug: $slug) { slug } }"
        for workspace, has_access in ((self.OTHER, True), (self.FOREIGN, False)):
            self.as_token(query, {"slug": workspace.slug})
            usage = self.last_usage()
            self.assertEqual({str(workspace.id): "blocked"}, usage.foreign_workspaces)
            self.assertEqual(has_access, usage.owner_has_access)

    def test_changing_another_workspace_fails(self):
        for user in (self.EDITOR, self.SUPERUSER):
            response = self.as_token(
                """mutation ($input: UpdatePipelineInput!) {
                    updatePipeline(input: $input) { success errors }
                }""",
                {"input": {"id": str(self.PIPELINE.id), "name": "Changed"}},
                user=user,
            )
            self.assertFalse(response["data"]["updatePipeline"]["success"])
            self.PIPELINE.refresh_from_db()
            self.assertEqual("Other pipeline", self.PIPELINE.name)
            self.assertEqual(TokenScopeVerdict.BLOCKED, self.last_usage().verdict)

    def test_changing_its_own_workspace_works(self):
        response = self.as_token(
            """mutation ($input: UpdatePipelineInput!) {
                updatePipeline(input: $input) {
                    success
                    errors
                    pipeline { name permissions { update } }
                }
            }""",
            {"input": {"id": str(self.OWN_PIPELINE.id), "name": "Changed"}},
        )
        self.assertNotIn("errors", response)
        self.assertEqual(
            "Changed", response["data"]["updatePipeline"]["pipeline"]["name"]
        )
        self.assertEqual(TokenScopeVerdict.IN_SCOPE, self.last_usage().verdict)

    def test_archiving_only_works_on_its_own_workspace(self):
        query = """mutation ($input: ArchiveWorkspaceInput!) {
            archiveWorkspace(input: $input) { success errors }
        }"""
        admin = User.objects.create_user("org-admin@openhexa.org", "password")
        OrganizationMembership.objects.create(
            organization=self.ORGANIZATION,
            user=admin,
            role=OrganizationMembershipRole.ADMIN,
        )

        response = self.as_token(
            query, {"input": {"slug": self.OTHER.slug}}, user=admin
        )
        self.assertFalse(response["data"]["archiveWorkspace"]["success"])
        self.OTHER.refresh_from_db()
        self.assertFalse(self.OTHER.archived)

        with patch("hexa.workspaces.models.update_database_password"):
            response = self.as_token(
                query, {"input": {"slug": self.SCOPE.slug}}, user=admin
            )
        self.assertEqual(
            {"success": True, "errors": []}, response["data"]["archiveWorkspace"]
        )
        self.SCOPE.refresh_from_db()
        self.assertTrue(self.SCOPE.archived)

    def test_favorites_only_change_in_its_own_workspace(self):
        for workspace, expected in (
            (self.SCOPE, {"success": True, "errors": []}),
            (self.OTHER, {"success": False, "errors": ["WEBAPP_NOT_FOUND"]}),
        ):
            webapp = Webapp.objects.create(
                name="App",
                slug="app",
                subdomain=f"app-{workspace.slug}",
                url="https://example.com",
                workspace=workspace,
                created_by=self.SUPERUSER,
            )
            for mutation, input_type, was_favorite in (
                ("addToFavorites", "AddToFavoritesInput", False),
                ("removeFromFavorites", "RemoveFromFavoritesInput", True),
            ):
                with self.subTest(workspace=workspace.slug, mutation=mutation):
                    webapp.favorites.set([self.EDITOR] if was_favorite else [])
                    response = self.as_token(
                        f"""mutation ($input: {input_type}!) {{
                            {mutation}(input: $input) {{ success errors }}
                        }}""",
                        {"input": {"webappId": str(webapp.id)}},
                    )
                    self.assertEqual(expected, response["data"][mutation])
                    self.assertEqual(
                        was_favorite != expected["success"],
                        webapp.is_favorite(self.EDITOR),
                    )

    def test_proposals_are_only_resolved_in_its_own_workspace(self):
        for workspace, expected in (
            (self.SCOPE, {"success": True, "errors": []}),
            (self.OTHER, {"success": False, "errors": ["NOT_FOUND"]}),
        ):
            with self.subTest(workspace=workspace.slug):
                message = Message.objects.create(
                    conversation=Conversation.objects.create(
                        user=self.EDITOR,
                        workspace=workspace,
                        instruction_set=InstructionSet.EDIT_PIPELINE,
                    ),
                    role=Message.Role.ASSISTANT,
                    content="",
                )
                proposal = ToolInvocation.objects.create(
                    message=message,
                    tool_call_id="call-1",
                    tool_name="propose_pipeline_version",
                    tool_input={},
                    tool_output={"files": []},
                    success=True,
                    proposal_pending=True,
                )
                response = self.as_token(
                    """mutation ($id: UUID!) {
                        resolveAssistantProposal(toolInvocationId: $id) {
                            success
                            errors
                        }
                    }""",
                    {"id": str(proposal.id)},
                )
                self.assertEqual(expected, response["data"]["resolveAssistantProposal"])
                proposal.refresh_from_db()
                self.assertNotEqual(expected["success"], proposal.proposal_pending)

    def test_workspace_copies_are_hidden(self):
        self.assert_refused(
            self.as_token("query { activeWorkspaceCopyRun { sourceWorkspaceSlug } }")
        )

    def test_refused_permissions_explain_the_scope(self):
        """The invitation is loaded without a filter: only the permission stops it."""
        invitation = WorkspaceInvitation.objects.create(
            workspace=self.OTHER,
            email="new@openhexa.org",
            role=WorkspaceMembershipRole.VIEWER,
            invited_by=self.SUPERUSER,
        )
        response = self.as_token(
            """mutation ($input: DeleteWorkspaceInvitationInput!) {
                deleteWorkspaceInvitation(input: $input) { success errors }
            }""",
            {"input": {"invitationId": str(invitation.id)}},
            user=self.SUPERUSER,
        )
        self.assert_refused(response)
        self.assertEqual(
            {str(self.OTHER.id): "blocked"}, self.last_usage().foreign_workspaces
        )
        self.assertTrue(WorkspaceInvitation.objects.filter(pk=invitation.pk).exists())

    def test_reading_refused_permissions_is_not_an_attempt(self):
        response = self.as_token(
            """query ($id: ID!) {
                dataset(id: $id) { permissions { update delete } }
            }""",
            {"id": str(self.LINKED.id)},
        )
        self.assertEqual(
            {"update": False, "delete": False},
            response["data"]["dataset"]["permissions"],
        )
        self.assertEqual(TokenScopeVerdict.CROSS_REACHABLE, self.last_usage().verdict)

    def test_account_mutations_are_refused(self):
        invitation = WorkspaceInvitation.objects.create(
            workspace=self.FOREIGN,
            email=self.EDITOR.email,
            role=WorkspaceMembershipRole.ADMIN,
            invited_by=self.SUPERUSER,
        )
        for query, variables in (
            (
                """mutation ($input: JoinWorkspaceInput!) {
                    joinWorkspace(input: $input) { success }
                }""",
                {"input": {"invitationId": str(invitation.id)}},
            ),
            (
                """mutation ($input: UpdateUserInput!) {
                    updateUser(input: $input) { success }
                }""",
                {"input": {"firstName": "Changed"}},
            ),
        ):
            self.assert_refused(self.as_token(query, variables))
        self.assertFalse(
            self.FOREIGN.workspacemembership_set.filter(user=self.EDITOR).exists()
        )
        self.EDITOR.refresh_from_db()
        self.assertNotEqual("Changed", self.EDITOR.first_name)

    def test_cannot_get_a_token_for_another_workspace(self):
        query = """mutation ($input: GenerateWorkspaceTokenInput!) {
            generateWorkspaceToken(input: $input) { success token errors }
        }"""
        for user in (self.EDITOR, self.SUPERUSER):
            result = self.as_token(
                query, {"input": {"slug": self.OTHER.slug}}, user=user
            )["data"]["generateWorkspaceToken"]
            self.assertEqual((False, None), (result["success"], result["token"]))
            result = self.as_token(
                query, {"input": {"slug": self.SCOPE.slug}}, user=user
            )["data"]["generateWorkspaceToken"]
            self.assertTrue(result["success"])

    def test_tokens_only_work_on_the_api(self):
        response = self.client.get(
            "/admin/", HTTP_AUTHORIZATION=self.bearer(self.SUPERUSER)
        )
        self.assertEqual(302, response.status_code)
        self.assertIn("login", response["Location"])

        self.client.force_login(self.SUPERUSER)
        self.assertEqual(200, self.client.get("/admin/").status_code)

    def test_sessions_are_not_confined(self):
        self.client.force_login(self.EDITOR)
        response = self.run_query(
            "query ($slug: String!) { workspace(slug: $slug) { slug } }",
            {"slug": self.OTHER.slug},
        )
        self.assertEqual({"slug": self.OTHER.slug}, response["data"]["workspace"])
