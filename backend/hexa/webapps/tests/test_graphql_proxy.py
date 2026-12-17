import io
import json
from unittest.mock import patch

from django.conf import settings
from django.contrib.sessions.backends.db import SessionStore
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from django_otp.plugins.otp_email.models import EmailDevice
from graphql import parse

from config.schema import schema
from hexa.core.test import GraphQLTestCase
from hexa.data_studio.models import QueryLog, SavedQuery, SavedQueryVisibility
from hexa.datasets.models import (
    Dataset,
    DatasetLink,
    DatasetVersion,
    DatasetVersionFile,
)
from hexa.files.backends.base import StorageObject
from hexa.files.backends.dummy import DummyStorageClient
from hexa.pipelines.models import (
    Pipeline,
    PipelineRun,
    PipelineRunState,
    PipelineRunTrigger,
    PipelineVersion,
)
from hexa.user_management.backends import PermissionsBackend
from hexa.user_management.models import Organization, User
from hexa.webapps.middlewares import WEBAPP_SESSION_COOKIE, WEBAPP_SESSION_MAX_AGE
from hexa.webapps.models import Webapp
from hexa.webapps.scopes import SCOPE_GRANTS
from hexa.workspaces.models import (
    WorkspaceMembership,
    WorkspaceMembershipRole,
)
from hexa.workspaces.tests.testutils import create_workspace

WEBAPPS_DOMAIN = "webapps.test.local"


class WebappScopePolicyTest(SimpleTestCase):
    def _denied(self, scopes, query):
        return Webapp(allowed_operations=scopes).scope_policy.check(parse(query)).denied

    def test_allowed_root_and_nested_fields(self):
        self.assertEqual(
            self._denied(
                [Webapp.OperationScope.PIPELINES_READ],
                'query { pipeline(id: "abc") { id name currentVersion { versionNumber } } }',
            ),
            set(),
        )

    def test_root_field_outside_scopes(self):
        self.assertEqual(
            self._denied(
                [Webapp.OperationScope.USER_READ],
                'query { pipeline(id: "abc") { id } }',
            ),
            {"Query.pipeline", "Pipeline.id"},
        )

    def test_nested_field_outside_scopes(self):
        self.assertEqual(
            self._denied(
                [Webapp.OperationScope.PIPELINES_READ],
                'query { pipeline(id: "abc") { workspace { slug } } }',
            ),
            {"Pipeline.workspace", "Workspace.slug"},
        )

    def test_edge_opens_with_the_scope_that_grants_it(self):
        query = (
            'query { workspace(slug: "w") { bucket { objects { items { name } } } } }'
        )
        self.assertIn(
            "Workspace.bucket", self._denied([Webapp.OperationScope.USER_READ], query)
        )
        self.assertEqual(
            self._denied(
                [Webapp.OperationScope.USER_READ, Webapp.OperationScope.FILES_READ],
                query,
            ),
            set(),
        )

    def test_fields_inside_fragments_are_checked(self):
        for query in [
            'query { ... on Query { pipeline(id: "abc") { id } } }',
            'query { ...F } fragment F on Query { pipeline(id: "abc") { id } }',
            "query { me { ...F } } fragment F on Me { user { email } } "
            'fragment G on Query { pipeline(id: "abc") { id } }',
        ]:
            with self.subTest(query=query):
                self.assertIn(
                    "Query.pipeline",
                    self._denied([Webapp.OperationScope.USER_READ], query),
                )

    def test_alias_is_judged_by_its_field(self):
        self.assertEqual(
            self._denied(
                [Webapp.OperationScope.USER_READ],
                'query { me: pipeline(id: "abc") { id } }',
            ),
            {"Query.pipeline", "Pipeline.id"},
        )

    def test_introspection_is_allowed(self):
        self.assertEqual(
            self._denied([], "query { __typename __schema { types { name } } }"),
            set(),
        )

    def test_unknown_type_is_denied(self):
        self.assertEqual(
            self._denied(
                [Webapp.OperationScope.USER_READ],
                "query { ... on Nope { me { user { id } } } }",
            ),
            {"?.me", "?.user", "?.id"},
        )

    def test_public_webapp_policy_ignores_scopes_and_users(self):
        policy = Webapp(is_public=True).scope_policy
        for query in [
            'query { pipeline(id: "abc") { id name currentVersion { versionNumber } } }',
            'query { dataset(id: "abc") { id name latestVersion { files { items { filename } } } } }',
            'query { executeSavedQuery(input: {slug: "q"}) { success rows } }',
            'query { readFileContent(path: "public/a.csv") { content } }',
            'mutation { runPipeline(input: {id: "abc"}) { success run { id status } } }',
        ]:
            with self.subTest(query=query):
                self.assertEqual(policy.check(parse(query)).denied, set())
        for query, denied in [
            ("query { me { user { email } } }", "Query.me"),
            ('query { workspace(slug: "w") { slug } }', "Query.workspace"),
            ('query { dataset(id: "abc") { createdBy { email } } }', "User.email"),
            ('query { pipelineRun(id: "abc") { user { id } } }', "User.id"),
            (
                'mutation { prepareObjectUpload(input: {workspaceSlug: "w", objectKey: "k"}) { success } }',
                "Mutation.prepareObjectUpload",
            ),
        ]:
            with self.subTest(query=query):
                self.assertIn(denied, policy.check(parse(query)).denied)

    def test_operations_lists_the_root_fields(self):
        check = Webapp().scope_policy.check(
            parse(
                "query { __typename ... on Query { me { user { id } } } } "
                'mutation { runPipeline(input: {id: "abc"}) { success } }'
            )
        )
        self.assertEqual(check.operations, {"me", "runPipeline"})

    def test_documented_examples_are_allowed(self):
        """The example web apps in docs/en/static-webapps.md."""
        scope = Webapp.OperationScope
        examples = [
            (
                [scope.USER_READ],
                "query { me { user { id email displayName } } "
                'workspace(slug: "w") { slug name description } }',
            ),
            (
                [scope.PIPELINES_READ],
                'query { pipelines(workspaceSlug: "w", page: 1, perPage: 50) '
                "{ items { id code name description schedule } } }",
            ),
            (
                [scope.PIPELINES_READ, scope.PIPELINES_RUN],
                'mutation { runPipeline(input: {id: "abc", config: {}}) '
                "{ success errors run { id status } } }",
            ),
            (
                [scope.PIPELINES_READ],
                'query { pipelineRun(id: "abc") { status } }',
            ),
            (
                [scope.USER_READ, scope.FILES_READ],
                'query { workspace(slug: "w") { bucket { objects(page: 1, perPage: 200, '
                "ignoreHiddenFiles: true) { items { key name path type } } } } }",
            ),
            (
                [scope.FILES_READ],
                'query { readFileContent(workspaceSlug: "w", filePath: "a.csv", '
                "startLine: 1, endLine: 100) { success content } }",
            ),
            (
                [scope.USER_READ, scope.DATASETS_READ],
                'query { workspace(slug: "w") { datasets(page: 1, perPage: 50) { items '
                "{ dataset { id slug name description latestVersion { name createdAt } } } } } }",
            ),
            (
                [scope.DATABASE_READ],
                'query { executeSavedQuery(input: {slug: "q", maxRows: 100}) '
                "{ success errors columns rows rowCount truncated } }",
            ),
        ]
        for scopes, query in examples:
            with self.subTest(query=query):
                self.assertEqual(self._denied(scopes, query), set())

    def test_pipeline_and_dataset_extras_are_allowed(self):
        scope = Webapp.OperationScope
        for scopes, query in [
            (
                [scope.PIPELINES_READ],
                'query { pipeline(id: "abc") { createdAt updatedAt functionalType '
                "permissions { run stopPipeline } "
                "runs { items { status triggerMode version { versionNumber } } } } }",
            ),
            (
                [scope.DATASETS_READ],
                'query { dataset(id: "abc") { sharedWithOrganization links { items { isPinned } } } }',
            ),
        ]:
            with self.subTest(query=query):
                self.assertEqual(self._denied(scopes, query), set())

    def test_widened_fields_are_allowed(self):
        scope = Webapp.OperationScope
        for scopes, query in [
            (
                [scope.DATASETS_READ],
                'query { datasetVersion(id: "abc") { attributes { key value } '
                "permissions { download } files { items { rows columns properties "
                "createdBy { email } fileSample { sample status } } } } }",
            ),
            (
                [scope.DATASETS_READ],
                'query { dataset(id: "abc") { targetId permissions { update } '
                "links { items { createdBy { email } permissions { pin } } } } }",
            ),
            (
                [scope.PIPELINES_READ],
                'query { pipeline(id: "abc") { tags { name } config '
                "versions { items { name user { email } permissions { update } } } "
                "runs { items { logs config messages { message priority } "
                "user { email } stoppedBy { email } "
                "outputs { ... on DatabaseTable { name count columns { name type } } } "
                "} } } }",
            ),
            (
                [scope.PIPELINES_READ, scope.DATASETS_READ],
                'query { pipelineRun(id: "abc") { datasetVersions { name dataset { slug } } } }',
            ),
            (
                [scope.USER_READ],
                'query { workspace(slug: "w") { tags { name } webappsEnabled '
                "permissions { createDataset } currentMembership { id role } "
                "organization { type url logo } } }",
            ),
            (
                [scope.USER_READ, scope.FILES_READ],
                'query { workspace(slug: "w") { bucket { name } } }',
            ),
            (
                [scope.USER_READ],
                "query { countries { code whoInfo { region { code name } defaultCRS "
                'simplifiedExtent } } boundaries(country_code: "BE", level: "1") '
                "{ id name parent extent administrative_level country { code } } }",
            ),
            (
                [scope.DATASETS_READ],
                'query { datasetLinkBySlug(workspaceSlug: "w", datasetSlug: "d") '
                '{ dataset { name } } datasetVersionFile(id: "abc") { filename } }',
            ),
            (
                [scope.PIPELINES_READ],
                'query { pipelineParameterChoices(pipelineVersionId: "abc", '
                'parameterCode: "country") }',
            ),
            (
                [scope.PIPELINES_READ],
                'query { pipeline(id: "abc") { permissions { createTemplateVersion '
                "{ isAllowed reasons } } } }",
            ),
        ]:
            with self.subTest(query=query):
                self.assertEqual(self._denied(scopes, query), set())

    def test_sensitive_fields_stay_denied(self):
        all_scopes = list(SCOPE_GRANTS)
        for query, field in [
            (
                'query { workspace(slug: "w") { connections { slug } } }',
                "Workspace.connections",
            ),
            (
                'query { workspace(slug: "w") { configuration } }',
                "Workspace.configuration",
            ),
            ('query { pipeline(id: "abc") { webhookUrl } }', "Pipeline.webhookUrl"),
            (
                'query { pipelineVersion(id: "abc") { zipfile } }',
                "PipelineVersion.zipfile",
            ),
            (
                'query { dataset(id: "abc") { workspace { slug } } }',
                "Dataset.workspace",
            ),
            (
                'query { pipelineRun(id: "abc") { outputs { ... on DatabaseTable { rows { items } } } } }',
                "DatabaseTable.rows",
            ),
        ]:
            with self.subTest(field=field):
                self.assertIn(field, self._denied(all_scopes, query))

    def test_missing_scopes_suggests_a_small_set(self):
        policy = Webapp(
            allowed_operations=[Webapp.OperationScope.USER_READ]
        ).scope_policy
        self.assertEqual(
            policy.missing_scopes(
                {"Workspace.datasets", "DatasetLink.dataset", "Dataset.name"}
            ),
            {Webapp.OperationScope.DATASETS_READ},
        )
        self.assertEqual(
            Webapp().scope_policy.missing_scopes({"Query.me", "User.email"}),
            {Webapp.OperationScope.USER_READ},
        )
        self.assertEqual(policy.missing_scopes({"Workspace.connections"}), set())

    def test_every_listed_field_exists_in_the_schema(self):
        """A typo would silently take a field away from web apps."""
        for scope, grant in SCOPE_GRANTS.items():
            for type_name, fields in grant.fields.items():
                graphql_type = schema.get_type(type_name)
                with self.subTest(scope=scope, type=type_name):
                    self.assertIsNotNone(graphql_type)
                    self.assertLessEqual(fields, set(graphql_type.fields))

    def test_every_granted_permission_exists(self):
        """A typo would silently take a permission away from web apps."""
        for scope, grant in SCOPE_GRANTS.items():
            for perm in grant.permissions:
                app_label, name = perm.split(".")
                module = PermissionsBackend._get_permission_module(app_label)
                with self.subTest(scope=scope, perm=perm):
                    self.assertTrue(hasattr(module, name))


@override_settings(
    WEBAPPS_DOMAIN=WEBAPPS_DOMAIN,
    ALLOWED_HOSTS=["*"],
)
class GraphQLProxyMiddlewareTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user("proxy@test.com", "password")
        cls.WORKSPACE = create_workspace(name="Proxy WS")
        WorkspaceMembership.objects.create(
            user=cls.USER,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.ADMIN,
        )
        cls.WEBAPP_PRIVATE = Webapp.objects.create(
            name="Private App",
            slug="private-app",
            subdomain="private-app",
            url="http://example.com",
            workspace=cls.WORKSPACE,
            created_by=cls.USER,
            is_public=False,
            allowed_operations=[
                Webapp.OperationScope.PIPELINES_READ,
                Webapp.OperationScope.USER_READ,
            ],
        )
        cls.WEBAPP_PUBLIC = Webapp.objects.create(
            name="Public App",
            slug="public-app",
            subdomain="public-app",
            url="http://example.com",
            workspace=cls.WORKSPACE,
            created_by=cls.USER,
            is_public=True,
        )

    def setUp(self):
        # The Sentry denial throttle lives in the cache, which outlives a test.
        cache.clear()

    def _create_webapp_session(self, webapp, user):
        session = SessionStore()
        session.set_expiry(WEBAPP_SESSION_MAX_AGE)
        session["user_id"] = str(user.pk)
        session["webapp_id"] = str(webapp.pk)
        session.create()
        return session

    def _graphql_post(self, subdomain, query, session_key=None, extra_headers=None):
        kwargs = {
            "data": json.dumps({"query": query}),
            "content_type": "application/json",
            "HTTP_HOST": f"{subdomain}.{WEBAPPS_DOMAIN}",
            **(extra_headers or {}),
        }
        if session_key:
            self.client.cookies[WEBAPP_SESSION_COOKIE] = session_key
        return self.client.post("/graphql/", **kwargs)

    def test_no_session_returns_401(self):
        response = self._graphql_post("private-app", "query { me { user { email } } }")
        self.assertEqual(response.status_code, 401)
        data = json.loads(response.content)
        self.assertEqual(data["errors"][0]["message"], "Authentication required")

    def test_allowed_pipeline_query_returns_data(self):
        pipeline = Pipeline.objects.create(
            workspace=self.WORKSPACE,
            name="Test Pipeline",
            code="test-pipeline",
        )
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        response = self._graphql_post(
            "private-app",
            f'query {{ pipeline(id: "{pipeline.id}") {{ id name }} }}',
            session_key=session.session_key,
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data["data"]["pipeline"]["id"], str(pipeline.id))
        self.assertEqual(data["data"]["pipeline"]["name"], "Test Pipeline")

    def test_user_with_two_factor_can_query(self):
        EmailDevice.objects.create(user=self.USER, name="default", confirmed=True)
        pipeline = Pipeline.objects.create(
            workspace=self.WORKSPACE, name="2FA Pipeline", code="2fa-pipeline"
        )
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        response = self._graphql_post(
            "private-app",
            f'query {{ pipeline(id: "{pipeline.id}") {{ id }} me {{ user {{ email }} }} }}',
            session_key=session.session_key,
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertNotIn("errors", data)
        self.assertEqual(data["data"]["pipeline"]["id"], str(pipeline.id))
        self.assertEqual(data["data"]["me"]["user"]["email"], self.USER.email)

    def _create_scoped_webapp(self, slug, scopes):
        return Webapp.objects.create(
            name=slug,
            slug=slug,
            subdomain=slug,
            url="http://example.com",
            workspace=self.WORKSPACE,
            created_by=self.USER,
            is_public=False,
            allowed_operations=scopes,
        )

    def test_allowed_workspace_query_returns_data(self):
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        response = self._graphql_post(
            "private-app",
            f'query {{ workspace(slug: "{self.WORKSPACE.slug}") {{ slug name }} }}',
            session_key=session.session_key,
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data["data"]["workspace"]["slug"], self.WORKSPACE.slug)
        self.assertEqual(data["data"]["workspace"]["name"], self.WORKSPACE.name)

    def test_allowed_pipelines_list_query_returns_data(self):
        Pipeline.objects.create(workspace=self.WORKSPACE, name="Alpha", code="alpha")
        Pipeline.objects.create(workspace=self.WORKSPACE, name="Beta", code="beta")
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        response = self._graphql_post(
            "private-app",
            f'query {{ pipelines(workspaceSlug: "{self.WORKSPACE.slug}") {{ items {{ code name }} }} }}',
            session_key=session.session_key,
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        codes = {p["code"] for p in data["data"]["pipelines"]["items"]}
        self.assertEqual(codes, {"alpha", "beta"})

    def test_allowed_pipeline_by_code_query_returns_data(self):
        Pipeline.objects.create(
            workspace=self.WORKSPACE, name="By Code", code="by-code"
        )
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        response = self._graphql_post(
            "private-app",
            f'query {{ pipelineByCode(workspaceSlug: "{self.WORKSPACE.slug}", code: "by-code") {{ code name }} }}',
            session_key=session.session_key,
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data["data"]["pipelineByCode"]["code"], "by-code")
        self.assertEqual(data["data"]["pipelineByCode"]["name"], "By Code")

    def test_allowed_run_pipeline_mutation_creates_run(self):
        pipeline = Pipeline.objects.create(
            workspace=self.WORKSPACE, name="Runnable", code="runnable"
        )
        PipelineVersion.objects.create(
            pipeline=pipeline,
            version_number=1,
            description="v1",
            zipfile=b"some_bytes",
        )
        webapp = self._create_scoped_webapp(
            "run-app", [Webapp.OperationScope.PIPELINES_RUN]
        )
        session = self._create_webapp_session(webapp, self.USER)
        response = self._graphql_post(
            "run-app",
            f'mutation {{ runPipeline(input: {{id: "{pipeline.id}", config: {{}}}}) {{ success errors run {{ id }} }} }}',
            session_key=session.session_key,
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(data["data"]["runPipeline"]["success"])
        self.assertEqual(data["data"]["runPipeline"]["errors"], [])
        run = PipelineRun.objects.get(id=data["data"]["runPipeline"]["run"]["id"])
        self.assertEqual(run.pipeline, pipeline)
        self.assertEqual(run.user, self.USER)

    @patch("hexa.files.schema.queries.storage")
    def test_allowed_get_file_by_path_query_returns_file(self, mock_storage):
        self.WORKSPACE.bucket_name = "proxy-ws-bucket"
        self.WORKSPACE.save()
        mock_storage.get_bucket_object.return_value = StorageObject(
            key="data.csv",
            name="data.csv",
            path="folder/data.csv",
            size=42,
            updated_at=None,
            type="file",
        )
        webapp = self._create_scoped_webapp(
            "files-read-app", [Webapp.OperationScope.FILES_READ]
        )
        session = self._create_webapp_session(webapp, self.USER)
        response = self._graphql_post(
            "files-read-app",
            f'query {{ getFileByPath(workspaceSlug: "{self.WORKSPACE.slug}", path: "folder/data.csv") {{ name path size }} }}',
            session_key=session.session_key,
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(
            data["data"]["getFileByPath"],
            {"name": "data.csv", "path": "folder/data.csv", "size": 42},
        )
        mock_storage.get_bucket_object.assert_called_once_with(
            "proxy-ws-bucket", "folder/data.csv"
        )

    @patch("hexa.files.schema.mutations.storage")
    def test_allowed_prepare_object_upload_mutation_returns_upload_url(
        self, mock_storage
    ):
        self.WORKSPACE.bucket_name = "proxy-ws-bucket"
        self.WORKSPACE.save()
        mock_storage.generate_upload_url.return_value = (
            "https://signed.example.com/upload",
            {"X-Upload-Header": "yes"},
        )
        webapp = self._create_scoped_webapp(
            "files-write-app", [Webapp.OperationScope.FILES_WRITE]
        )
        session = self._create_webapp_session(webapp, self.USER)
        response = self._graphql_post(
            "files-write-app",
            f'mutation {{ prepareObjectUpload(input: {{workspaceSlug: "{self.WORKSPACE.slug}", objectKey: "uploads/file.bin"}}) {{ success errors uploadUrl }} }}',
            session_key=session.session_key,
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(data["data"]["prepareObjectUpload"]["success"])
        self.assertEqual(data["data"]["prepareObjectUpload"]["errors"], [])
        self.assertEqual(
            data["data"]["prepareObjectUpload"]["uploadUrl"],
            "https://signed.example.com/upload",
        )
        mock_storage.generate_upload_url.assert_called_once()
        call_kwargs = mock_storage.generate_upload_url.call_args.kwargs
        self.assertEqual(call_kwargs["bucket_name"], "proxy-ws-bucket")
        self.assertEqual(call_kwargs["target_key"], "uploads/file.bin")

    def test_allowed_dataset_query_returns_data(self):
        dataset = Dataset.objects.create(
            workspace=self.WORKSPACE,
            created_by=self.USER,
            name="Webapp Read",
            slug="webapp-read",
        )
        DatasetLink.objects.create(
            dataset=dataset, workspace=self.WORKSPACE, created_by=self.USER
        )
        webapp = self._create_scoped_webapp(
            "datasets-read-app", [Webapp.OperationScope.DATASETS_READ]
        )
        dataset.ensure_public_slug()
        session = self._create_webapp_session(webapp, self.USER)
        response = self._graphql_post(
            "datasets-read-app",
            f'query {{ dataset(id: "{dataset.id}") {{ id name slug publicSlug }} }}',
            session_key=session.session_key,
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data["data"]["dataset"]["id"], str(dataset.id))
        self.assertEqual(data["data"]["dataset"]["name"], "Webapp Read")
        self.assertEqual(data["data"]["dataset"]["publicSlug"], "webapp-read")

    def test_dataset_shortcuts_return_data(self):
        dataset = Dataset.objects.create_if_has_perm(
            principal=self.USER,
            workspace=self.WORKSPACE,
            name="Shortcut",
            description="",
        )
        version = DatasetVersion.objects.create_if_has_perm(
            principal=self.USER, dataset=dataset, name="v1", changelog=None
        )
        file = DatasetVersionFile.objects.create_if_has_perm(
            principal=self.USER,
            dataset_version=version,
            uri="data.csv",
            content_type="text/csv",
        )
        data = self._post_with_scopes(
            "dataset-shortcuts-app",
            [Webapp.OperationScope.DATASETS_READ],
            f'query {{ datasetLinkBySlug(workspaceSlug: "{self.WORKSPACE.slug}", '
            f'datasetSlug: "{dataset.slug}") {{ dataset {{ name }} }} '
            f'datasetVersionFile(id: "{file.id}") {{ filename }} }}',
        )
        self.assertEqual(data["datasetLinkBySlug"]["dataset"]["name"], "Shortcut")
        self.assertEqual(data["datasetVersionFile"]["filename"], "data.csv")

    def test_allowed_create_dataset_mutation_returns_data(self):
        webapp = self._create_scoped_webapp(
            "datasets-write-app", [Webapp.OperationScope.DATASETS_WRITE]
        )
        session = self._create_webapp_session(webapp, self.USER)
        response = self._graphql_post(
            "datasets-write-app",
            f'mutation {{ createDataset(input: {{workspaceSlug: "{self.WORKSPACE.slug}", name: "Webapp Dataset", description: "From webapp"}}) {{ success errors dataset {{ name slug }} }} }}',
            session_key=session.session_key,
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(data["data"]["createDataset"]["success"])
        self.assertEqual(data["data"]["createDataset"]["errors"], [])
        self.assertEqual(
            data["data"]["createDataset"]["dataset"]["name"], "Webapp Dataset"
        )
        dataset = Dataset.objects.get(
            workspace=self.WORKSPACE,
            slug=data["data"]["createDataset"]["dataset"]["slug"],
        )
        self.assertEqual(dataset.name, "Webapp Dataset")
        self.assertEqual(dataset.created_by, self.USER)

    def _post_with_scopes(self, slug, scopes, query):
        webapp = self._create_scoped_webapp(slug, scopes)
        session = self._create_webapp_session(webapp, self.USER)
        response = self._graphql_post(slug, query, session_key=session.session_key)
        self.assertEqual(response.status_code, 200)
        return json.loads(response.content)["data"]

    def _create_pipeline_with_version(self, code):
        pipeline = Pipeline.objects.create(
            workspace=self.WORKSPACE, name=code, code=code
        )
        version = PipelineVersion.objects.create(
            pipeline=pipeline, version_number=1, zipfile=b"some_bytes"
        )
        return pipeline, version

    def test_allowed_stop_pipeline_mutation_stops_run(self):
        pipeline, version = self._create_pipeline_with_version("stoppable")
        run = PipelineRun.objects.create(
            user=self.USER,
            pipeline=pipeline,
            pipeline_version=version,
            run_id="running",
            trigger_mode=PipelineRunTrigger.MANUAL,
            execution_date=timezone.now(),
            state=PipelineRunState.RUNNING,
        )
        data = self._post_with_scopes(
            "stop-app",
            [Webapp.OperationScope.PIPELINES_RUN],
            f'mutation {{ stopPipeline(input: {{runId: "{run.id}"}}) {{ success errors }} }}',
        )
        self.assertEqual(data["stopPipeline"], {"success": True, "errors": []})
        run.refresh_from_db()
        self.assertEqual(run.state, PipelineRunState.TERMINATING)

    def test_allowed_pipeline_version_query_returns_data(self):
        _, version = self._create_pipeline_with_version("versioned")
        data = self._post_with_scopes(
            "version-app",
            [Webapp.OperationScope.PIPELINES_READ],
            f'query {{ pipelineVersion(id: "{version.id}") {{ versionNumber }} }}',
        )
        self.assertEqual(data["pipelineVersion"], {"versionNumber": 1})

    @patch("hexa.files.schema.queries.storage")
    def test_allowed_read_file_content_query_returns_content(self, mock_storage):
        mock_storage.get_bucket_object.return_value = StorageObject(
            key="a.txt",
            name="a.txt",
            path="a.txt",
            size=5,
            updated_at=None,
            type="file",
        )
        mock_storage.read_object.return_value = b"hello"
        data = self._post_with_scopes(
            "read-file-app",
            [Webapp.OperationScope.FILES_READ],
            f'query {{ readFileContent(workspaceSlug: "{self.WORKSPACE.slug}", filePath: "a.txt") '
            "{ success errors content } }",
        )
        self.assertEqual(
            data["readFileContent"], {"success": True, "errors": [], "content": "hello"}
        )

    @patch("hexa.files.schema.queries.storage")
    def test_allowed_read_file_content_query_returns_line_window(self, mock_storage):
        mock_storage.get_bucket_object.return_value = StorageObject(
            key="a.txt",
            name="a.txt",
            path="a.txt",
            size=6,
            updated_at=None,
            type="file",
        )
        mock_storage.read_object.return_value = b"a\nb\nc\n"
        data = self._post_with_scopes(
            "read-file-window-app",
            [Webapp.OperationScope.FILES_READ],
            f'query {{ readFileContent(workspaceSlug: "{self.WORKSPACE.slug}", filePath: "a.txt", '
            "startLine: 2, endLine: 2) { content startLine endLine totalLines notice } }",
        )
        self.assertEqual(
            data["readFileContent"],
            {
                "content": "b\n",
                "startLine": 2,
                "endLine": 2,
                "totalLines": 3,
                "notice": None,
            },
        )

    @patch("hexa.files.schema.mutations.storage")
    def test_allowed_prepare_object_download_mutation_returns_url(self, mock_storage):
        mock_storage.generate_download_url.return_value = (
            "https://signed.example.com/dl"
        )
        data = self._post_with_scopes(
            "download-app",
            [Webapp.OperationScope.FILES_READ],
            f'mutation {{ prepareObjectDownload(input: {{workspaceSlug: "{self.WORKSPACE.slug}", '
            'objectKey: "a.txt"}) { success errors downloadUrl } }',
        )
        self.assertEqual(
            data["prepareObjectDownload"],
            {
                "success": True,
                "errors": [],
                "downloadUrl": "https://signed.example.com/dl",
            },
        )

    @patch("hexa.datasets.schema.types.generate_download_url")
    def test_allowed_dataset_file_download_url_is_returned(
        self, mock_generate_download_url
    ):
        mock_generate_download_url.return_value = "https://signed.example.com/data.csv"
        dataset = Dataset.objects.create_if_has_perm(
            principal=self.USER, workspace=self.WORKSPACE, name="Files", description=""
        )
        version = DatasetVersion.objects.create_if_has_perm(
            principal=self.USER, dataset=dataset, name="v1", changelog=None
        )
        DatasetVersionFile.objects.create_if_has_perm(
            principal=self.USER,
            dataset_version=version,
            uri="data.csv",
            content_type="text/csv",
        )
        data = self._post_with_scopes(
            "dataset-file-app",
            [Webapp.OperationScope.DATASETS_READ],
            f'query {{ datasetVersion(id: "{version.id}") '
            "{ files { items { filename downloadUrl } } } }",
        )
        [file] = data["datasetVersion"]["files"]["items"]
        self.assertEqual(
            file,
            {
                "filename": "data.csv",
                "downloadUrl": "https://signed.example.com/data.csv",
            },
        )

    def test_allowed_dataset_write_mutations(self):
        dataset = Dataset.objects.create_if_has_perm(
            principal=self.USER,
            workspace=self.WORKSPACE,
            name="Writable",
            description="",
        )
        scopes = [Webapp.OperationScope.DATASETS_WRITE]

        data = self._post_with_scopes(
            "dataset-update-app",
            scopes,
            f'mutation {{ updateDataset(input: {{datasetId: "{dataset.id}", name: "Renamed"}}) '
            "{ success errors dataset { name } } }",
        )
        self.assertEqual(data["updateDataset"]["dataset"], {"name": "Renamed"})

        data = self._post_with_scopes(
            "version-create-app",
            scopes,
            f'mutation {{ createDatasetVersion(input: {{datasetId: "{dataset.id}", name: "v1"}}) '
            "{ success errors version { id } } }",
        )
        self.assertEqual(data["createDatasetVersion"]["errors"], [])
        version_id = data["createDatasetVersion"]["version"]["id"]

        data = self._post_with_scopes(
            "version-update-app",
            scopes,
            f'mutation {{ updateDatasetVersion(input: {{versionId: "{version_id}", changelog: "Notes"}}) '
            "{ success errors version { changelog } } }",
        )
        self.assertEqual(
            data["updateDatasetVersion"]["version"], {"changelog": "Notes"}
        )

        data = self._post_with_scopes(
            "version-file-app",
            scopes,
            f'mutation {{ createDatasetVersionFile(input: {{versionId: "{version_id}", '
            'uri: "data.csv", contentType: "text/csv"}) { success errors file { filename } } }',
        )
        self.assertEqual(
            data["createDatasetVersionFile"],
            {"success": True, "errors": [], "file": {"filename": "data.csv"}},
        )

    def test_allowed_me_query_returns_authenticated_user(self):
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        response = self._graphql_post(
            "private-app",
            "query { me { user { email } } }",
            session_key=session.session_key,
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data["data"]["me"]["user"]["email"], self.USER.email)

    def test_disallowed_operation_returns_403(self):
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        response = self._graphql_post(
            "private-app",
            "mutation { runPipeline(input: {}) { success } }",
            session_key=session.session_key,
        )
        self.assertEqual(response.status_code, 403)
        data = json.loads(response.content)
        self.assertIn("runPipeline", data["errors"][0]["message"])

    def test_user_read_cannot_reach_execute_sql(self):
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        response = self._graphql_post(
            "private-app",
            f"""query {{
                workspace(slug: "{self.WORKSPACE.slug}") {{
                    database {{
                        executeSQL(query: "SELECT 1") {{ success errors rows }}
                    }}
                }}
            }}""",
            session_key=session.session_key,
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(QueryLog.objects.filter(workspace=self.WORKSPACE).exists())

    def _execute_saved_query(self, webapp, subdomain, slug):
        session = self._create_webapp_session(webapp, self.USER)
        return self._graphql_post(
            subdomain,
            f"""query {{
                executeSavedQuery(input: {{ slug: "{slug}" }}) {{
                    success errors rows
                }}
            }}""",
            session_key=session.session_key,
        )

    def _create_saved_query(self, visibility=SavedQueryVisibility.WORKSPACE):
        # Shared by default: a web app authenticates as the workspace rather than
        # as a person, so it only ever reaches WORKSPACE-visibility queries.
        return SavedQuery.objects.create(
            workspace=self.WORKSPACE,
            created_by=self.USER,
            name="Probe",
            content="SELECT 1 AS probe",
            visibility=visibility,
        )

    def test_database_read_scope_passes_parameters(self):
        """Verifies that web apps with DATABASE_READ scope can pass parameters to executeSavedQuery."""
        saved_query = SavedQuery.objects.create(
            workspace=self.WORKSPACE,
            created_by=self.USER,
            name="Templated probe",
            content="SELECT {{ n }} AS probe",
            visibility=SavedQueryVisibility.WORKSPACE,
            parameters=[
                {
                    "name": "n",
                    "type": "INTEGER",
                    "multiple": False,
                    "required": True,
                    "default": None,
                    "help": "",
                }
            ],
        )
        webapp = self._create_scoped_webapp(
            "db-app", [Webapp.OperationScope.DATABASE_READ]
        )
        session = self._create_webapp_session(webapp, self.USER)

        with patch(
            "hexa.data_studio.query_runner.execute_database_query",
            return_value={
                "columns": ["probe"],
                "rows": [{"probe": 2}],
                "row_count": 1,
                "truncated": False,
                "duration_ms": 1,
                "first_row": {"probe": 2},
                "last_row": {"probe": 2},
            },
        ) as execute:
            response = self._graphql_post(
                "db-app",
                f"""query {{
                    executeSavedQuery(input: {{
                        slug: "{saved_query.slug}", parameters: {{ n: 2 }}
                    }}) {{ success errors rows }}
                }}""",
                session_key=session.session_key,
            )

        self.assertEqual(response.status_code, 200)
        result = json.loads(response.content)["data"]["executeSavedQuery"]
        self.assertTrue(result["success"], result["errors"])
        # Parameter values are bound safely through psycopg2 rather than inlined into SQL.
        statement = execute.call_args.args[1]
        self.assertIn("%s", statement.sql)
        self.assertNotIn("2", statement.sql)
        self.assertEqual([2], statement.params)

        query_log = QueryLog.objects.get(workspace=self.WORKSPACE)
        self.assertEqual(QueryLog.Origin.WEBAPP, query_log.origin)
        self.assertEqual({"n": 2}, query_log.parameters)

    def test_database_read_scope_cannot_reach_execute_sql(self):
        """Web apps with DATABASE_READ scope cannot execute arbitrary SQL queries."""
        webapp = self._create_scoped_webapp(
            "db-app", [Webapp.OperationScope.DATABASE_READ]
        )
        session = self._create_webapp_session(webapp, self.USER)

        response = self._graphql_post(
            "db-app",
            f"""query {{
                workspace(slug: "{self.WORKSPACE.slug}") {{
                    database {{ executeSQL(query: "SELECT 1") {{ success errors }} }}
                }}
            }}""",
            session_key=session.session_key,
        )

        # `workspace` is not in this scope, so the proxy refuses it outright.
        self.assertEqual(403, response.status_code)
        self.assertEqual(0, QueryLog.objects.count())

    def test_database_read_scope_runs_a_saved_query(self):
        saved_query = self._create_saved_query()
        webapp = self._create_scoped_webapp(
            "db-app", [Webapp.OperationScope.DATABASE_READ]
        )

        # This class's workspace has no provisioned database (it is created
        # without a principal). What is under test here is the scope gate and
        # how the run is attributed; executing SQL for real is covered in
        # hexa.data_studio.tests.test_schema.
        with patch(
            "hexa.data_studio.query_runner.execute_database_query",
            return_value={
                "columns": ["probe"],
                "rows": [{"probe": 1}],
                "row_count": 1,
                "truncated": False,
                "duration_ms": 1,
                "first_row": {"probe": 1},
                "last_row": {"probe": 1},
            },
        ):
            response = self._execute_saved_query(webapp, "db-app", saved_query.slug)

        self.assertEqual(response.status_code, 200)
        result = json.loads(response.content)["data"]["executeSavedQuery"]
        self.assertEqual(
            {"success": True, "errors": [], "rows": [{"probe": 1}]}, result
        )
        log = QueryLog.objects.get()
        self.assertEqual(QueryLog.Origin.WEBAPP, log.origin)
        self.assertEqual(saved_query, log.saved_query)
        self.assertEqual(self.USER, log.user)

    def test_pagination_arguments_pass_through_the_proxy(self):
        # The proxy gates on top-level field names only, so input fields added to
        # executeSavedQuery need no allowlisting. Pinned here so that a stricter
        # proxy cannot silently strip a web app's sorting and paging.
        saved_query = self._create_saved_query()
        webapp = self._create_scoped_webapp(
            "db-app", [Webapp.OperationScope.DATABASE_READ]
        )
        session = self._create_webapp_session(webapp, self.USER)

        with patch(
            "hexa.data_studio.query_runner.execute_database_query",
            return_value={
                "columns": ["probe"],
                "rows": [{"probe": 1}, {"probe": 2}],
                "row_count": 2,
                "truncated": True,
                "duration_ms": 1,
                "first_row": {"probe": 1},
                "last_row": {"probe": 2},
            },
        ) as execute:
            response = self._graphql_post(
                "db-app",
                f"""query {{
                    executeSavedQuery(input: {{
                        slug: "{saved_query.slug}"
                        orderBy: [{{ column: "probe", direction: DESC }}]
                        perPage: 2
                        page: 3
                    }}) {{
                        success errors
                        pageInfo {{ hasNextPage hasPreviousPage pageNumber }}
                    }}
                }}""",
                session_key=session.session_key,
            )

        self.assertEqual(response.status_code, 200)
        result = json.loads(response.content)["data"]["executeSavedQuery"]
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "pageInfo": {
                    "hasNextPage": True,
                    "hasPreviousPage": True,
                    "pageNumber": 3,
                },
            },
            result,
        )
        statement = execute.call_args.args[1]
        self.assertEqual([3, 4], statement.params)

    def test_private_saved_query_is_out_of_reach(self):
        # A web app authenticates as the workspace, not as the query's author, so
        # a PRIVATE query stays the author's own even with the scope granted.
        saved_query = self._create_saved_query(visibility=SavedQueryVisibility.PRIVATE)
        webapp = self._create_scoped_webapp(
            "db-app", [Webapp.OperationScope.DATABASE_READ]
        )

        response = self._execute_saved_query(webapp, "db-app", saved_query.slug)

        self.assertEqual(response.status_code, 200)
        result = json.loads(response.content)["data"]["executeSavedQuery"]
        self.assertEqual(["SAVED_QUERY_NOT_FOUND"], result["errors"])
        self.assertEqual(0, QueryLog.objects.count())

    def test_saved_query_needs_the_database_read_scope(self):
        saved_query = self._create_saved_query()

        response = self._execute_saved_query(
            self.WEBAPP_PRIVATE, "private-app", saved_query.slug
        )

        self.assertEqual(response.status_code, 403)
        self.assertIn(
            "executeSavedQuery", json.loads(response.content)["errors"][0]["message"]
        )

    def test_database_read_scope_does_not_expose_the_sql(self):
        """The scope buys execution, not the query text: a web app that could
        read `content` could rewrite the query and run that instead.
        """
        webapp = self._create_scoped_webapp(
            "db-app-2", [Webapp.OperationScope.DATABASE_READ]
        )
        session = self._create_webapp_session(webapp, self.USER)

        lookups = [
            'savedQuery(id: "00000000-0000-0000-0000-000000000000")',
            'savedQueryBySlug(workspaceSlug: "ws", slug: "probe")',
        ]
        for lookup in lookups:
            with self.subTest(lookup=lookup):
                response = self._graphql_post(
                    "db-app-2",
                    f"query {{ {lookup} {{ content }} }}",
                    session_key=session.session_key,
                )
                self.assertEqual(response.status_code, 403)

    def test_introspection_passes_through(self):
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        response = self._graphql_post(
            "private-app",
            "query { __typename }",
            session_key=session.session_key,
        )
        self.assertEqual(response.status_code, 200)

    def test_mixed_allowed_and_disallowed_returns_403(self):
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        response = self._graphql_post(
            "private-app",
            'query { pipeline(id: "00000000-0000-0000-0000-000000000000") { id } getFileByPath(objectKey: "f", workspaceSlug: "w") { name } }',
            session_key=session.session_key,
        )
        self.assertEqual(response.status_code, 403)

    def test_invalid_json_returns_400(self):
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        self.client.cookies[WEBAPP_SESSION_COOKIE] = session.session_key
        response = self.client.post(
            "/graphql/",
            data="not json",
            content_type="application/json",
            HTTP_HOST=f"private-app.{WEBAPPS_DOMAIN}",
        )
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.content)
        self.assertEqual(data["errors"][0]["message"], "Invalid request body")

    def test_get_request_returns_405(self):
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        self.client.cookies[WEBAPP_SESSION_COOKIE] = session.session_key
        response = self.client.get(
            "/graphql/",
            HTTP_HOST=f"private-app.{WEBAPPS_DOMAIN}",
        )
        self.assertEqual(response.status_code, 405)

    def test_cross_origin_request_returns_403(self):
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        response = self._graphql_post(
            "private-app",
            "query { me { user { email } } }",
            session_key=session.session_key,
            extra_headers={"HTTP_ORIGIN": "https://evil.example.com"},
        )
        self.assertEqual(response.status_code, 403)
        data = json.loads(response.content)
        self.assertEqual(data["errors"][0]["message"], "Origin not allowed")

    def test_same_origin_request_succeeds(self):
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        response = self._graphql_post(
            "private-app",
            "query { me { user { email } } }",
            session_key=session.session_key,
            extra_headers={"HTTP_ORIGIN": f"http://private-app.{WEBAPPS_DOMAIN}"},
        )
        self.assertEqual(response.status_code, 200)

    def test_preview_session_key_host_origin_succeeds(self):
        # Preview URLs serve the webapp from a session-key subdomain rather
        # than the webapp's own subdomain — same-origin queries must still pass.
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        preview_host = f"{session.session_key}.{WEBAPPS_DOMAIN}"
        self.client.cookies[WEBAPP_SESSION_COOKIE] = session.session_key
        response = self.client.post(
            "/graphql/",
            data=json.dumps({"query": "query { me { user { email } } }"}),
            content_type="application/json",
            HTTP_HOST=preview_host,
            HTTP_ORIGIN=f"http://{preview_host}",
        )
        self.assertEqual(response.status_code, 200)

    def test_custom_domain_host_origin_succeeds(self):
        self.WEBAPP_PRIVATE.custom_domain = "my-custom-domain.example.com"
        self.WEBAPP_PRIVATE.save()
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        self.client.cookies[WEBAPP_SESSION_COOKIE] = session.session_key
        response = self.client.post(
            "/graphql/",
            data=json.dumps({"query": "query { me { user { email } } }"}),
            content_type="application/json",
            HTTP_HOST="my-custom-domain.example.com",
            HTTP_ORIGIN="http://my-custom-domain.example.com",
        )
        self.assertEqual(response.status_code, 200)

    def test_local_dev_origin_allowed_on_preview_host(self):
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        preview_host = f"{session.session_key}.{WEBAPPS_DOMAIN}"
        self.client.cookies[WEBAPP_SESSION_COOKIE] = session.session_key
        response = self.client.post(
            "/graphql/",
            data=json.dumps({"query": "query { me { user { email } } }"}),
            content_type="application/json",
            HTTP_HOST=preview_host,
            HTTP_ORIGIN="http://localhost:5173",
        )
        self.assertEqual(response.status_code, 200)

    def test_null_origin_allowed_on_preview_host(self):
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        preview_host = f"{session.session_key}.{WEBAPPS_DOMAIN}"
        self.client.cookies[WEBAPP_SESSION_COOKIE] = session.session_key
        response = self.client.post(
            "/graphql/",
            data=json.dumps({"query": "query { me { user { email } } }"}),
            content_type="application/json",
            HTTP_HOST=preview_host,
            HTTP_ORIGIN="null",
        )
        self.assertEqual(response.status_code, 200)

    def test_local_dev_origin_rejected_on_real_subdomain(self):
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        response = self._graphql_post(
            "private-app",
            "query { me { user { email } } }",
            session_key=session.session_key,
            extra_headers={"HTTP_ORIGIN": "http://localhost:5173"},
        )
        self.assertEqual(response.status_code, 403)
        data = json.loads(response.content)
        self.assertEqual(data["errors"][0]["message"], "Origin not allowed")

    def test_preflight_from_local_dev_origin_on_preview_host(self):
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        preview_host = f"{session.session_key}.{WEBAPPS_DOMAIN}"
        response = self.client.options(
            "/graphql/",
            HTTP_HOST=preview_host,
            HTTP_ORIGIN="http://localhost:5173",
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response["Access-Control-Allow-Origin"], "http://localhost:5173"
        )

    def test_preflight_from_local_dev_origin_on_real_subdomain_has_no_cors(self):
        response = self.client.options(
            "/graphql/",
            HTTP_HOST=f"private-app.{WEBAPPS_DOMAIN}",
            HTTP_ORIGIN="http://localhost:5173",
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
        )
        self.assertNotIn("Access-Control-Allow-Origin", response)

    def test_empty_allowed_operations_blocks_everything(self):
        webapp = Webapp.objects.create(
            name="No Ops App",
            slug="no-ops-app",
            subdomain="no-ops-app",
            url="http://example.com",
            workspace=self.WORKSPACE,
            created_by=self.USER,
            is_public=False,
            allowed_operations=[],
        )
        session = self._create_webapp_session(webapp, self.USER)
        response = self._graphql_post(
            "no-ops-app",
            "query { me { user { email } } }",
            session_key=session.session_key,
        )
        self.assertEqual(response.status_code, 403)
        data = json.loads(response.content)
        self.assertEqual(
            data["errors"][0]["message"],
            "Fields not allowed: Me.user, Query.me, User.email. Enable scope(s): USER_READ",
        )

    @patch("hexa.webapps.graphql_proxy.sentry_sdk")
    def test_denied_query_is_reported_to_sentry(self, mock_sentry):
        scope = mock_sentry.new_scope.return_value.__enter__.return_value
        webapp = self._create_scoped_webapp(
            "sentry-app", [Webapp.OperationScope.USER_READ]
        )
        session = self._create_webapp_session(webapp, self.USER)
        response = self._graphql_post(
            "sentry-app",
            f'query {{ workspace(slug: "{self.WORKSPACE.slug}") '
            "{ datasets { items { dataset { name } } } } }",
            session_key=session.session_key,
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            json.loads(response.content)["errors"][0]["message"],
            "Fields not allowed: Dataset.name, DatasetLink.dataset, "
            "DatasetLinkPage.items, Workspace.datasets. Enable scope(s): DATASETS_READ",
        )
        denied = [
            "Dataset.name",
            "DatasetLink.dataset",
            "DatasetLinkPage.items",
            "Workspace.datasets",
        ]
        scope.set_tag.assert_any_call("webapp_id", str(webapp.id))
        scope.set_tag.assert_any_call("workspace_slug", self.WORKSPACE.slug)
        scope.set_tag.assert_any_call("webapp_is_public", False)
        scope.set_tag.assert_any_call("denial_kind", "missing_scope")
        scope.set_context.assert_called_once_with(
            "webapp_graphql_denied",
            {
                "denied_fields": denied,
                "ungrantable_fields": [],
                "enabled_scopes": [Webapp.OperationScope.USER_READ],
                "missing_scopes": [Webapp.OperationScope.DATASETS_READ],
            },
        )
        self.assertEqual(
            scope.fingerprint, ["webapp-graphql-denied", str(webapp.id), *denied]
        )
        mock_sentry.capture_message.assert_called_once_with(
            f"Webapp GraphQL fields not allowed: {', '.join(denied)}",
            level="warning",
        )

    @patch("hexa.webapps.graphql_proxy.sentry_sdk")
    def test_ungrantable_fields_are_reported_apart(self, mock_sentry):
        scope = mock_sentry.new_scope.return_value.__enter__.return_value
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        response = self._graphql_post(
            "private-app",
            f'query {{ workspace(slug: "{self.WORKSPACE.slug}") '
            "{ connections { slug } datasets { totalItems } } }",
            session_key=session.session_key,
        )
        self.assertEqual(response.status_code, 403)
        scope.set_tag.assert_any_call("denial_kind", "not_grantable")
        [(_, context), _] = scope.set_context.call_args
        self.assertEqual(
            context["ungrantable_fields"], ["Connection.slug", "Workspace.connections"]
        )
        self.assertEqual(
            context["missing_scopes"], [Webapp.OperationScope.DATASETS_READ]
        )

    @patch("hexa.webapps.graphql_proxy.sentry_sdk")
    def test_repeated_denial_is_reported_once(self, mock_sentry):
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        for query in [
            "mutation { runPipeline(input: {}) { success } }",
            "mutation { runPipeline(input: {}) { success } }",
            "mutation { stopPipeline(input: {}) { success } }",
        ]:
            response = self._graphql_post(
                "private-app", query, session_key=session.session_key
            )
            self.assertEqual(response.status_code, 403)
        self.assertEqual(mock_sentry.capture_message.call_count, 2)

    @patch("hexa.webapps.graphql_proxy.sentry_sdk")
    def test_denial_on_preview_host_is_not_reported(self, mock_sentry):
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        preview_host = f"{session.session_key}.{WEBAPPS_DOMAIN}"
        self.client.cookies[WEBAPP_SESSION_COOKIE] = session.session_key
        response = self.client.post(
            "/graphql/",
            data=json.dumps(
                {"query": "mutation { runPipeline(input: {}) { success } }"}
            ),
            content_type="application/json",
            HTTP_HOST=preview_host,
        )
        self.assertEqual(response.status_code, 403)
        mock_sentry.capture_message.assert_not_called()

    @patch("hexa.webapps.graphql_proxy.sentry_sdk")
    def test_allowed_query_is_not_reported_to_sentry(self, mock_sentry):
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        response = self._graphql_post(
            "private-app",
            "query { me { user { email } } }",
            session_key=session.session_key,
        )
        self.assertEqual(response.status_code, 200)
        mock_sentry.capture_message.assert_not_called()

    @patch("hexa.webapps.graphql_proxy.track")
    def test_allowed_query_tracks_organization(self, mock_track):
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        response = self._graphql_post(
            "private-app",
            "query { me { user { email } } }",
            session_key=session.session_key,
        )
        self.assertEqual(response.status_code, 200)
        mock_track.assert_called_once()
        _, event_name, properties = mock_track.call_args.args
        self.assertEqual(event_name, "webapp_graphql_query")
        self.assertEqual(properties["status"], "allowed")
        self.assertEqual(properties["organization"], self.WORKSPACE.organization.name)

    @patch("hexa.webapps.graphql_proxy.track")
    def test_denied_query_tracks_organization(self, mock_track):
        session = self._create_webapp_session(self.WEBAPP_PRIVATE, self.USER)
        response = self._graphql_post(
            "private-app",
            "mutation { runPipeline(input: {}) { success } }",
            session_key=session.session_key,
        )
        self.assertEqual(response.status_code, 403)
        mock_track.assert_called_once()
        _, event_name, properties = mock_track.call_args.args
        self.assertEqual(event_name, "webapp_graphql_query")
        self.assertEqual(properties["status"], "denied")
        self.assertEqual(properties["organization"], self.WORKSPACE.organization.name)

    @patch("hexa.datasets.schema.types.generate_download_url")
    def test_dataset_files_listed_through_the_workspace(
        self, mock_generate_download_url
    ):
        """The query of a live web app that the field-level check broke."""
        mock_generate_download_url.return_value = "https://signed.example.com/data.csv"
        dataset = Dataset.objects.create_if_has_perm(
            principal=self.USER, workspace=self.WORKSPACE, name="Linked", description=""
        )
        version = DatasetVersion.objects.create_if_has_perm(
            principal=self.USER, dataset=dataset, name="v1", changelog=None
        )
        DatasetVersionFile.objects.create_if_has_perm(
            principal=self.USER,
            dataset_version=version,
            uri="data.csv",
            content_type="text/csv",
        )
        data = self._post_with_scopes(
            "workspace-datasets-app",
            [Webapp.OperationScope.USER_READ, Webapp.OperationScope.DATASETS_READ],
            f'query {{ workspace(slug: "{self.WORKSPACE.slug}") {{ datasets {{ items {{ '
            "dataset { name slug latestVersion { name createdAt files { items { "
            "filename contentType size rows downloadUrl } } } } } } } }",
        )
        [link] = data["workspace"]["datasets"]["items"]
        self.assertEqual(link["dataset"]["name"], "Linked")
        [file] = link["dataset"]["latestVersion"]["files"]["items"]
        self.assertEqual(file["filename"], "data.csv")
        self.assertEqual(file["downloadUrl"], "https://signed.example.com/data.csv")


@override_settings(WEBAPPS_DOMAIN=WEBAPPS_DOMAIN)
class UpdateWebappAllowedOperationsTest(GraphQLTestCase):
    UPDATE_MUTATION = """
        mutation updateWebapp($input: UpdateWebappInput!) {
            updateWebapp(input: $input) {
                success
                errors
                webapp {
                    id
                    allowedOperations
                }
            }
        }
    """

    WEBAPP_QUERY = """
        query webapp($workspaceSlug: String!, $slug: String!) {
            webapp(workspaceSlug: $workspaceSlug, slug: $slug) {
                id
                allowedOperations
            }
        }
    """

    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user(
            "ops@test.com",
            "password",
            is_superuser=True,
        )
        cls.WORKSPACE = create_workspace(
            name="Ops WS",
            description="Ops workspace",
        )
        WorkspaceMembership.objects.create(
            user=cls.USER,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.ADMIN,
        )
        cls.WEBAPP = Webapp.objects.create(
            name="Ops Webapp",
            slug="ops-webapp",
            subdomain="ops-webapp",
            url="http://example.com",
            workspace=cls.WORKSPACE,
            created_by=cls.USER,
        )

    def test_update_allowed_operations(self):
        self.client.force_login(self.USER)
        response = self.run_query(
            self.UPDATE_MUTATION,
            {
                "input": {
                    "id": str(self.WEBAPP.id),
                    "allowedOperations": ["PIPELINES_READ", "FILES_READ"],
                }
            },
        )
        self.assertEqual(
            response["data"]["updateWebapp"],
            {
                "success": True,
                "errors": [],
                "webapp": {
                    "id": str(self.WEBAPP.id),
                    "allowedOperations": ["PIPELINES_READ", "FILES_READ"],
                },
            },
        )

    def test_query_returns_allowed_operations(self):
        self.WEBAPP.allowed_operations = [
            Webapp.OperationScope.USER_READ,
            Webapp.OperationScope.FILES_WRITE,
        ]
        self.WEBAPP.save()

        self.client.force_login(self.USER)
        response = self.run_query(
            self.WEBAPP_QUERY,
            {
                "workspaceSlug": self.WORKSPACE.slug,
                "slug": self.WEBAPP.slug,
            },
        )
        self.assertEqual(
            response["data"]["webapp"]["allowedOperations"],
            ["USER_READ", "FILES_WRITE"],
        )

    def test_clear_allowed_operations(self):
        self.WEBAPP.allowed_operations = [Webapp.OperationScope.PIPELINES_READ]
        self.WEBAPP.save()

        self.client.force_login(self.USER)
        response = self.run_query(
            self.UPDATE_MUTATION,
            {
                "input": {
                    "id": str(self.WEBAPP.id),
                    "allowedOperations": [],
                }
            },
        )
        result = response["data"]["updateWebapp"]
        self.assertTrue(result["success"])
        self.assertEqual(result["webapp"]["allowedOperations"], [])

        self.WEBAPP.refresh_from_db()
        self.assertEqual(self.WEBAPP.allowed_operations, [])


@override_settings(
    WEBAPPS_DOMAIN=WEBAPPS_DOMAIN,
    ALLOWED_HOSTS=["*"],
)
class GraphQLProxyWorkspaceScopingTest(TestCase):
    """End-to-end test that a webapp embedded in workspace A cannot reach
    workspace B's data via the GraphQL proxy, even when the embedding user
    is a member of both workspaces.
    """

    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user(
            "multi@test.com", "password", is_superuser=True
        )
        cls.ORGANIZATION = Organization.objects.create(name="Proxy Scoping Org")
        cls.WORKSPACE_A = create_workspace(
            cls.USER, name="WS A", organization=cls.ORGANIZATION
        )
        cls.WORKSPACE_B = create_workspace(
            cls.USER, name="WS B", organization=cls.ORGANIZATION
        )
        cls.USER.is_superuser = False
        cls.USER.save()
        cls.WEBAPP_A = Webapp.objects.create(
            name="App A",
            slug="app-a",
            subdomain="app-a",
            url="http://example.com",
            workspace=cls.WORKSPACE_A,
            created_by=cls.USER,
            is_public=False,
            allowed_operations=[Webapp.OperationScope.PIPELINES_READ],
        )
        Pipeline.objects.create(workspace=cls.WORKSPACE_A, name="Pipeline A", code="pa")
        Pipeline.objects.create(workspace=cls.WORKSPACE_B, name="Pipeline B", code="pb")

    def _create_session(self, webapp, user):
        session = SessionStore()
        session.set_expiry(WEBAPP_SESSION_MAX_AGE)
        session["user_id"] = str(user.pk)
        session["webapp_id"] = str(webapp.pk)
        session.create()
        return session

    def _graphql_post(self, subdomain, query, session_key):
        self.client.cookies[WEBAPP_SESSION_COOKIE] = session_key
        return self.client.post(
            "/graphql/",
            data=json.dumps({"query": query}),
            content_type="application/json",
            HTTP_HOST=f"{subdomain}.{WEBAPPS_DOMAIN}",
        )

    def test_proxy_query_against_own_workspace_returns_data(self):
        session = self._create_session(self.WEBAPP_A, self.USER)
        response = self._graphql_post(
            "app-a",
            f'query {{ pipelines(workspaceSlug: "{self.WORKSPACE_A.slug}") {{ items {{ code }} }} }}',
            session.session_key,
        )
        self.assertEqual(response.status_code, 200)
        codes = {
            p["code"]
            for p in json.loads(response.content)["data"]["pipelines"]["items"]
        }
        self.assertEqual(codes, {"pa"})

    def test_proxy_query_against_other_workspace_is_empty(self):
        session = self._create_session(self.WEBAPP_A, self.USER)
        response = self._graphql_post(
            "app-a",
            f'query {{ pipelines(workspaceSlug: "{self.WORKSPACE_B.slug}") {{ items {{ code }} }} }}',
            session.session_key,
        )
        self.assertEqual(response.status_code, 200)
        items = json.loads(response.content)["data"]["pipelines"]["items"]
        self.assertEqual(items, [])

    def test_saved_query_of_other_workspace_is_out_of_reach(self):
        """`executeSavedQuery` takes a slug and no workspace, so nothing in the
        request says which workspace to look in. What keeps a web app to its own
        is `filter_for_user`, which confines a PrivateWebappUser to the workspace its
        session was issued for. That holds for public queries too, which anyone
        may run from their permalink: whether web apps may is HEXA-1847's call.
        """
        webapp = Webapp.objects.create(
            name="Db App A",
            slug="db-app-a",
            subdomain="db-app-a",
            url="http://example.com",
            workspace=self.WORKSPACE_A,
            created_by=self.USER,
            is_public=False,
            allowed_operations=[Webapp.OperationScope.DATABASE_READ],
        )
        session = self._create_session(webapp, self.USER)

        for visibility in [
            SavedQueryVisibility.WORKSPACE,
            SavedQueryVisibility.PUBLIC,
        ]:
            with self.subTest(visibility=visibility):
                saved_query = SavedQuery.objects.create(
                    workspace=self.WORKSPACE_B,
                    created_by=self.USER,
                    name=f"B only, {visibility}",
                    content="SELECT 1",
                    visibility=visibility,
                )

                response = self._graphql_post(
                    "db-app-a",
                    f'query {{ executeSavedQuery(input: {{ slug: "{saved_query.slug}" }}) '
                    f"{{ success errors }} }}",
                    session.session_key,
                )

                self.assertEqual(response.status_code, 200)
                result = json.loads(response.content)["data"]["executeSavedQuery"]
                self.assertEqual(["SAVED_QUERY_NOT_FOUND"], result["errors"])
                self.assertEqual(0, QueryLog.objects.count())

    def _create_scoped_webapp_a(self, slug, scopes):
        return Webapp.objects.create(
            name=slug,
            slug=slug,
            subdomain=slug,
            url="http://example.com",
            workspace=self.WORKSPACE_A,
            created_by=self.USER,
            is_public=False,
            allowed_operations=scopes,
        )

    def _create_pipeline_b_version(self):
        return PipelineVersion.objects.create(
            pipeline=Pipeline.objects.get(code="pb"),
            version_number=1,
            zipfile=b"some_bytes",
        )

    def test_cannot_stop_a_run_of_other_workspace(self):
        """The user may stop runs in workspace B, but the web app is confined to A."""
        version = self._create_pipeline_b_version()
        run = PipelineRun.objects.create(
            user=self.USER,
            pipeline=version.pipeline,
            pipeline_version=version,
            run_id="run-b",
            trigger_mode=PipelineRunTrigger.MANUAL,
            execution_date=timezone.now(),
            state=PipelineRunState.RUNNING,
        )
        webapp = self._create_scoped_webapp_a(
            "run-app-a", [Webapp.OperationScope.PIPELINES_RUN]
        )
        session = self._create_session(webapp, self.USER)

        response = self._graphql_post(
            "run-app-a",
            f'mutation {{ stopPipeline(input: {{runId: "{run.id}"}}) {{ success errors }} }}',
            session.session_key,
        )

        self.assertEqual(
            json.loads(response.content)["data"]["stopPipeline"],
            {"success": False, "errors": ["PIPELINE_NOT_FOUND"]},
        )
        run.refresh_from_db()
        self.assertEqual(run.state, PipelineRunState.RUNNING)

    def test_cannot_read_a_pipeline_version_of_other_workspace(self):
        version = self._create_pipeline_b_version()
        session = self._create_session(self.WEBAPP_A, self.USER)

        response = self._graphql_post(
            "app-a",
            f'query {{ pipelineVersion(id: "{version.id}") {{ versionNumber }} }}',
            session.session_key,
        )

        self.assertIsNone(json.loads(response.content)["data"]["pipelineVersion"])

    def test_non_proxy_graphql_unaffected(self):
        """Hitting the main /graphql/ endpoint (no webapp subdomain) with
        the same user should not be wrapped in PrivateWebappUser. The user keeps
        full visibility across their workspaces.
        """
        self.client.force_login(self.USER)
        response = self.client.post(
            "/graphql/",
            data=json.dumps(
                {
                    "query": f'query {{ pipelines(workspaceSlug: "{self.WORKSPACE_B.slug}") {{ items {{ code }} }} }}'
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        codes = {
            p["code"]
            for p in json.loads(response.content)["data"]["pipelines"]["items"]
        }
        self.assertEqual(codes, {"pb"})


@override_settings(
    WEBAPPS_DOMAIN=WEBAPPS_DOMAIN,
    ALLOWED_HOSTS=["*"],
)
class PublicWebappGraphQLProxyTest(TestCase):
    """Public web apps reach the proxy as an anonymous visitor, so nothing comes back
    until a resource is marked as public.
    """

    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user("public-proxy@test.com", "password")
        cls.WORKSPACE = create_workspace(name="Public Proxy WS")
        WorkspaceMembership.objects.create(
            user=cls.USER,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.ADMIN,
        )
        cls.WEBAPP = Webapp.objects.create(
            name="Public App",
            slug="public-app",
            subdomain="public-app",
            workspace=cls.WORKSPACE,
            created_by=cls.USER,
            is_public=True,
            allowed_operations=[Webapp.OperationScope.USER_READ],
        )
        cls.PIPELINE = Pipeline.objects.create(
            workspace=cls.WORKSPACE, name="Pipeline", code="pipeline"
        )
        PipelineVersion.objects.create(
            pipeline=cls.PIPELINE,
            version_number=1,
            description="v1",
            zipfile=b"some_bytes",
        )
        cls.DATASET = Dataset.objects.create(
            workspace=cls.WORKSPACE,
            created_by=cls.USER,
            name="Dataset",
            slug="dataset",
        )
        DatasetLink.objects.create(
            dataset=cls.DATASET, workspace=cls.WORKSPACE, created_by=cls.USER
        )
        cls.SAVED_QUERY = SavedQuery.objects.create(
            workspace=cls.WORKSPACE,
            created_by=cls.USER,
            name="Probe",
            content="SELECT 1 AS probe",
            visibility=SavedQueryVisibility.WORKSPACE,
        )

    def setUp(self):
        cache.clear()

    def _graphql_post(self, query, extra_headers=None):
        return self.client.post(
            "/graphql/",
            data=json.dumps({"query": query}),
            content_type="application/json",
            HTTP_HOST=f"public-app.{WEBAPPS_DOMAIN}",
            **(extra_headers or {}),
        )

    def test_query_runs_without_a_session(self):
        response = self._graphql_post(
            f'query {{ pipeline(id: "{self.PIPELINE.id}") {{ id }} '
            f'dataset(id: "{self.DATASET.id}") {{ id }} }}'
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data["data"], {"pipeline": None, "dataset": None})

    def test_member_session_is_ignored(self):
        session = SessionStore()
        session["user_id"] = str(self.USER.pk)
        session["webapp_id"] = str(self.WEBAPP.pk)
        session.create()
        self.client.cookies[WEBAPP_SESSION_COOKIE] = session.session_key
        self.client.force_login(self.USER)
        response = self._graphql_post(
            f'query {{ pipeline(id: "{self.PIPELINE.id}") {{ id }} }}'
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(json.loads(response.content)["data"]["pipeline"])

    def test_owner_scopes_are_ignored(self):
        response = self._graphql_post("query { me { user { email } } }")
        self.assertEqual(response.status_code, 403)
        message = json.loads(response.content)["errors"][0]["message"]
        self.assertIn("Query.me", message)
        self.assertNotIn("Enable scope", message)

    def test_login_only_dataset_fields_are_refused(self):
        for query, field in [
            ("datasets { items { id } }", "Query.datasets"),
            (
                f'datasetVersion(id: "{self.DATASET.id}") {{ id }}',
                "Query.datasetVersion",
            ),
            (f'datasetLink(id: "{self.DATASET.id}") {{ id }}', "Query.datasetLink"),
            (
                f'datasetLinkBySlug(workspaceSlug: "{self.WORKSPACE.slug}", '
                'datasetSlug: "dataset") { id }',
                "Query.datasetLinkBySlug",
            ),
        ]:
            with self.subTest(field=field):
                response = self._graphql_post(f"query {{ {query} }}")
                self.assertEqual(response.status_code, 403)
                self.assertIn(
                    field, json.loads(response.content)["errors"][0]["message"]
                )

    def test_users_are_not_exposed(self):
        response = self._graphql_post(
            f'query {{ dataset(id: "{self.DATASET.id}") {{ createdBy {{ email }} }} }}'
        )
        self.assertEqual(response.status_code, 403)
        self.assertIn(
            "User.email", json.loads(response.content)["errors"][0]["message"]
        )

    def test_cannot_run_a_non_public_pipeline(self):
        response = self._graphql_post(
            f'mutation {{ runPipeline(input: {{id: "{self.PIPELINE.id}", config: {{}}}}) '
            "{ success errors } }"
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertIsNone(data["data"])
        self.assertEqual(data["errors"][0]["extensions"]["code"], "UNAUTHENTICATED")
        self.assertFalse(PipelineRun.objects.filter(pipeline=self.PIPELINE).exists())

    def _execute_saved_query(self, slug):
        # The workspace has no provisioned database: what is under test is which
        # queries the visitor reaches and how the run is logged.
        with patch(
            "hexa.data_studio.query_runner.execute_database_query",
            return_value={
                "columns": ["probe"],
                "rows": [{"probe": 1}],
                "row_count": 1,
                "truncated": False,
                "duration_ms": 1,
                "first_row": {"probe": 1},
                "last_row": {"probe": 1},
            },
        ):
            response = self._graphql_post(
                f'query {{ executeSavedQuery(input: {{ slug: "{slug}" }}) '
                "{ success errors errorMessage rows } }"
            )
        self.assertEqual(response.status_code, 200)
        return json.loads(response.content)["data"]["executeSavedQuery"]

    def test_executes_a_public_saved_query(self):
        saved_query = SavedQuery.objects.create(
            workspace=self.WORKSPACE,
            created_by=self.USER,
            name="Public probe",
            content="SELECT 1 AS probe",
            visibility=SavedQueryVisibility.PUBLIC,
        )
        result = self._execute_saved_query(saved_query.slug)
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "errorMessage": None,
                "rows": [{"probe": 1}],
            },
            result,
        )
        log = QueryLog.objects.get()
        self.assertEqual(QueryLog.Origin.WEBAPP, log.origin)
        self.assertEqual(saved_query, log.saved_query)
        self.assertIsNone(log.user)

    def test_cannot_execute_a_workspace_saved_query(self):
        result = self._execute_saved_query(self.SAVED_QUERY.slug)
        self.assertEqual(["SAVED_QUERY_NOT_FOUND"], result["errors"])
        self.assertFalse(QueryLog.objects.exists())

    def test_cannot_execute_a_public_saved_query_of_another_workspace(self):
        other = SavedQuery.objects.create(
            workspace=create_workspace(
                name="Elsewhere", slug="elsewhere", db_name="elsewhere"
            ),
            created_by=self.USER,
            name="Elsewhere",
            content="SELECT 1 AS probe",
            visibility=SavedQueryVisibility.PUBLIC,
        )
        result = self._execute_saved_query(other.slug)
        self.assertEqual(["SAVED_QUERY_NOT_FOUND"], result["errors"])
        self.assertFalse(QueryLog.objects.exists())

    def test_cannot_execute_a_public_saved_query_of_an_archived_workspace(self):
        saved_query = SavedQuery.objects.create(
            workspace=self.WORKSPACE,
            created_by=self.USER,
            name="Archived",
            content="SELECT 1 AS probe",
            visibility=SavedQueryVisibility.PUBLIC,
        )
        self.WORKSPACE.archived = True
        self.WORKSPACE.save()
        result = self._execute_saved_query(saved_query.slug)
        self.assertEqual(["SAVED_QUERY_NOT_FOUND"], result["errors"])

    def _enable_public_files(self):
        self.WORKSPACE.slug = "public-proxy-ws"
        self.WORKSPACE.bucket_name = "public-proxy-bucket"
        self.WORKSPACE.public_files_enabled = True
        self.WORKSPACE.save()
        storage = DummyStorageClient()
        storage.create_bucket(self.WORKSPACE.bucket_name)
        for key in ["public/maps/tiles 1.pmtiles", "public/.secret", "private.csv"]:
            storage.save_object(self.WORKSPACE.bucket_name, key, io.BytesIO(b"content"))
        storage.create_bucket_folder(self.WORKSPACE.bucket_name, "public/maps")
        patcher = patch("hexa.files.public.storage", storage)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _prepare_download(self, object_key, workspace_slug=None):
        response = self._graphql_post(
            "mutation { prepareObjectDownload(input: {"
            f'workspaceSlug: "{workspace_slug or self.WORKSPACE.slug}", '
            f'objectKey: "{object_key}"'
            "}) { success errors downloadUrl } }"
        )
        self.assertEqual(response.status_code, 200)
        return json.loads(response.content)["data"]["prepareObjectDownload"]

    @override_settings(PUBLIC_FILES_ENABLED=True)
    def test_downloads_a_file_of_the_public_folder(self):
        self._enable_public_files()
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "downloadUrl": f"{settings.BASE_URL}/files/{self.WORKSPACE.slug}"
                "/public/maps/tiles%201.pmtiles",
            },
            self._prepare_download("public/maps/tiles 1.pmtiles"),
        )

    @override_settings(PUBLIC_FILES_ENABLED=True)
    def test_cannot_download_what_the_public_folder_does_not_serve(self):
        self._enable_public_files()
        for object_key in [
            "private.csv",
            "public/../private.csv",
            "public/.secret",
            "public/maps",
            "public/missing.csv",
        ]:
            with self.subTest(object_key=object_key):
                self.assertEqual(
                    {"success": False, "errors": ["NOT_FOUND"], "downloadUrl": None},
                    self._prepare_download(object_key),
                )

    @override_settings(PUBLIC_FILES_ENABLED=True)
    def test_cannot_download_a_public_file_of_another_workspace(self):
        self._enable_public_files()
        create_workspace(
            name="Elsewhere",
            slug="elsewhere",
            db_name="elsewhere",
            bucket_name=self.WORKSPACE.bucket_name,
            public_files_enabled=True,
        )
        result = self._prepare_download("public/maps/tiles 1.pmtiles", "elsewhere")
        self.assertEqual(["NOT_FOUND"], result["errors"])

    def test_cannot_download_a_public_file_while_public_files_are_off(self):
        self._enable_public_files()
        for instance_enabled, workspace_enabled, archived in [
            (False, True, False),
            (True, False, False),
            (True, True, True),
        ]:
            with self.subTest(
                instance_enabled=instance_enabled,
                workspace_enabled=workspace_enabled,
                archived=archived,
            ):
                self.WORKSPACE.public_files_enabled = workspace_enabled
                self.WORKSPACE.archived = archived
                self.WORKSPACE.save()
                with override_settings(PUBLIC_FILES_ENABLED=instance_enabled):
                    result = self._prepare_download("public/maps/tiles 1.pmtiles")
                self.assertEqual(["NOT_FOUND"], result["errors"])

    def test_origin_is_checked(self):
        response = self._graphql_post(
            f'query {{ pipeline(id: "{self.PIPELINE.id}") {{ id }} }}',
            extra_headers={"HTTP_ORIGIN": "https://evil.example.com"},
        )
        self.assertEqual(response.status_code, 403)
