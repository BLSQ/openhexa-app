from unittest.mock import patch

from hexa.assistant.instructions import InstructionSet
from hexa.assistant.models import Conversation, Message, ToolInvocation
from hexa.core.test import GraphQLTestCase
from hexa.pipelines.models import Pipeline
from hexa.user_management.models import User
from hexa.workspaces.models import WorkspaceMembership, WorkspaceMembershipRole
from hexa.workspaces.tests.testutils import create_workspace

CREATE_CONVERSATION_MUTATION = """
    mutation createAssistantConversation($input: CreateAssistantConversationInput!) {
        createAssistantConversation(input: $input) {
            success
            errors
        }
    }
"""

RESOLVE_PROPOSAL_MUTATION = """
    mutation resolveAssistantProposal($toolInvocationId: UUID!) {
        resolveAssistantProposal(toolInvocationId: $toolInvocationId) {
            success
            errors
        }
    }
"""


class ResolveAssistantProposalMutationTest(GraphQLTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            "mutation-test@example.com", "password", is_superuser=True
        )
        with patch("hexa.workspaces.models.create_database"):
            cls.workspace = create_workspace(
                cls.user,
                name="Test Workspace",
                description="",
            )

    def _make_invocation(self, conversation, tool_name="propose_pipeline_version"):
        message = Message.objects.create(
            conversation=conversation,
            role=Message.Role.ASSISTANT,
            content="",
        )
        return ToolInvocation.objects.create(
            message=message,
            tool_call_id="call-1",
            tool_name=tool_name,
            tool_input={},
            tool_output={"files": []},
            success=True,
            proposal_pending=True,
        )

    def setUp(self):
        self.conversation = Conversation.objects.create(
            user=self.user,
            workspace=self.workspace,
            instruction_set=InstructionSet.EDIT_PIPELINE,
        )

    def test_resolving_a_proposal_also_resolves_older_unresolved_ones(self):
        proposal_1 = self._make_invocation(self.conversation)
        proposal_2 = self._make_invocation(self.conversation)

        self.client.force_login(self.user)
        result = self.run_query(
            RESOLVE_PROPOSAL_MUTATION,
            variables={"toolInvocationId": str(proposal_2.id)},
        )
        self.assertTrue(result["data"]["resolveAssistantProposal"]["success"])

        proposal_1.refresh_from_db()
        proposal_2.refresh_from_db()
        self.assertFalse(proposal_1.proposal_pending)
        self.assertFalse(proposal_2.proposal_pending)

    def test_resolving_does_not_affect_other_tool_names(self):
        other_invocation = self._make_invocation(
            self.conversation, tool_name="other_tool"
        )
        proposal = self._make_invocation(self.conversation)

        self.client.force_login(self.user)
        self.run_query(
            RESOLVE_PROPOSAL_MUTATION,
            variables={"toolInvocationId": str(proposal.id)},
        )

        other_invocation.refresh_from_db()
        self.assertTrue(other_invocation.proposal_pending)

    def test_cannot_resolve_after_leaving_the_workspace(self):
        editor = User.objects.create_user("editor@example.com", "password")
        membership = WorkspaceMembership.objects.create(
            user=editor, workspace=self.workspace, role=WorkspaceMembershipRole.EDITOR
        )
        conversation = Conversation.objects.create(
            user=editor,
            workspace=self.workspace,
            instruction_set=InstructionSet.EDIT_PIPELINE,
        )
        proposal = self._make_invocation(conversation)
        membership.delete()

        self._assert_cannot_resolve(proposal, editor, "NOT_FOUND")

    def test_cannot_resolve_the_proposal_of_someone_else(self):
        member = User.objects.create_user("member@example.com", "password")
        WorkspaceMembership.objects.create(
            user=member, workspace=self.workspace, role=WorkspaceMembershipRole.ADMIN
        )
        superuser = User.objects.create_user(
            "other-superuser@example.com", "password", is_superuser=True
        )
        proposal = self._make_invocation(self.conversation)

        for user, error in ((member, "NOT_FOUND"), (superuser, "PERMISSION_DENIED")):
            with self.subTest(user=user.email):
                self._assert_cannot_resolve(proposal, user, error)

    def _assert_cannot_resolve(self, proposal, user, error):
        self.client.force_login(user)
        result = self.run_query(
            RESOLVE_PROPOSAL_MUTATION,
            variables={"toolInvocationId": str(proposal.id)},
        )
        self.assertEqual(
            {"success": False, "errors": [error]},
            result["data"]["resolveAssistantProposal"],
        )
        proposal.refresh_from_db()
        self.assertTrue(proposal.proposal_pending)


class CreateAssistantConversationMutationTest(GraphQLTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            "create-conversation@example.com", "password", is_superuser=True
        )
        with patch("hexa.workspaces.models.create_database"):
            cls.workspace = create_workspace(cls.user, name="Here", description="")
            cls.other_workspace = create_workspace(
                cls.user, name="Elsewhere", description=""
            )
        cls.pipeline = Pipeline.objects.create(
            workspace=cls.workspace, name="Here", code="here"
        )
        cls.other_pipeline = Pipeline.objects.create(
            workspace=cls.other_workspace, name="Elsewhere", code="elsewhere"
        )

    def _create(self, pipeline):
        self.client.force_login(self.user)
        return self.run_query(
            CREATE_CONVERSATION_MUTATION,
            {
                "input": {
                    "workspaceSlug": self.workspace.slug,
                    "linkedObjectId": str(pipeline.id),
                    "linkedObjectType": "Pipeline",
                }
            },
        )["data"]["createAssistantConversation"]

    def test_links_a_pipeline_of_the_workspace(self):
        self.assertEqual({"success": True, "errors": []}, self._create(self.pipeline))

    def test_refuses_a_pipeline_of_another_workspace(self):
        self.assertEqual(
            {"success": False, "errors": ["LINKED_OBJECT_NOT_FOUND"]},
            self._create(self.other_pipeline),
        )
        self.assertFalse(Conversation.objects.exists())
