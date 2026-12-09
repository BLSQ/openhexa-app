from unittest.mock import patch

from django.test import RequestFactory

from hexa.core.test import TestCase
from hexa.pipelines.authentication import PipelineRunUser
from hexa.pipelines.models import Pipeline, PipelineRunTrigger
from hexa.security_events.api import current_request, record
from hexa.security_events.models import SecurityEvent, SecurityEventType
from hexa.user_management.models import User
from hexa.workspaces.tests.testutils import create_workspace


class RecordTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user("jane@bluesquarehub.com", "password")
        cls.WORKSPACE = create_workspace()

    def record_during(self, user, **kwargs):
        request = RequestFactory().get(
            "/", REMOTE_ADDR="10.0.0.1", HTTP_USER_AGENT="curl/8"
        )
        request.user = user
        token = current_request.set(request)
        try:
            record(SecurityEventType.LOGIN_LINK_USED, **kwargs)
        finally:
            current_request.reset(token)
        return SecurityEvent.objects.get()

    def test_records_the_request_actor_ip_and_user_agent(self):
        event = self.record_during(
            self.USER, workspace=self.WORKSPACE, target=self.WORKSPACE, reason="x"
        )

        self.assertEqual(
            (
                event.actor_id,
                event.actor,
                event.ip,
                event.user_agent,
                event.workspace_slug,
                event.target_type,
                event.target_id,
                event.details,
            ),
            (
                self.USER.id,
                self.USER.email,
                "10.0.0.1",
                "curl/8",
                self.WORKSPACE.slug,
                "workspaces.Workspace",
                str(self.WORKSPACE.id),
                {"reason": "x"},
            ),
        )

    def test_attributes_a_pipeline_run_to_the_user_who_started_it(self):
        pipeline = Pipeline.objects.create(workspace=self.WORKSPACE, code="p")
        run = pipeline.run(self.USER, None, PipelineRunTrigger.MANUAL, {})

        event = self.record_during(PipelineRunUser(run))

        self.assertEqual(
            (event.actor_id, event.actor), (self.USER.id, f"pipeline_{run.id}")
        )

    def test_records_without_a_request(self):
        record(SecurityEventType.LOGIN_LINK_USED)

        event = SecurityEvent.objects.get()
        self.assertEqual((event.actor_id, event.ip), (None, None))

    def test_never_raises(self):
        with (
            patch.object(SecurityEvent.objects, "create", side_effect=Exception),
            self.assertLogs("hexa.security_events.api", level="ERROR"),
        ):
            record(SecurityEventType.LOGIN_LINK_USED)
