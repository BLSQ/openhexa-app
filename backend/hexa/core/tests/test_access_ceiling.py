from django.apps import apps
from oauth2_provider.models import Application

from hexa.assistant.models import AssistantUser, Conversation
from hexa.core.test import TestCase
from hexa.data_studio.models import SavedQuery, SavedQueryVisibility
from hexa.datasets.models import (
    Dataset,
    DatasetVersion,
    DatasetVersionFile,
    DatasetVisibility,
)
from hexa.mcp.models import MCPConnection, MCPUser
from hexa.mcp.tests.testutils import all_tool_names
from hexa.pipeline_templates.models import PipelineTemplate, PipelineTemplateVersion
from hexa.pipelines.models import Pipeline, PipelineVersion
from hexa.plugins.connector_s3.models import Bucket
from hexa.shortcuts.models import Shortcut
from hexa.user_management.models import (
    Organization,
    OrganizationMembership,
    OrganizationMembershipRole,
    User,
)
from hexa.webapps.models import Webapp
from hexa.workspaces.models import (
    Connection,
    ConnectionType,
    Workspace,
    WorkspaceMembership,
    WorkspaceMembershipRole,
    WorkspaceTokenUser,
)
from hexa.workspaces.ownership import dataset_id_of, workspace_id_of
from hexa.workspaces.tests.testutils import create_workspace


def querysets_filtered_for_user():
    managers = [
        (model, getattr(model, "objects", model._default_manager))
        for model in apps.get_models()
    ]
    return [
        (model, manager)
        for model, manager in managers
        if hasattr(manager, "filter_for_user")
    ]


class AccessCeilingTest(TestCase):
    """A principal acting for a person never reaches anything that person cannot,
    whatever an MCP connection is granted, wherever an assistant conversation runs and
    whichever workspace a token is for: for every filter_for_user, the principal's
    results are subsets of the person's. The fixture covers the cases that differ by kind of access:
    organization members and non-members, admins, viewers, superusers, and data
    that is linked, shared with an organization, private or shared.
    """

    @classmethod
    def setUpTestData(cls):
        cls.SUPERUSER = User.objects.create_user(
            "root@openhexa.org", "password", is_superuser=True
        )
        cls.ORG = Organization.objects.create(name="Org")
        cls.OTHER_ORG = Organization.objects.create(name="Other org")
        cls.W1 = create_workspace(cls.SUPERUSER, name="W1", organization=cls.ORG)
        cls.W2 = create_workspace(cls.SUPERUSER, name="W2", organization=cls.ORG)
        cls.W3 = create_workspace(cls.SUPERUSER, name="W3", organization=cls.OTHER_ORG)

        cls.WORKSPACE_EDITOR = cls.person(
            "editor@openhexa.org", {cls.W1: WorkspaceMembershipRole.EDITOR}
        )
        cls.ORG_MEMBER = cls.person(
            "member@openhexa.org",
            {cls.W2: WorkspaceMembershipRole.VIEWER},
            org_role=OrganizationMembershipRole.MEMBER,
        )
        cls.ORG_ADMIN = cls.person(
            "admin@openhexa.org", {}, org_role=OrganizationMembershipRole.ADMIN
        )
        cls.OUTSIDER = cls.person(
            "outsider@openhexa.org", {cls.W3: WorkspaceMembershipRole.ADMIN}
        )

        for workspace in (cls.W1, cls.W2, cls.W3):
            cls.populate(workspace)

        shared = Dataset.objects.get(workspace=cls.W2)
        shared.visibility = DatasetVisibility.ORGANIZATION
        shared.save()
        Dataset.objects.get(workspace=cls.W1).link(cls.SUPERUSER, cls.W3)
        for author, visibility in (
            (cls.SUPERUSER, SavedQueryVisibility.PRIVATE),
            (cls.WORKSPACE_EDITOR, SavedQueryVisibility.PRIVATE),
            (cls.WORKSPACE_EDITOR, SavedQueryVisibility.WORKSPACE),
        ):
            SavedQuery.objects.create_if_has_perm(
                author,
                cls.W1,
                name=f"{author.email} {visibility}",
                content="SELECT 1",
                visibility=visibility,
            )

        Bucket.objects.create(name="legacy-bucket")
        for person in (cls.SUPERUSER, cls.WORKSPACE_EDITOR, cls.ORG_MEMBER):
            for workspace in (cls.W1, cls.W2, cls.W3):
                Conversation.objects.create(user=person, workspace=workspace)
                Webapp.objects.get(workspace=workspace).add_to_shortcuts(person)

        cls.APPLICATION = Application.objects.create(
            name="Claude",
            client_id="ceiling-client",
            client_type=Application.CLIENT_PUBLIC,
            authorization_grant_type=Application.GRANT_AUTHORIZATION_CODE,
        )

    @classmethod
    def person(cls, email, workspaces, org_role=None):
        user = User.objects.create_user(email, "password")
        for workspace, role in workspaces.items():
            WorkspaceMembership.objects.create(
                user=user, workspace=workspace, role=role
            )
        if org_role:
            OrganizationMembership.objects.create(
                organization=cls.ORG, user=user, role=org_role
            )
        return user

    @classmethod
    def populate(cls, workspace):
        pipeline = Pipeline.objects.create(
            workspace=workspace, name=f"{workspace.name} pipeline", code="p"
        )
        version = PipelineVersion.objects.create(
            pipeline=pipeline, user=cls.SUPERUSER, zipfile=b"", parameters=[]
        )
        template = PipelineTemplate.objects.create(
            name=f"{workspace.name} template",
            code=f"{workspace.slug}-template",
            workspace=workspace,
            source_pipeline=pipeline,
        )
        PipelineTemplateVersion.objects.create(
            template=template,
            version_number=1,
            user=cls.SUPERUSER,
            source_pipeline_version=version,
        )
        dataset = Dataset.objects.create_if_has_perm(
            cls.SUPERUSER, workspace, name=f"{workspace.name} dataset", description=""
        )
        dataset_version = DatasetVersion.objects.create_if_has_perm(
            cls.SUPERUSER, dataset=dataset, name="v1", changelog=""
        )
        DatasetVersionFile.objects.create_if_has_perm(
            cls.SUPERUSER,
            dataset_version=dataset_version,
            uri=f"{workspace.slug}/file.csv",
            content_type="text/csv",
        )
        Webapp.objects.create(
            name=f"{workspace.name} app",
            slug=f"{workspace.slug}-app",
            subdomain=f"{workspace.slug}-app",
            workspace=workspace,
            created_by=cls.SUPERUSER,
        )
        Connection.objects.create_if_has_perm(
            cls.SUPERUSER,
            workspace=workspace,
            name=f"{workspace.name} connection",
            slug=f"{workspace.slug}-connection",
            connection_type=ConnectionType.CUSTOM,
        )

    def mcp_user(self, user):
        connection = MCPConnection.objects.create(
            user=user, application=self.APPLICATION, tools=all_tool_names()
        )
        connection.workspaces.set(Workspace.objects.all())
        return MCPUser.from_user(user, connection)

    def assistant_user(self, user):
        return AssistantUser.from_conversation(
            Conversation.objects.create(user=user, workspace=self.W1)
        )

    def test_an_mcp_user_never_reaches_more_than_its_person(self):
        self.assert_never_reaches_more_than_its_person(self.mcp_user)

    def test_an_assistant_user_never_reaches_more_than_its_person(self):
        self.assert_never_reaches_more_than_its_person(self.assistant_user)

    def test_a_workspace_token_never_reaches_more_than_its_person(self):
        self.assert_never_reaches_more_than_its_person(
            lambda user: WorkspaceTokenUser.from_user(user, self.W1)
        )

    def test_a_workspace_token_stays_in_its_workspace(self):
        """Besides what its workspace owns, it only reaches the datasets that are linked
        to it or shared with its organization, and that organization.
        """
        shared_dataset = Dataset.objects.get(workspace=self.W2)
        linked_dataset = Dataset.objects.get(workspace=self.W1)
        for user in (self.SUPERUSER, self.ORG_ADMIN, self.WORKSPACE_EDITOR):
            for workspace, organization, datasets in (
                (self.W1, self.ORG, {shared_dataset.id}),
                (self.W3, self.OTHER_ORG, {linked_dataset.id}),
            ):
                token_user = WorkspaceTokenUser.from_user(user, workspace)
                for model, manager in querysets_filtered_for_user():
                    try:
                        reached = list(manager.filter_for_user(token_user))
                    except NotImplementedError:
                        continue
                    outside = [
                        obj
                        for obj in reached
                        if workspace_id_of(obj) != workspace.id
                        and dataset_id_of(obj) not in datasets
                        and obj != organization
                    ]
                    with self.subTest(
                        person=user.email,
                        workspace=workspace.slug,
                        model=model._meta.label,
                    ):
                        self.assertEqual([], outside)

    def test_a_workspace_token_keeps_what_is_personal_in_its_workspace(self):
        token_user = WorkspaceTokenUser.from_user(self.WORKSPACE_EDITOR, self.W1)
        self.assertTrue(
            SavedQuery.objects.filter_for_user(token_user)
            .filter(
                created_by=self.WORKSPACE_EDITOR,
                visibility=SavedQueryVisibility.PRIVATE,
            )
            .exists()
        )
        for model in (Conversation, Shortcut):
            self.assertEqual(
                [self.W1.id],
                list(
                    model.objects.filter_for_user(token_user).values_list(
                        "workspace_id", flat=True
                    )
                ),
            )

    def test_a_workspace_token_finds_only_its_workspace_by_slug(self):
        slugs = [self.W1.slug, self.W2.slug, self.W3.slug]
        for user in (self.SUPERUSER, self.WORKSPACE_EDITOR):
            token_user = WorkspaceTokenUser.from_user(user, self.W1)
            self.assertEqual(
                [self.W1],
                list(Workspace.objects.filter_for_workspace_slugs(token_user, slugs)),
            )

    def assert_never_reaches_more_than_its_person(self, principal_for):
        people = (
            self.WORKSPACE_EDITOR,
            self.ORG_MEMBER,
            self.ORG_ADMIN,
            self.OUTSIDER,
            self.SUPERUSER,
        )
        querysets = querysets_filtered_for_user()
        checked = 0
        for user in people:
            principal = principal_for(user)
            for model, manager in querysets:
                try:
                    allowed = set(
                        manager.filter_for_user(user).values_list("pk", flat=True)
                    )
                except NotImplementedError:
                    continue
                reached = set(
                    manager.filter_for_user(principal).values_list("pk", flat=True)
                )
                checked += 1
                with self.subTest(person=user.email, model=model._meta.label):
                    self.assertEqual(set(), reached - allowed)
        self.assertGreater(checked, 0)
