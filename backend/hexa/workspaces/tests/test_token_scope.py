from hexa.core.test import TestCase
from hexa.datasets.models import Dataset, DatasetLink, DatasetVisibility
from hexa.pipelines.models import Pipeline, PipelineRunTrigger, PipelineVersion
from hexa.user_management.models import (
    Organization,
    OrganizationMembership,
    OrganizationMembershipRole,
    Team,
    User,
)
from hexa.workspaces.models import (
    WorkspaceMembership,
    WorkspaceMembershipRole,
    WorkspaceTokenUser,
)
from hexa.workspaces.ownership import dataset_id_of, workspace_id_of
from hexa.workspaces.tests.testutils import create_workspace


class WorkspaceTokenScopeTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.SUPERUSER = User.objects.create_user(
            "root@openhexa.org", "password", is_superuser=True
        )
        cls.ORGANIZATION = Organization.objects.create(name="Org")
        cls.SCOPE = create_workspace(
            cls.SUPERUSER, name="Scope", organization=cls.ORGANIZATION
        )
        cls.OTHER = create_workspace(
            cls.SUPERUSER, name="Other", organization=cls.ORGANIZATION
        )
        cls.EDITOR = User.objects.create_user("editor@openhexa.org", "password")
        for workspace in (cls.SCOPE, cls.OTHER):
            WorkspaceMembership.objects.create(
                user=cls.EDITOR, workspace=workspace, role=WorkspaceMembershipRole.ADMIN
            )
        cls.ORG_ADMIN = User.objects.create_user("admin@openhexa.org", "password")
        OrganizationMembership.objects.create(
            user=cls.ORG_ADMIN,
            organization=cls.ORGANIZATION,
            role=OrganizationMembershipRole.ADMIN,
        )

        cls.OWN = cls.create_dataset("Own", cls.SCOPE)
        cls.PRIVATE = cls.create_dataset("Private", cls.OTHER)
        cls.LINKED = cls.create_dataset("Linked", cls.OTHER)
        cls.LINKED.link(cls.SUPERUSER, cls.SCOPE)
        cls.SHARED = cls.create_dataset("Shared", cls.OTHER)
        cls.SHARED.visibility = DatasetVisibility.ORGANIZATION
        cls.SHARED.save()

    @classmethod
    def create_dataset(cls, name, workspace):
        return Dataset.objects.create_if_has_perm(
            cls.SUPERUSER, workspace, name=name, description=""
        )

    def token_users(self):
        for user in (self.EDITOR, self.ORG_ADMIN, self.SUPERUSER):
            yield WorkspaceTokenUser.from_user(user, self.SCOPE)

    def test_acts_with_the_role_of_its_owner_in_its_workspace(self):
        for token_user in self.token_users():
            self.assertTrue(
                token_user.has_perm("workspaces.update_workspace", self.SCOPE)
            )
            self.assertTrue(token_user.has_perm("datasets.update_dataset", self.OWN))

    def test_a_viewer_gains_nothing(self):
        viewer = User.objects.create_user("viewer@openhexa.org", "password")
        WorkspaceMembership.objects.create(
            user=viewer, workspace=self.SCOPE, role=WorkspaceMembershipRole.VIEWER
        )
        token_user = WorkspaceTokenUser.from_user(viewer, self.SCOPE)
        self.assertFalse(token_user.has_perm("workspaces.update_workspace", self.SCOPE))

    def test_is_refused_in_other_workspaces(self):
        pipeline = Pipeline.objects.create(workspace=self.OTHER, name="P", code="p")
        version = PipelineVersion.objects.create(
            pipeline=pipeline, user=self.SUPERUSER, zipfile=b"", parameters=[]
        )
        for token_user in self.token_users():
            for perm, obj in (
                ("workspaces.update_workspace", self.OTHER),
                ("workspaces.manage_members", self.OTHER),
                ("pipelines.run_pipeline", pipeline),
                ("pipelines.update_pipeline_version", version),
                ("datasets.view_dataset", self.PRIVATE),
            ):
                self.assertFalse(token_user.has_perm(perm, obj), perm)

    def test_is_refused_what_has_no_workspace(self):
        team = Team.objects.create(name="Team")
        for token_user in self.token_users():
            for perm, obj in (
                ("user_management.create_workspace", self.ORGANIZATION),
                ("user_management.manage_members", self.ORGANIZATION),
                ("user_management.create_membership", team),
                ("user_management.create_team", None),
                ("user_management.manage_all_organizations", None),
            ):
                self.assertFalse(token_user.has_perm(perm, obj), perm)
            self.assertFalse(token_user.has_module_perms("workspaces"))

    def test_lists_only_its_workspace_in_its_organization(self):
        self.assertEqual(
            {self.SCOPE, self.OTHER},
            set(self.ORGANIZATION.filter_workspaces_for_user(self.EDITOR)),
        )
        # SUPERUSER created the workspace, which made them a member of it.
        outsider = User.objects.create_user(
            "outsider@openhexa.org", "password", is_superuser=True
        )
        for token_user in (
            *self.token_users(),
            WorkspaceTokenUser.from_user(outsider, self.SCOPE),
        ):
            with self.subTest(person=token_user.email):
                self.assertEqual(
                    [self.SCOPE],
                    list(self.ORGANIZATION.filter_workspaces_for_user(token_user)),
                )

    def test_datasets_of_other_workspaces_can_only_be_read(self):
        for user in (self.ORG_ADMIN, self.SUPERUSER):
            token_user = WorkspaceTokenUser.from_user(user, self.SCOPE)
            for dataset in (self.LINKED, self.SHARED):
                self.assertTrue(token_user.has_perm("datasets.view_dataset", dataset))
                self.assertFalse(
                    token_user.has_perm("datasets.update_dataset", dataset)
                )

    def test_cannot_link_a_dataset_it_does_not_reach(self):
        for token_user in self.token_users():
            for dataset, workspace, allowed in (
                (self.OWN, self.SCOPE, True),
                (self.LINKED, self.SCOPE, True),
                (self.PRIVATE, self.SCOPE, False),
                (self.OWN, self.OTHER, False),
            ):
                self.assertEqual(
                    allowed,
                    token_user.has_perm("datasets.link_dataset", (dataset, workspace)),
                    f"{dataset.name} in {workspace.name}",
                )

    def test_either_side_can_undo_a_link(self):
        self.OWN.link(self.SUPERUSER, self.OTHER)
        links = DatasetLink.objects
        for token_user in self.token_users():
            for link, allowed in (
                (links.get(dataset=self.LINKED, workspace=self.SCOPE), True),
                (links.get(dataset=self.OWN, workspace=self.OTHER), True),
                (links.get(dataset=self.PRIVATE, workspace=self.OTHER), False),
            ):
                self.assertEqual(
                    allowed, token_user.has_perm("datasets.delete_dataset_link", link)
                )

    def test_undoing_a_link_does_not_use_a_role_held_in_the_other_workspace(self):
        user = User.objects.create_user("mixed@openhexa.org", "password")
        for workspace, role in (
            (self.SCOPE, WorkspaceMembershipRole.VIEWER),
            (self.OTHER, WorkspaceMembershipRole.ADMIN),
        ):
            WorkspaceMembership.objects.create(
                user=user, workspace=workspace, role=role
            )
        link = DatasetLink.objects.get(dataset=self.LINKED, workspace=self.SCOPE)
        self.assertTrue(user.has_perm("datasets.delete_dataset_link", link))
        self.assertFalse(
            WorkspaceTokenUser.from_user(user, self.SCOPE).has_perm(
                "datasets.delete_dataset_link", link
            )
        )

    def test_undoing_a_link_does_not_use_a_role_held_in_the_other_organization(self):
        user = User.objects.create_user("mixed@openhexa.org", "password")
        WorkspaceMembership.objects.create(
            user=user, workspace=self.SCOPE, role=WorkspaceMembershipRole.VIEWER
        )
        other_organization = Organization.objects.create(name="Other org")
        OrganizationMembership.objects.create(
            user=user,
            organization=other_organization,
            role=OrganizationMembershipRole.ADMIN,
        )
        workspace = create_workspace(
            self.SUPERUSER, name="Elsewhere", organization=other_organization
        )
        self.OWN.link(self.SUPERUSER, workspace)
        link = DatasetLink.objects.get(dataset=self.OWN, workspace=workspace)
        self.assertTrue(user.has_perm("datasets.delete_dataset_link", link))
        self.assertFalse(
            WorkspaceTokenUser.from_user(user, self.SCOPE).has_perm(
                "datasets.delete_dataset_link", link
            )
        )

    def test_ownership_of_nested_objects(self):
        pipeline = Pipeline.objects.create(workspace=self.OTHER, name="P", code="p")
        run = pipeline.run(
            user=self.SUPERUSER,
            pipeline_version=PipelineVersion.objects.create(
                pipeline=pipeline, user=self.SUPERUSER, zipfile=b"", parameters=[]
            ),
            trigger_mode=PipelineRunTrigger.MANUAL,
            config={},
        )
        self.assertEqual(self.OTHER.id, workspace_id_of(run))
        self.assertIsNone(dataset_id_of(run))
        self.assertEqual(self.PRIVATE.id, dataset_id_of(self.PRIVATE))
        self.assertIsNone(workspace_id_of(self.ORGANIZATION))
        self.assertIsNone(workspace_id_of(None))
