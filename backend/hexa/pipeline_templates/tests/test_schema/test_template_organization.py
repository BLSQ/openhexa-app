import uuid
from datetime import timedelta

from django.utils import timezone

from config.schema import schema
from hexa.core.test import GraphQLTestCase
from hexa.pipeline_templates.models import PipelineTemplate
from hexa.pipelines.models import Pipeline
from hexa.user_management.models import (
    Organization,
    OrganizationSubscription,
    User,
)
from hexa.user_management.schema.types import ORGANIZATION_OPEN_FIELDS
from hexa.workspaces.models import WorkspaceMembership, WorkspaceMembershipRole
from hexa.workspaces.tests.testutils import create_workspace


class TemplateOrganizationTest(GraphQLTestCase):
    """A template names its organization to everyone; the rest is for its members."""

    QUERY = """
        query ($code: String!) {
            templateByCode(code: $code) { organization { %s } }
        }
    """

    @classmethod
    def setUpTestData(cls):
        cls.MEMBER = User.objects.create_user("member@bluesquarehub.com", "password")
        cls.OUTSIDER = User.objects.create_user(
            "outsider@bluesquarehub.com", "password"
        )
        cls.ORGANIZATION = Organization.objects.create(name="Publisher")
        today = timezone.now().date()
        OrganizationSubscription.objects.create(
            organization=cls.ORGANIZATION,
            subscription_id=uuid.uuid4(),
            plan_code="pro",
            start_date=today - timedelta(days=1),
            end_date=today + timedelta(days=30),
            users_limit=10,
            workspaces_limit=10,
            pipeline_runs_limit=100,
            monthly_ai_budget=10,
        )
        cls.WORKSPACE = create_workspace(
            name="Publishing", organization=cls.ORGANIZATION
        )
        WorkspaceMembership.objects.create(
            user=cls.MEMBER,
            workspace=cls.WORKSPACE,
            role=WorkspaceMembershipRole.EDITOR,
        )
        pipeline = Pipeline.objects.create(
            name="Pipeline", code="pipeline", workspace=cls.WORKSPACE
        )
        cls.TEMPLATE = PipelineTemplate.objects.create(
            name="Template",
            code="template",
            source_pipeline=pipeline,
            workspace=cls.WORKSPACE,
        )

    def query_organization(self, fields):
        return self.run_query(self.QUERY % fields, {"code": self.TEMPLATE.code})

    def test_every_field_outside_the_open_ones_is_guarded(self):
        fields = schema.type_map["Organization"].fields
        unguarded = {
            name
            for name, field in fields.items()
            if not getattr(field.resolve, "is_guarded", False)
        }
        self.assertEqual(ORGANIZATION_OPEN_FIELDS, unguarded)
        self.assertEqual({"id", "name", "shortName", "logo"}, ORGANIZATION_OPEN_FIELDS)

    def test_outsider_reads_which_organization_published_the_template(self):
        self.client.force_login(self.OUTSIDER)
        response = self.query_organization("name logo")
        self.assertNotIn("errors", response)
        self.assertEqual(
            {"name": "Publisher", "logo": None},
            response["data"]["templateByCode"]["organization"],
        )

    def test_outsider_cannot_read_the_plan_or_usage_of_the_organization(self):
        self.client.force_login(self.OUTSIDER)
        for fields in (
            "usage { users workspaces pipelineRuns }",
            "pipelineTags",
            "aiBudgetLimitReached",
            "workspaces { totalItems }",
            "members { totalItems }",
        ):
            with self.subTest(fields=fields):
                response = self.query_organization(fields)
                self.assertIn("errors", response)
                self.assertIsNone(response["data"]["templateByCode"]["organization"])

        response = self.query_organization(
            "subscription { planCode } aiSettings { enabled }"
        )
        self.assertEqual(
            {"subscription": None, "aiSettings": None},
            response["data"]["templateByCode"]["organization"],
        )

    def test_workspace_member_reads_the_organization(self):
        self.client.force_login(self.MEMBER)
        response = self.query_organization(
            "usage { workspaces } aiSettings { enabled } pipelineTags "
            "subscription { planCode }"
        )
        self.assertNotIn("errors", response)
        organization = response["data"]["templateByCode"]["organization"]
        self.assertEqual({"workspaces": 1}, organization["usage"])
        self.assertIsNotNone(organization["aiSettings"])
        self.assertEqual({"planCode": "pro"}, organization["subscription"])
