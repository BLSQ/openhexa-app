from types import SimpleNamespace

from ariadne import MutationType, QueryType, make_executable_schema
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.core.signing import Signer
from django.test import Client, override_settings
from graphql import graphql_sync

from config.schema import schema
from hexa.core.test import GraphQLTestCase, TestCase
from hexa.datasets.models import Dataset
from hexa.pipelines.models import (
    Pipeline,
    PipelineRunState,
    PipelineRunTrigger,
    PipelineType,
)
from hexa.user_management.models import User
from hexa.user_management.schema.directives import (
    LoginRequiredDirective,
    PublicDirective,
    get_root_field_access,
    guard_root_fields,
)
from hexa.webapps.models import PublicWebappUser, Webapp
from hexa.workspaces.authentication import WorkspaceToken
from hexa.workspaces.models import WorkspaceMembership, WorkspaceTokenUser
from hexa.workspaces.tests.testutils import create_workspace

DIRECTIVES = {"loginRequired": LoginRequiredDirective, "public": PublicDirective}
DIRECTIVE_DEFS = """
    directive @loginRequired(withoutTwoFactor: Boolean, allowPublicWebapp: Boolean, refuseWorkspaceToken: Boolean) on FIELD_DEFINITION
    directive @public on FIELD_DEFINITION
"""


class GuardRootFieldsTest(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        query = QueryType()
        for name in ("closed", "explicit", "open", "webapp"):
            query.set_field(name, lambda *_: "ok")
        cls.schema = make_executable_schema(
            DIRECTIVE_DEFS
            + """
            type Query {
                closed: String
                explicit: String @loginRequired
                open: String @public
                webapp: String @loginRequired(allowPublicWebapp: true)
            }
            """,
            query,
            directives=DIRECTIVES,
        )
        guard_root_fields(cls.schema)

    def resolve(self, field, principal):
        request = SimpleNamespace(user=principal, session={})
        result = graphql_sync(
            self.schema, f"{{ {field} }}", context_value={"request": request}
        )
        if result.errors:
            return result.errors[0].extensions["code"]
        return result.data[field]

    def test_field_without_directive_refuses_anonymous(self):
        self.assertEqual("UNAUTHENTICATED", self.resolve("closed", AnonymousUser()))
        self.assertEqual("UNAUTHENTICATED", self.resolve("explicit", AnonymousUser()))

    def test_field_without_directive_accepts_a_user(self):
        user = User.objects.create_user("jane@bluesquarehub.com", "password")
        self.assertEqual("ok", self.resolve("closed", user))

    def test_public_field_accepts_anonymous(self):
        self.assertEqual("ok", self.resolve("open", AnonymousUser()))

    def test_public_webapp_visitor_is_refused_by_default(self):
        visitor = PublicWebappUser(Webapp(is_public=True))
        self.assertEqual("UNAUTHENTICATED", self.resolve("closed", visitor))

    def test_public_webapp_visitor_is_allowed_when_opted_in(self):
        visitor = PublicWebappUser(Webapp(is_public=True))
        self.assertEqual("ok", self.resolve("webapp", visitor))
        self.assertEqual("UNAUTHENTICATED", self.resolve("webapp", AnonymousUser()))

    def test_directives_are_refused_outside_root_types(self):
        nested = make_executable_schema(
            DIRECTIVE_DEFS
            + """
            type Query { thing: Thing }
            type Thing { name: String @public }
            """,
            directives=DIRECTIVES,
        )
        with self.assertRaises(ValueError):
            guard_root_fields(nested)

    def test_directives_cannot_be_combined(self):
        with self.assertRaises(ValueError):
            make_executable_schema(
                DIRECTIVE_DEFS + "type Query { thing: String @public @loginRequired }",
                directives=DIRECTIVES,
            )


class GuardWorkspaceTokensTest(TestCase):
    """What the guard answers to a workspace token, depending on what resolvers do."""

    SCOPE_ERROR = "WORKSPACE_TOKEN_OUT_OF_SCOPE"

    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user(
            "jane@bluesquarehub.com", "password", is_superuser=True
        )
        cls.WORKSPACE = create_workspace(cls.USER, name="Own")
        cls.OTHER = create_workspace(cls.USER, name="Other")

    def setUp(self):
        self.refused_field_ran = False
        mutation = MutationType()

        def check_other_workspace(info):
            principal = info.context["request"].user
            self.assertFalse(
                principal.has_perm("workspaces.update_workspace", self.OTHER)
            )

        @mutation.field("refused")
        def resolve_refused(*_):
            self.refused_field_ran = True
            return {"success": True}

        @mutation.field("succeedsAfterRefusal")
        def resolve_succeeds_after_refusal(_, info):
            check_other_workspace(info)
            return {"success": True}

        @mutation.field("failsAfterRefusal")
        def resolve_fails_after_refusal(_, info):
            check_other_workspace(info)
            return {"success": False}

        @mutation.field("raisesAfterRefusal")
        def resolve_raises_after_refusal(_, info):
            check_other_workspace(info)
            raise PermissionDenied

        @mutation.field("fails")
        def resolve_fails(*_):
            return {"success": False}

        @mutation.field("raises")
        def resolve_raises(*_):
            raise PermissionDenied

        self.schema = make_executable_schema(
            DIRECTIVE_DEFS
            + """
            type Query { unused: String }
            type Result { success: Boolean! }
            type Mutation {
                refused: Result @loginRequired(refuseWorkspaceToken: true)
                succeedsAfterRefusal: Result
                failsAfterRefusal: Result
                raisesAfterRefusal: Result
                fails: Result
                raises: Result
            }
            """,
            mutation,
            directives=DIRECTIVES,
        )
        guard_root_fields(self.schema)

    def mutate(self, *fields, principal=None):
        principal = principal or WorkspaceTokenUser.from_user(self.USER, self.WORKSPACE)
        selection = " ".join(f"{field} {{ success }}" for field in fields)
        return graphql_sync(
            self.schema,
            f"mutation {{ {selection} }}",
            context_value={"request": SimpleNamespace(user=principal, session={})},
        )

    def assert_scope_error(self, result):
        [error] = result.errors
        self.assertEqual(self.SCOPE_ERROR, error.extensions["code"])

    def test_refused_field_does_not_run(self):
        self.assert_scope_error(self.mutate("refused"))
        self.assertFalse(self.refused_field_ran)

        self.assertIsNone(self.mutate("refused", principal=self.USER).errors)
        self.assertTrue(self.refused_field_ran)

    def test_success_is_kept_after_a_refused_permission(self):
        """Reporting it as failed would hide a change that was made."""
        result = self.mutate("succeedsAfterRefusal")
        self.assertIsNone(result.errors)
        self.assertEqual({"succeedsAfterRefusal": {"success": True}}, result.data)

    def test_failures_after_a_refused_permission_explain_the_scope(self):
        for field in ("failsAfterRefusal", "raisesAfterRefusal"):
            with self.subTest(field):
                result = self.mutate(field)
                self.assert_scope_error(result)
                self.assertEqual(
                    [self.OTHER], result.errors[0].original_error.refused_objects
                )

    def test_other_failures_are_left_alone(self):
        result = self.mutate("fails")
        self.assertIsNone(result.errors)
        self.assertEqual({"fails": {"success": False}}, result.data)

        [error] = self.mutate("raises").errors
        self.assertIs(PermissionDenied, type(error.original_error))

    def test_a_refusal_does_not_affect_the_next_mutation(self):
        result = self.mutate("succeedsAfterRefusal", "fails")
        self.assertIsNone(result.errors)
        self.assertEqual({"success": False}, result.data["fails"])


class OpenRootFieldsTest(TestCase):
    """The root fields that do not require a fully logged-in user.

    Opening a field takes a directive in the schema and a line here. Before adding one,
    make sure its resolver, and those of the type it returns, give an anonymous caller
    only what is meant to be public.
    """

    PUBLIC = {
        "Query.config",
        "Query.dataset",
        "Query.datasetVersionFile",
        "Query.executeSavedQuery",
        "Query.me",
        "Query.publicDataset",
        "Query.publicSavedQuery",
        "Query.webapp",
        "Mutation.addPipelineOutput",
        "Mutation.logPipelineMessage",
        "Mutation.login",
        "Mutation.logout",
        "Mutation.prepareVersionFileDownload",
        "Mutation.register",
        "Mutation.resetPassword",
        "Mutation.setPassword",
        "Mutation.signup",
        "Mutation.updatePipelineHeartbeat",
        "Mutation.updatePipelineProgress",
        "Mutation.uploadPipelineRunProfile",
    }
    WITHOUT_TWO_FACTOR = {
        "Mutation.enableTwoFactor",
        "Mutation.generateChallenge",
        "Mutation.verifyDevice",
        "Mutation.verifyTwoFactorLogin",
    }
    PUBLIC_WEBAPP = {"Mutation.prepareObjectDownload"}

    def fields_where(self, predicate):
        return {
            f"{root.name}.{name}"
            for root in (schema.query_type, schema.mutation_type)
            for name, field in root.fields.items()
            if predicate(get_root_field_access(field))
        }

    def test_open_fields(self):
        self.assertEqual(self.PUBLIC, self.fields_where(lambda a: a.public))
        self.assertEqual(
            self.WITHOUT_TWO_FACTOR, self.fields_where(lambda a: a.without_two_factor)
        )
        self.assertEqual(
            self.PUBLIC_WEBAPP, self.fields_where(lambda a: a.allow_public_webapp)
        )


class WorkspaceTokenMutationsTest(TestCase):
    """Every mutation is either refused to workspace tokens or known to stay inside a
    workspace. To add one: list it here if it checks a permission on, or filters by, what
    it acts on; otherwise declare it with `@loginRequired(refuseWorkspaceToken: true)`.
    Public mutations are left out: anonymous callers can use them anyway.
    """

    ALLOWED = {
        "addPipelineRecipient",
        "addToFavorites",
        "addWebappToShortcuts",
        "archiveWorkspace",
        "createAssistantConversation",
        "createBucketFolder",
        "createConnection",
        "createDataset",
        "createDatasetVersion",
        "createDatasetVersionFile",
        "createPipeline",
        "createPipelineFromTemplateVersion",
        "createPipelineTemplateVersion",
        "createSavedQuery",
        "createWebapp",
        "deleteBucketObject",
        "deleteConnection",
        "deleteDataset",
        "deleteDatasetLink",
        "deleteDatasetVersion",
        "deleteMetadataAttribute",
        "deletePipeline",
        "deletePipelineRecipient",
        "deletePipelineTemplate",
        "deletePipelineVersion",
        "deleteSavedQuery",
        "deleteTemplateVersion",
        "deleteWebapp",
        "deleteWorkspace",
        "deleteWorkspaceDatabaseTable",
        "deleteWorkspaceInvitation",
        "deleteWorkspaceMember",
        "editWebappFile",
        "generateDatasetUploadUrl",
        "generateNewDatabasePassword",
        "generateNewDatabaseRoPassword",
        "generatePipelineWebhookUrl",
        "generateWorkspaceToken",
        "inviteWorkspaceMember",
        "issueWorkspaceToken",
        "launchNotebookServer",
        "linkDataset",
        "pinDataset",
        "prepareObjectDownload",
        "prepareObjectUpload",
        "removeFromFavorites",
        "removeWebappFromShortcuts",
        "resendWorkspaceInvitation",
        "resolveAssistantProposal",
        "runPipeline",
        "setMetadataAttribute",
        "stopPipeline",
        "testConnection",
        "updateConnection",
        "updateDataset",
        "updateDatasetVersion",
        "updatePipeline",
        "updatePipelineRecipient",
        "updatePipelineTemplate",
        "updatePipelineVersion",
        "updateSavedQuery",
        "updateTemplateVersion",
        "updateWebapp",
        "updateWorkspace",
        "updateWorkspaceMember",
        "upgradePipelineVersionFromTemplate",
        "uploadPipeline",
        "writeFileContent",
    }

    def test_every_mutation_is_classified(self):
        self.assertEqual(
            self.ALLOWED,
            {
                name
                for name, field in schema.mutation_type.fields.items()
                if not get_root_field_access(field).refuse_workspace_token
                and not get_root_field_access(field).public
            },
        )


class WorkspaceTokenQueriesTest(TestCase):
    """The queries refused to workspace tokens: they select by person, not by workspace,
    so nothing else confines them.
    """

    REFUSED = {
        "activeWorkspaceCopyRun",
        "mcpAuthorizationRequest",
        "mcpConnections",
        "pendingWorkspaceInvitations",
    }

    def test_refused_queries(self):
        self.assertEqual(
            self.REFUSED,
            {
                name
                for name, field in schema.query_type.fields.items()
                if get_root_field_access(field).refuse_workspace_token
            },
        )


class TwoFactorPendingSessionTest(GraphQLTestCase):
    """A session opened by SSO, whose user has not entered their two-factor code yet."""

    client_class = Client

    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user(
            "jane@bluesquarehub.com", "password", is_superuser=True
        )
        cls.WORKSPACE = create_workspace(cls.USER, name="Workspace", description="")
        cls.DATASET = Dataset.objects.create_if_has_perm(
            cls.USER, cls.WORKSPACE, name="Private dataset", description=""
        )
        cls.USER.emaildevice_set.create(name="default", user=cls.USER)

    def setUp(self):
        super().setUp()
        self.client.force_login(self.USER)

    def test_closed_field_is_refused(self):
        r = self.run_query("{ teams { items { name } } }")
        self.assertEqual("UNAUTHENTICATED", r["errors"][0]["extensions"]["code"])

    def test_public_field_answers_as_to_an_anonymous_caller(self):
        r = self.run_query(
            "query ($id: ID!) { dataset(id: $id) { name } }",
            {"id": str(self.DATASET.id)},
        )
        self.assertEqual({"dataset": None}, r["data"])

    def test_me_reports_the_pending_session_and_nothing_of_the_user(self):
        r = self.run_query(
            """
            query ($id: ID!) {
                dataset(id: $id) { name }
                me {
                    twoFactorPending
                    hasTwoFactorEnabled
                    user { email }
                    permissions { superUser }
                }
            }
            """,
            {"id": str(self.DATASET.id)},
        )
        self.assertEqual(
            {
                "twoFactorPending": True,
                "hasTwoFactorEnabled": True,
                "user": None,
                "permissions": {"superUser": False},
            },
            r["data"]["me"],
        )

    def test_logout_closes_the_pending_session(self):
        r = self.run_query("mutation { logout { success } }")
        self.assertEqual({"logout": {"success": True}}, r["data"])
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_verified_session_reads_its_data(self):
        self.run_query("mutation { generateChallenge { success } }")
        device = self.USER.emaildevice_set.get()
        r = self.run_query(
            """
            mutation ($input: VerifyTwoFactorLoginInput!) {
                verifyTwoFactorLogin(input: $input) { success }
            }
            """,
            {"input": {"token": device.token}},
        )
        self.assertEqual({"verifyTwoFactorLogin": {"success": True}}, r["data"])
        r = self.run_query(
            "query ($id: ID!) { dataset(id: $id) { name } }",
            {"id": str(self.DATASET.id)},
        )
        self.assertEqual({"dataset": {"name": "Private dataset"}}, r["data"])


class TokenCallerTest(GraphQLTestCase):
    """The SDKs, notebooks and pipeline runs call closed fields with a token, never a session."""

    CLOSED_QUERY = "query ($id: ID!) { datasetVersion(id: $id) { id } }"

    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user("jane@bluesquarehub.com", "password")
        cls.SUPERUSER = User.objects.create_user(
            "root@bluesquarehub.com", "password", is_superuser=True
        )
        cls.WORKSPACE = create_workspace(
            cls.SUPERUSER, name="Workspace", description=""
        )
        cls.PIPELINE = Pipeline.objects.create(
            workspace=cls.WORKSPACE,
            name="Pipeline",
            code="pipeline",
            type=PipelineType.ZIPFILE,
        )

    def query_closed_field(self, token):
        return self.run_query(
            self.CLOSED_QUERY,
            {"id": str(self.WORKSPACE.id)},
            headers={"HTTP_AUTHORIZATION": f"Bearer {token}"},
        )

    def assert_accepted(self, r):
        self.assertNotIn("errors", r)
        self.assertEqual({"datasetVersion": None}, r["data"])

    def pipeline_run_token(self, state):
        run = self.PIPELINE.run(
            user=self.USER,
            pipeline_version=None,
            trigger_mode=PipelineRunTrigger.MANUAL,
            config={},
        )
        run.state = state
        run.save()
        return Signer().sign_object(run.access_token)

    def workspace_token(self, user):
        membership, _ = WorkspaceMembership.objects.get_or_create(
            workspace=self.WORKSPACE, user=user
        )
        return WorkspaceToken.issue(
            user=user, workspace=self.WORKSPACE, membership=membership
        ).sign()

    def test_running_pipeline_run_is_accepted(self):
        self.assert_accepted(
            self.query_closed_field(self.pipeline_run_token(PipelineRunState.RUNNING))
        )

    def test_finished_pipeline_run_is_refused(self):
        r = self.query_closed_field(self.pipeline_run_token(PipelineRunState.SUCCESS))
        self.assertEqual("UNAUTHENTICATED", r["errors"][0]["extensions"]["code"])

    def test_workspace_token_of_a_user_with_two_factor_is_accepted(self):
        self.USER.emaildevice_set.create(name="default", user=self.USER)
        self.assert_accepted(self.query_closed_field(self.workspace_token(self.USER)))

    @override_settings(SUPERUSER_TWO_FACTOR_REQUIRED=True)
    def test_workspace_token_of_a_superuser_required_to_use_two_factor_is_accepted(
        self,
    ):
        self.assert_accepted(
            self.query_closed_field(self.workspace_token(self.SUPERUSER))
        )
