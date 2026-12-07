from hexa.core.test import GraphQLTestCase
from hexa.pipeline_templates.models import PipelineTemplate, PipelineTemplateVersion
from hexa.pipelines.models import (
    Pipeline,
    PipelineVersion,
)
from hexa.user_management.models import Organization, User
from hexa.workspaces.models import WorkspaceMembership, WorkspaceMembershipRole
from hexa.workspaces.tests.testutils import create_workspace


class PipelineTemplatesTest(GraphQLTestCase):
    USER_ROOT = None
    PIPELINE1 = None
    PIPELINE2 = None
    PIPELINE3 = None
    PIPELINE_VERSION1 = None
    PIPELINE_VERSION2 = None

    @classmethod
    def setUpTestData(cls):
        cls.USER_ROOT = User.objects.create_user(
            "root@bluesquarehub.com",
            "standardpassword",
            is_superuser=True,
        )
        cls.ORGANIZATION = Organization.objects.create(name="Templates Schema Org")
        cls.WS1 = create_workspace(
            cls.USER_ROOT,
            name="WS1",
            description="Workspace 1",
            organization=cls.ORGANIZATION,
        )
        cls.WS2 = create_workspace(
            cls.USER_ROOT,
            name="WS2",
            description="Workspace 2",
            organization=cls.ORGANIZATION,
        )
        cls.PIPELINE1 = Pipeline.objects.create(
            name="Test Pipeline", code="Test Pipeline", workspace=cls.WS1
        )
        cls.PIPELINE_VERSION1 = PipelineVersion.objects.create(
            pipeline=cls.PIPELINE1,
            version_number=1,
            description="Initial version",
            parameters=[{"code": "param_1", "default": 23}],
            config={"param_1": 1},
            zipfile=str.encode("some_bytes"),
        )
        cls.PIPELINE_VERSION2 = PipelineVersion.objects.create(
            pipeline=cls.PIPELINE1,
            version_number=2,
            description="Second version",
        )
        cls.PIPELINE2 = Pipeline.objects.create(
            name="Pipeline 2", code="pipeline-2", workspace=cls.WS1
        )
        cls.PIPELINE3 = Pipeline.objects.create(
            name="Pipeline 3", code="pipeline-3", workspace=cls.WS1
        )

    def create_template_version(self, pipeline_version_id, expected_versions):
        r = self.run_query(
            """
                mutation createPipelineTemplateVersion($input: CreatePipelineTemplateVersionInput!) {
                    createPipelineTemplateVersion(input: $input) {
                        success errors pipelineTemplate {name code versions(page:1, perPage:10) { items { versionNumber }}}
                    }
                }
            """,
            {
                "input": {
                    "name": "Template1",
                    "code": "template_code",
                    "description": "A test template",
                    "config": "{}",
                    "workspaceSlug": self.WS1.slug,
                    "pipelineId": str(self.PIPELINE1.id),
                    "pipelineVersionId": str(pipeline_version_id),
                }
            },
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "pipelineTemplate": {
                    "name": "Template1",
                    "code": "template_code",
                    "versions": {"items": expected_versions},
                },
            },
            r["data"]["createPipelineTemplateVersion"],
        )

    def test_create_template_version(self):
        self.client.force_login(self.USER_ROOT)
        self.create_template_version(self.PIPELINE_VERSION1.id, [{"versionNumber": 1}])
        self.create_template_version(
            self.PIPELINE_VERSION2.id, [{"versionNumber": 2}, {"versionNumber": 1}]
        )

    def run_create_template_version(self, workspace, pipeline, pipeline_version):
        return self.run_query(
            """
                mutation createPipelineTemplateVersion($input: CreatePipelineTemplateVersionInput!) {
                    createPipelineTemplateVersion(input: $input) { success errors }
                }
            """,
            {
                "input": {
                    "name": "Stolen template",
                    "code": "stolen_template",
                    "workspaceSlug": workspace.slug,
                    "pipelineId": str(pipeline.id),
                    "pipelineVersionId": str(pipeline_version.id),
                }
            },
        )["data"]["createPipelineTemplateVersion"]

    def test_create_template_version_from_another_workspace_pipeline_is_denied(self):
        """Being an editor of the target workspace doesn't grant access to a pipeline seen as viewer elsewhere."""
        user = User.objects.create_user("viewer@bluesquarehub.com", "standardpassword")
        WorkspaceMembership.objects.create(
            workspace=self.WS1, user=user, role=WorkspaceMembershipRole.VIEWER
        )
        WorkspaceMembership.objects.create(
            workspace=self.WS2, user=user, role=WorkspaceMembershipRole.EDITOR
        )
        self.client.force_login(user)

        result = self.run_create_template_version(
            self.WS2, self.PIPELINE1, self.PIPELINE_VERSION1
        )

        self.assertEqual({"success": False, "errors": ["PIPELINE_NOT_FOUND"]}, result)
        self.assertFalse(
            PipelineTemplate.all_objects.filter(code="stolen_template").exists()
        )

    def test_create_pipeline_from_template_version(self):
        self.client.force_login(self.USER_ROOT)
        self.create_template_version(self.PIPELINE_VERSION1.id, [{"versionNumber": 1}])
        r = self.run_query(
            """
                mutation createPipelineFromTemplateVersion($input: CreatePipelineFromTemplateVersionInput!) {
                    createPipelineFromTemplateVersion(input: $input) {
                        success errors pipeline {name code currentVersion {zipfile parameters {code default} config}}
                    }
                }
            """,
            {
                "input": {
                    "workspaceSlug": self.WS2.slug,
                    "pipelineTemplateVersionId": str(
                        self.PIPELINE_VERSION1.template_version.id
                    ),
                }
            },
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "pipeline": {
                    "name": self.PIPELINE1.name,
                    "code": "test-pipeline",
                    "currentVersion": {
                        "zipfile": "c29tZV9ieXRlcw==",
                        "parameters": [{"code": "param_1", "default": 23}],
                        "config": {},
                    },
                },
            },
            r["data"]["createPipelineFromTemplateVersion"],
        )

        r = self.run_query(
            """
                mutation createPipelineFromTemplateVersion($input: CreatePipelineFromTemplateVersionInput!) {
                    createPipelineFromTemplateVersion(input: $input) {
                        success errors pipeline {name code currentVersion {zipfile parameters {code default} config}}
                    }
                }
            """,
            {
                "input": {
                    "workspaceSlug": self.WS2.slug,
                    "pipelineTemplateVersionId": str(
                        self.PIPELINE_VERSION1.template_version.id
                    ),
                }
            },
        )
        self.assertIn(
            "test-pipeline-",
            r["data"]["createPipelineFromTemplateVersion"]["pipeline"]["code"],
        )

    def test_get_pipeline_templates(self):
        self.client.force_login(self.USER_ROOT)
        PipelineTemplate.objects.create(
            name="Template 1",
            code="Code 1",
            source_pipeline=self.PIPELINE1,
            workspace=self.WS1,
        )
        PipelineTemplate.objects.create(
            name="Template 2",
            code="Code 2",
            source_pipeline=self.PIPELINE2,
            workspace=self.WS1,
        )
        r = self.run_query(
            """
            query {
                pipelineTemplates(page: 1, perPage: 1) {
                    pageNumber
                    totalPages
                    totalItems
                    items {
                        name
                        code
                    }
                }
            }
            """
        )
        self.assertEqual(
            {
                "pageNumber": 1,
                "totalPages": 2,
                "totalItems": 2,
                "items": [{"code": "Code 1", "name": "Template 1"}],
            },
            r["data"]["pipelineTemplates"],
        )

    def test_searching_pipeline_templates(self):
        self.client.force_login(self.USER_ROOT)
        PipelineTemplate.objects.create(
            name="Template 1",
            code="Code 1",
            source_pipeline=self.PIPELINE1,
            workspace=self.WS1,
        )
        PipelineTemplate.objects.create(
            name="Template 2",
            code="Code 2",
            source_pipeline=self.PIPELINE2,
            workspace=self.WS1,
        )
        PipelineTemplate.objects.create(
            name="Template 22",
            code="Code 22",
            source_pipeline=self.PIPELINE3,
            workspace=self.WS1,
        )
        r = self.run_query(
            """
            query {
                pipelineTemplates(page: 1, perPage: 1, search: "Template 3") {
                    pageNumber
                    totalPages
                    totalItems
                    items {
                        name
                        code
                    }
                }
            }
            """
        )
        self.assertEqual(
            {
                "pageNumber": 1,
                "totalPages": 1,
                "totalItems": 0,
                "items": [],
            },
            r["data"]["pipelineTemplates"],
        )
        r = self.run_query(
            """
            query {
                pipelineTemplates(page: 1, perPage: 2, search: "Template 2") {
                    pageNumber
                    totalPages
                    totalItems
                    items {
                        name
                        code
                    }
                }
            }
            """
        )
        self.assertEqual(
            {
                "pageNumber": 1,
                "totalPages": 1,
                "totalItems": 2,
                "items": [
                    {"code": "Code 2", "name": "Template 2"},
                    {"code": "Code 22", "name": "Template 22"},
                ],
            },
            r["data"]["pipelineTemplates"],
        )

    def test_delete_pipeline_template(self):
        self.client.force_login(self.USER_ROOT)

        pipeline_template = PipelineTemplate.objects.create(
            name="Template to Delete",
            code="template_to_delete",
            source_pipeline=self.PIPELINE1,
            workspace=self.WS1,
        )
        PipelineTemplateVersion.objects.create(
            template=pipeline_template,
            version_number=1,
            source_pipeline_version=self.PIPELINE_VERSION1,
        )

        response = self.run_query(
            """
            mutation deletePipelineTemplate($input: DeletePipelineTemplateInput!) {
                deletePipelineTemplate(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "id": str(pipeline_template.id),
                }
            },
        )

        self.assertEqual(response["data"]["deletePipelineTemplate"]["success"], True)
        self.assertEqual(response["data"]["deletePipelineTemplate"]["errors"], [])

        self.PIPELINE1.refresh_from_db()
        self.assertTrue(self.PIPELINE1.template.is_deleted)
        self.assertFalse(
            PipelineTemplate.objects.filter(id=pipeline_template.id).exists()
        )

    def test_update_pipeline_template_with_tags(self):
        self.client.force_login(self.USER_ROOT)

        pipeline_template = PipelineTemplate.objects.create(
            name="Template with Tags",
            code="template_with_tags",
            source_pipeline=self.PIPELINE1,
            workspace=self.WS1,
        )

        response = self.run_query(
            """
            mutation updatePipelineTemplate($input: UpdateTemplateInput!) {
                updatePipelineTemplate(input: $input) {
                    success
                    errors
                    template {
                        id
                        name
                        tags {
                            id
                            name
                        }
                    }
                }
            }
            """,
            {
                "input": {
                    "id": str(pipeline_template.id),
                    "tags": ["new-tag", "another-tag"],
                }
            },
        )

        self.assertEqual(response["data"]["updatePipelineTemplate"]["success"], True)
        self.assertEqual(response["data"]["updatePipelineTemplate"]["errors"], [])

        template_data = response["data"]["updatePipelineTemplate"]["template"]
        self.assertEqual(len(template_data["tags"]), 2)
        tag_names = {tag["name"] for tag in template_data["tags"]}
        self.assertEqual(tag_names, {"new-tag", "another-tag"})

        pipeline_template.refresh_from_db()
        self.assertEqual(pipeline_template.tags.count(), 2)

    def test_update_pipeline_template_with_invalid_tags(self):
        self.client.force_login(self.USER_ROOT)

        pipeline_template = PipelineTemplate.objects.create(
            name="Template for Invalid Tags Test",
            code="template_invalid_tags",
            source_pipeline=self.PIPELINE1,
            workspace=self.WS1,
        )

        response = self.run_query(
            """
            mutation updatePipelineTemplate($input: UpdateTemplateInput!) {
                updatePipelineTemplate(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "id": str(pipeline_template.id),
                    "tags": ["valid-tag", ""],
                }
            },
        )

        self.assertEqual(response["data"]["updatePipelineTemplate"]["success"], False)
        self.assertEqual(
            response["data"]["updatePipelineTemplate"]["errors"], ["INVALID_CONFIG"]
        )

    def test_search_pipeline_templates_by_tags_and_functional_type(self):
        from hexa.pipelines.models import PipelineFunctionalType
        from hexa.tags.models import Tag

        self.client.force_login(self.USER_ROOT)

        tag1 = Tag.objects.create(name="data-ingestion")
        tag2 = Tag.objects.create(name="analytics")
        tag3 = Tag.objects.create(name="reporting")

        template1 = PipelineTemplate.objects.create(
            name="ETL Template",
            code="etl-template",
            source_pipeline=self.PIPELINE1,
            workspace=self.WS1,
            functional_type=PipelineFunctionalType.EXTRACTION,
        )
        template1.tags.add(tag1)

        template2 = PipelineTemplate.objects.create(
            name="Analytics Template",
            code="analytics-template",
            source_pipeline=self.PIPELINE2,
            workspace=self.WS1,
            functional_type=PipelineFunctionalType.COMPUTATION,
        )
        template2.tags.add(tag2)

        template3 = PipelineTemplate.objects.create(
            name="Report Generator",
            code="report-generator",
            source_pipeline=self.PIPELINE3,
            workspace=self.WS1,
            functional_type=PipelineFunctionalType.TRANSFORMATION,
        )
        template3.tags.add(tag3)

        response = self.run_query(
            """
            query {
                pipelineTemplates(page: 1, perPage: 10, search: "ingestion") {
                    totalItems
                    items {
                        name
                        code
                    }
                }
            }
            """
        )
        self.assertEqual(response["data"]["pipelineTemplates"]["totalItems"], 1)
        self.assertEqual(
            response["data"]["pipelineTemplates"]["items"][0]["code"], "etl-template"
        )

        response = self.run_query(
            """
            query {
                pipelineTemplates(page: 1, perPage: 10, search: "EXTRACTION") {
                    totalItems
                    items {
                        name
                        code
                    }
                }
            }
            """
        )
        self.assertEqual(response["data"]["pipelineTemplates"]["totalItems"], 1)
        self.assertEqual(
            response["data"]["pipelineTemplates"]["items"][0]["code"], "etl-template"
        )

        response = self.run_query(
            """
            query {
                pipelineTemplates(page: 1, perPage: 10, search: "analytics") {
                    totalItems
                    items {
                        name
                        code
                    }
                }
            }
            """
        )
        self.assertEqual(response["data"]["pipelineTemplates"]["totalItems"], 1)
        self.assertEqual(
            response["data"]["pipelineTemplates"]["items"][0]["code"],
            "analytics-template",
        )

        response = self.run_query(
            """
            query {
                pipelineTemplates(page: 1, perPage: 10, search: "transformation") {
                    totalItems
                    items {
                        name
                        code
                    }
                }
            }
            """
        )
        self.assertEqual(response["data"]["pipelineTemplates"]["totalItems"], 1)
        self.assertEqual(
            response["data"]["pipelineTemplates"]["items"][0]["code"],
            "report-generator",
        )

    def test_templates_are_organization_wide_not_workspace_specific(self):
        """Test that pipeline templates are visible across all workspaces in an organization."""
        self.client.force_login(self.USER_ROOT)

        org = Organization.objects.create(name="Test Org")

        ws_org_1 = create_workspace(
            self.USER_ROOT,
            name="Org WS 1",
            description="First workspace in org",
            organization=org,
        )
        ws_org_2 = create_workspace(
            self.USER_ROOT,
            name="Org WS 2",
            description="Second workspace in org",
            organization=org,
        )

        pipeline_in_ws1 = Pipeline.objects.create(
            name="Pipeline in WS1", code="pipeline-ws1", workspace=ws_org_1
        )
        pipeline_in_ws2 = Pipeline.objects.create(
            name="Pipeline in WS2", code="pipeline-ws2", workspace=ws_org_2
        )

        PipelineTemplate.objects.create(
            name="Template from WS1",
            code="template-ws1",
            source_pipeline=pipeline_in_ws1,
            workspace=ws_org_1,
        )
        PipelineTemplate.objects.create(
            name="Template from WS2",
            code="template-ws2",
            source_pipeline=pipeline_in_ws2,
            workspace=ws_org_2,
        )

        response = self.run_query(
            """
            query pipelineTemplates($workspaceSlug: String) {
                pipelineTemplates(page: 1, perPage: 10, workspaceSlug: $workspaceSlug) {
                    totalItems
                    items {
                        name
                        code
                    }
                }
            }
            """
        )

        self.assertEqual(response["data"]["pipelineTemplates"]["totalItems"], 2)
        template_codes = {
            item["code"] for item in response["data"]["pipelineTemplates"]["items"]
        }
        self.assertEqual(template_codes, {"template-ws1", "template-ws2"})

        response = self.run_query(
            """
            query pipelineTemplates($workspaceSlug: String) {
                pipelineTemplates(page: 1, perPage: 10, workspaceSlug: $workspaceSlug) {
                    totalItems
                    items {
                        name
                        code
                    }
                }
            }
            """
        )

        self.assertEqual(response["data"]["pipelineTemplates"]["totalItems"], 2)
        template_codes = {
            item["code"] for item in response["data"]["pipelineTemplates"]["items"]
        }
        self.assertEqual(template_codes, {"template-ws1", "template-ws2"})

    def _publish_template(self):
        template = PipelineTemplate.objects.create(
            name="Shared template",
            code="shared-template",
            source_pipeline=self.PIPELINE1,
            workspace=self.WS1,
        )
        PipelineTemplateVersion.objects.create(
            template=template,
            version_number=1,
            source_pipeline_version=self.PIPELINE_VERSION1,
        )
        return template

    def test_template_does_not_expose_its_workspace_or_pipeline_to_outsiders(self):
        self._publish_template()
        outsider = User.objects.create_user("outsider@bluesquarehub.com", "password")
        self.client.force_login(outsider)

        r = self.run_query(
            """
            query {
                templateByCode(code: "shared-template") {
                    code
                    workspace { slug bucket { name } connections { id } }
                    sourcePipeline { id webhookUrl runs { totalItems } }
                    currentVersion { sourcePipelineVersion { versionNumber zipfile config } }
                }
                pipelineTemplates(page: 1, perPage: 10) {
                    items { workspace { slug } sourcePipeline { id } }
                }
            }
            """
        )

        self.assertNotIn("errors", r)
        template = r["data"]["templateByCode"]
        self.assertEqual(template["code"], "shared-template")
        self.assertIsNone(template["workspace"])
        self.assertIsNone(template["sourcePipeline"])
        # The published code stays readable: it is what a template shares.
        published = template["currentVersion"]["sourcePipelineVersion"]
        self.assertEqual(published["versionNumber"], 1)
        self.assertIsNone(published["config"])
        self.assertEqual(
            r["data"]["pipelineTemplates"]["items"],
            [{"workspace": None, "sourcePipeline": None}],
        )

    def test_template_version_does_not_expose_its_pipeline_to_outsiders(self):
        self._publish_template()
        outsider = User.objects.create_user("outsider@bluesquarehub.com", "password")
        self.client.force_login(outsider)

        r = self.run_query(
            """
            query {
                templateByCode(code: "shared-template") {
                    currentVersion {
                        sourcePipelineVersion {
                            pipeline { id workspace { slug bucket { name } } }
                        }
                    }
                }
            }
            """
        )

        self.assertEqual(len(r["errors"]), 1)
        self.assertNotIn(self.WS1.slug, str(r))
        self.assertNotIn(str(self.PIPELINE1.id), str(r))

    def test_template_exposes_its_workspace_and_pipeline_to_members(self):
        self._publish_template()
        member = User.objects.create_user("member@bluesquarehub.com", "password")
        WorkspaceMembership.objects.create(
            user=member, workspace=self.WS1, role=WorkspaceMembershipRole.VIEWER
        )
        self.client.force_login(member)

        r = self.run_query(
            """
            query {
                templateByCode(code: "shared-template") {
                    workspace { slug }
                    sourcePipeline { id }
                    currentVersion { sourcePipelineVersion { config pipeline { id } } }
                }
            }
            """
        )

        self.assertNotIn("errors", r)
        template = r["data"]["templateByCode"]
        self.assertEqual(template["workspace"], {"slug": self.WS1.slug})
        self.assertEqual(template["sourcePipeline"], {"id": str(self.PIPELINE1.id)})
        self.assertEqual(
            template["currentVersion"]["sourcePipelineVersion"],
            {"config": {"param_1": 1}, "pipeline": {"id": str(self.PIPELINE1.id)}},
        )

    def test_get_pipeline_template_version(self):
        self.client.force_login(self.USER_ROOT)

        pipeline_template = PipelineTemplate.objects.create(
            name="Template 1",
            code="template-1",
            source_pipeline=self.PIPELINE1,
            workspace=self.WS1,
        )
        version = PipelineTemplateVersion.objects.create(
            template=pipeline_template,
            version_number=1,
            source_pipeline_version=self.PIPELINE_VERSION1,
        )

        r = self.run_query(
            """
            query getPipelineTemplateVersion($id: UUID!) {
                pipelineTemplateVersion(id: $id) {
                    id
                    versionNumber
                    template {
                        code
                    }
                }
            }
            """,
            {"id": str(version.id)},
        )

        self.assertEqual(r["data"]["pipelineTemplateVersion"]["id"], str(version.id))
        self.assertEqual(r["data"]["pipelineTemplateVersion"]["versionNumber"], 1)
        self.assertEqual(
            r["data"]["pipelineTemplateVersion"]["template"]["code"], "template-1"
        )

    def test_get_pipeline_template_version_not_found(self):
        self.client.force_login(self.USER_ROOT)

        r = self.run_query(
            """
            query getPipelineTemplateVersion($id: UUID!) {
                pipelineTemplateVersion(id: $id) {
                    id
                }
            }
            """,
            {"id": "00000000-0000-0000-0000-000000000000"},
        )

        self.assertIsNone(r["data"]["pipelineTemplateVersion"])

    def test_get_pipeline_template_version_permission_denied(self):
        user_no_access = User.objects.create_user(
            "noaccess@bluesquarehub.com", "standardpassword"
        )
        self.client.force_login(user_no_access)

        pipeline_template = PipelineTemplate.objects.create(
            name="Template 1",
            code="template-1",
            source_pipeline=self.PIPELINE1,
            workspace=self.WS1,
        )
        version = PipelineTemplateVersion.objects.create(
            template=pipeline_template,
            version_number=1,
            source_pipeline_version=self.PIPELINE_VERSION1,
        )

        r = self.run_query(
            """
            query getPipelineTemplateVersion($id: UUID!) {
                pipelineTemplateVersion(id: $id) {
                    id
                }
            }
            """,
            {"id": str(version.id)},
        )

        self.assertIsNone(r["data"]["pipelineTemplateVersion"])

    def test_pipelines_count_field_with_fallback(self):
        self.client.force_login(self.USER_ROOT)

        template = PipelineTemplate.objects.create(
            name="Template for Count Test",
            code="template-count-test",
            source_pipeline=self.PIPELINE1,
            workspace=self.WS1,
        )

        Pipeline.objects.create(
            name="Pipeline 1 from Template",
            code="pipeline-1-from-template",
            workspace=self.WS1,
            source_template=template,
        )
        Pipeline.objects.create(
            name="Pipeline 2 from Template",
            code="pipeline-2-from-template",
            workspace=self.WS1,
            source_template=template,
        )
        pipeline3 = Pipeline.objects.create(
            name="Pipeline 3 from Template (Deleted)",
            code="pipeline-3-from-template",
            workspace=self.WS1,
            source_template=template,
        )
        pipeline3.delete()

        r = self.run_query(
            """
            query getTemplateByCode($code: String!) {
                templateByCode(code: $code) {
                    code
                    name
                    pipelinesCount
                }
            }
            """,
            {"code": "template-count-test"},
        )

        self.assertEqual(r["data"]["templateByCode"]["code"], "template-count-test")
        self.assertEqual(r["data"]["templateByCode"]["pipelinesCount"], 2)

    def test_pipeline_templates_default_sorting_by_popularity(self):
        self.client.force_login(self.USER_ROOT)

        PipelineTemplate.objects.create(
            name="Alpha Template",
            code="alpha-template",
            source_pipeline=self.PIPELINE1,
            workspace=self.WS1,
        )
        template_beta = PipelineTemplate.objects.create(
            name="Beta Template",
            code="beta-template",
            source_pipeline=self.PIPELINE2,
            workspace=self.WS1,
        )
        template_gamma = PipelineTemplate.objects.create(
            name="Gamma Template",
            code="gamma-template",
            source_pipeline=self.PIPELINE3,
            workspace=self.WS1,
        )

        Pipeline.objects.create(
            name="Pipeline from Beta 1",
            code="pipeline-beta-1",
            workspace=self.WS1,
            source_template=template_beta,
        )
        Pipeline.objects.create(
            name="Pipeline from Beta 2",
            code="pipeline-beta-2",
            workspace=self.WS1,
            source_template=template_beta,
        )
        Pipeline.objects.create(
            name="Pipeline from Beta 3",
            code="pipeline-beta-3",
            workspace=self.WS1,
            source_template=template_beta,
        )

        Pipeline.objects.create(
            name="Pipeline from Gamma 1",
            code="pipeline-gamma-1",
            workspace=self.WS1,
            source_template=template_gamma,
        )

        r = self.run_query(
            """
            query {
                pipelineTemplates(page: 1, perPage: 10) {
                    totalItems
                    items {
                        code
                        pipelinesCount
                    }
                }
            }
            """
        )

        self.assertEqual(r["data"]["pipelineTemplates"]["totalItems"], 3)
        items = r["data"]["pipelineTemplates"]["items"]
        self.assertEqual(items[0]["code"], "beta-template")
        self.assertEqual(items[0]["pipelinesCount"], 3)
        self.assertEqual(items[1]["code"], "gamma-template")
        self.assertEqual(items[1]["pipelinesCount"], 1)
        self.assertEqual(items[2]["code"], "alpha-template")
        self.assertEqual(items[2]["pipelinesCount"], 0)

    def test_pipeline_templates_sorting_by_name(self):
        self.client.force_login(self.USER_ROOT)

        PipelineTemplate.objects.create(
            name="Zebra Template",
            code="zebra-template",
            source_pipeline=self.PIPELINE1,
            workspace=self.WS1,
        )
        PipelineTemplate.objects.create(
            name="Alpha Template",
            code="alpha-template",
            source_pipeline=self.PIPELINE2,
            workspace=self.WS1,
        )
        PipelineTemplate.objects.create(
            name="Beta Template",
            code="beta-template",
            source_pipeline=self.PIPELINE3,
            workspace=self.WS1,
        )

        r = self.run_query(
            """
            query {
                pipelineTemplates(page: 1, perPage: 10, orderBy: NAME_ASC) {
                    items {
                        code
                        name
                    }
                }
            }
            """
        )
        items = r["data"]["pipelineTemplates"]["items"]
        self.assertEqual(items[0]["code"], "alpha-template")
        self.assertEqual(items[1]["code"], "beta-template")
        self.assertEqual(items[2]["code"], "zebra-template")

        r = self.run_query(
            """
            query {
                pipelineTemplates(page: 1, perPage: 10, orderBy: NAME_DESC) {
                    items {
                        code
                        name
                    }
                }
            }
            """
        )
        items = r["data"]["pipelineTemplates"]["items"]
        self.assertEqual(items[0]["code"], "zebra-template")
        self.assertEqual(items[1]["code"], "beta-template")
        self.assertEqual(items[2]["code"], "alpha-template")

    def test_pipeline_templates_sorting_by_created_at(self):
        from datetime import timedelta

        from django.utils import timezone

        self.client.force_login(self.USER_ROOT)

        now = timezone.now()

        template_old = PipelineTemplate.objects.create(
            name="Old Template",
            code="old-template",
            source_pipeline=self.PIPELINE1,
            workspace=self.WS1,
        )
        template_old.created_at = now - timedelta(days=10)
        template_old.save()

        template_new = PipelineTemplate.objects.create(
            name="New Template",
            code="new-template",
            source_pipeline=self.PIPELINE2,
            workspace=self.WS1,
        )
        template_new.created_at = now - timedelta(days=1)
        template_new.save()

        r = self.run_query(
            """
            query {
                pipelineTemplates(page: 1, perPage: 10, orderBy: CREATED_AT_ASC) {
                    items {
                        code
                    }
                }
            }
            """
        )
        items = r["data"]["pipelineTemplates"]["items"]
        self.assertEqual(items[0]["code"], "old-template")
        self.assertEqual(items[1]["code"], "new-template")

        r = self.run_query(
            """
            query {
                pipelineTemplates(page: 1, perPage: 10, orderBy: CREATED_AT_DESC) {
                    items {
                        code
                    }
                }
            }
            """
        )
        items = r["data"]["pipelineTemplates"]["items"]
        self.assertEqual(items[0]["code"], "new-template")
        self.assertEqual(items[1]["code"], "old-template")

    def test_pipeline_templates_sorting_by_pipelines_count(self):
        self.client.force_login(self.USER_ROOT)

        template_many = PipelineTemplate.objects.create(
            name="Popular Template",
            code="popular-template",
            source_pipeline=self.PIPELINE1,
            workspace=self.WS1,
        )
        template_few = PipelineTemplate.objects.create(
            name="Less Popular Template",
            code="less-popular-template",
            source_pipeline=self.PIPELINE2,
            workspace=self.WS1,
        )

        for i in range(5):
            Pipeline.objects.create(
                name=f"Pipeline from Popular {i}",
                code=f"pipeline-popular-{i}",
                workspace=self.WS1,
                source_template=template_many,
            )

        Pipeline.objects.create(
            name="Pipeline from Less Popular",
            code="pipeline-less-popular",
            workspace=self.WS1,
            source_template=template_few,
        )

        r = self.run_query(
            """
            query {
                pipelineTemplates(page: 1, perPage: 10, orderBy: PIPELINES_COUNT_ASC) {
                    items {
                        code
                        pipelinesCount
                    }
                }
            }
            """
        )
        items = r["data"]["pipelineTemplates"]["items"]
        self.assertEqual(items[0]["code"], "less-popular-template")
        self.assertEqual(items[0]["pipelinesCount"], 1)
        self.assertEqual(items[1]["code"], "popular-template")
        self.assertEqual(items[1]["pipelinesCount"], 5)

        r = self.run_query(
            """
            query {
                pipelineTemplates(page: 1, perPage: 10, orderBy: PIPELINES_COUNT_DESC) {
                    items {
                        code
                        pipelinesCount
                    }
                }
            }
            """
        )
        items = r["data"]["pipelineTemplates"]["items"]
        self.assertEqual(items[0]["code"], "popular-template")
        self.assertEqual(items[0]["pipelinesCount"], 5)
        self.assertEqual(items[1]["code"], "less-popular-template")
        self.assertEqual(items[1]["pipelinesCount"], 1)

    def test_template_filter_by_validation_status(self):
        self.client.force_login(self.USER_ROOT)

        org = Organization.objects.create(
            name="Test Organization",
            short_name="TEST",
        )

        ws = create_workspace(
            self.USER_ROOT,
            name="Test Workspace",
            description="Test workspace",
            organization=org,
        )

        pipeline1 = Pipeline.objects.create(
            name="Validated Pipeline",
            code="validated-pipeline",
            workspace=ws,
        )
        pipeline2 = Pipeline.objects.create(
            name="Community Pipeline",
            code="community-pipeline",
            workspace=ws,
        )

        from django.utils import timezone

        validated_template = PipelineTemplate.objects.create(
            name="Validated Template",
            code="validated-template",
            source_pipeline=pipeline1,
            workspace=ws,
            validated_at=timezone.now(),
        )
        community_template = PipelineTemplate.objects.create(
            name="Community Template",
            code="community-template",
            source_pipeline=pipeline2,
            workspace=ws,
            validated_at=None,
        )

        # Test filtering for validated templates only
        response = self.run_query(
            """
            query($isValidated: Boolean) {
                pipelineTemplates(page: 1, perPage: 10, isValidated: $isValidated) {
                    items {
                        id
                        name
                        validatedAt
                    }
                }
            }
            """,
            {"isValidated": True},
        )

        items = response["data"]["pipelineTemplates"]["items"]
        item_ids = [item["id"] for item in items]

        self.assertIn(str(validated_template.id), item_ids)
        self.assertNotIn(str(community_template.id), item_ids)

        # Test filtering for community templates only
        response = self.run_query(
            """
            query($isValidated: Boolean) {
                pipelineTemplates(page: 1, perPage: 10, isValidated: $isValidated) {
                    items {
                        id
                        name
                        validatedAt
                    }
                }
            }
            """,
            {"isValidated": False},
        )

        items = response["data"]["pipelineTemplates"]["items"]
        item_ids = [item["id"] for item in items]

        self.assertNotIn(str(validated_template.id), item_ids)
        self.assertIn(str(community_template.id), item_ids)

        # Test showing all templates (no filter)
        response = self.run_query(
            """
            query {
                pipelineTemplates(page: 1, perPage: 10) {
                    items {
                        id
                        name
                        validatedAt
                    }
                }
            }
            """
        )

        items = response["data"]["pipelineTemplates"]["items"]
        item_ids = [item["id"] for item in items]

        self.assertIn(str(validated_template.id), item_ids)
        self.assertIn(str(community_template.id), item_ids)
