from unittest.mock import MagicMock, patch

from django.contrib.admin.utils import NestedObjects
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, router, transaction

from hexa.core.test import TestCase
from hexa.data_studio.models import (
    QueryLog,
    SavedQuery,
    SavedQueryVisibility,
)
from hexa.data_studio.templating import (
    InvalidParametersError,
    InvalidTemplateError,
)
from hexa.pipelines.authentication import PipelineRunUser
from hexa.pipelines.models import Pipeline, PipelineRun
from hexa.user_management.models import User
from hexa.workspaces.models import (
    WorkspaceMembership,
    WorkspaceMembershipRole,
)
from hexa.workspaces.tests.testutils import create_workspace

from .testutils import SavedQueryTestMixin


class SavedQueryParametersTest(SavedQueryTestMixin, TestCase):
    """Tests for saved query parameter validation and partial updates."""

    def test_create_stores_a_normalized_spec(self):
        saved_query = self.create_saved_query(
            content="SELECT {{ a }}", parameters=[{"name": "a", "type": "integer"}]
        )
        self.assertEqual(
            [
                {
                    "name": "a",
                    "type": "INTEGER",
                    "multiple": False,
                    "required": False,
                    "default": None,
                    "help": "",
                }
            ],
            saved_query.parameters,
        )

    def test_create_defaults_to_no_parameters(self):
        self.assertEqual([], self.create_saved_query().parameters)

    def test_create_rejects_an_undeclared_variable(self):
        with self.assertRaises(InvalidTemplateError):
            self.create_saved_query(
                content="SELECT {{ ghost }}",
                parameters=[{"name": "a", "type": "INTEGER"}],
            )

    def test_create_without_parameters_keeps_braces_verbatim(self):
        content = "SELECT '{{1,2},{3,4}}'::int[][]"
        saved_query = self.create_saved_query(content=content)
        self.assertEqual(content, saved_query.content)
        self.assertEqual([], saved_query.parameters)

    def test_create_rejects_an_invalid_spec(self):
        with self.assertRaises(InvalidParametersError):
            self.create_saved_query(
                content="SELECT 1", parameters=[{"name": "1bad", "type": "INTEGER"}]
            )

    def test_sanitize_sql_leaves_template_syntax_intact(self):
        # Verifies that SQL whitespace sanitization does not alter Jinja template tags.
        content = "SELECT {{ a }} {% if a %}x{% endif %}{# note #}"
        saved_query = self.create_saved_query(
            content=content, parameters=[{"name": "a", "type": "INTEGER"}]
        )
        saved_query.refresh_from_db()
        self.assertEqual(content, saved_query.content)

    def test_an_update_that_omits_parameters_keeps_them(self):
        """Updating other fields without specifying parameters preserves existing parameter declarations."""
        saved_query = self.create_saved_query(
            content="SELECT {{ a }}", parameters=[{"name": "a", "type": "INTEGER"}]
        )
        saved_query.update_if_has_perm(self.USER_EDITOR, name="Renamed")
        saved_query.refresh_from_db()
        self.assertEqual("Renamed", saved_query.name)
        self.assertEqual(["a"], [p["name"] for p in saved_query.parameters])

    def test_an_explicit_null_keeps_them(self):
        saved_query = self.create_saved_query(
            content="SELECT {{ a }}", parameters=[{"name": "a", "type": "INTEGER"}]
        )
        saved_query.update_if_has_perm(self.USER_EDITOR, parameters=None)
        saved_query.refresh_from_db()
        self.assertEqual(["a"], [p["name"] for p in saved_query.parameters])

    def test_an_empty_list_clears_them(self):
        saved_query = self.create_saved_query(
            content="SELECT {{ a }}", parameters=[{"name": "a", "type": "INTEGER"}]
        )
        saved_query.update_if_has_perm(
            self.USER_EDITOR, content="SELECT 1", parameters=[]
        )
        saved_query.refresh_from_db()
        self.assertEqual([], saved_query.parameters)

    def test_an_update_validates_the_resulting_pair(self):
        """Updating SQL content validates against existing parameters if new parameters are not supplied."""
        saved_query = self.create_saved_query(
            content="SELECT {{ a }}", parameters=[{"name": "a", "type": "INTEGER"}]
        )
        with self.assertRaises(InvalidTemplateError):
            saved_query.update_if_has_perm(self.USER_EDITOR, content="SELECT {{ b }}")


class SavedQueryModelTest(SavedQueryTestMixin, TestCase):
    def test_create_if_has_perm(self):
        saved_query = self.create_saved_query(user=self.USER_EDITOR)
        self.assertEqual(saved_query.name, "My query")
        self.assertEqual(saved_query.content, "SELECT 1")
        self.assertEqual(saved_query.created_by, self.USER_EDITOR)
        self.assertEqual(saved_query.workspace, self.WORKSPACE)

    def test_create_defaults_to_private(self):
        # A query is the author's until they decide to share it.
        saved_query = SavedQuery.objects.create_if_has_perm(
            self.USER_EDITOR, self.WORKSPACE, name="Draft", content="SELECT 1"
        )
        self.assertEqual(SavedQueryVisibility.PRIVATE, saved_query.visibility)

    def test_create_any_member_allowed(self):
        # Even a viewer can save a query (consistent with running queries)
        saved_query = self.create_saved_query(user=self.USER_VIEWER)
        self.assertEqual(saved_query.created_by, self.USER_VIEWER)

    def test_create_non_member_denied(self):
        with self.assertRaises(PermissionDenied):
            self.create_saved_query(user=self.USER_OUTSIDER)

    def test_filter_for_user_scoped_to_membership(self):
        query_ws1 = self.create_saved_query(
            user=self.USER_EDITOR, workspace=self.WORKSPACE
        )
        query_ws2 = self.create_saved_query(
            user=self.USER_ADMIN, workspace=self.WORKSPACE_2
        )

        # Editor only belongs to WORKSPACE
        self.assertEqual(
            list(SavedQuery.objects.filter_for_user(self.USER_EDITOR)),
            [query_ws1],
        )
        # Admin belongs to both workspaces -> sees both (shared with all members)
        self.assertCountEqual(
            list(SavedQuery.objects.filter_for_user(self.USER_ADMIN)),
            [query_ws1, query_ws2],
        )
        # Outsider sees nothing
        self.assertEqual(
            list(SavedQuery.objects.filter_for_user(self.USER_OUTSIDER)),
            [],
        )

    def test_viewer_sees_shared_queries(self):
        query = self.create_saved_query(user=self.USER_EDITOR)
        self.assertIn(query, SavedQuery.objects.filter_for_user(self.USER_VIEWER))

    def test_filter_for_user_hides_other_members_private_queries(self):
        mine = self.create_saved_query(
            user=self.USER_VIEWER, visibility=SavedQueryVisibility.PRIVATE
        )
        theirs = self.create_saved_query(
            user=self.USER_EDITOR, visibility=SavedQueryVisibility.PRIVATE
        )
        shared = self.create_saved_query(user=self.USER_EDITOR)

        self.assertCountEqual(
            [mine, shared],
            list(SavedQuery.objects.filter_for_user(self.USER_VIEWER)),
        )
        self.assertCountEqual(
            [theirs, shared],
            list(SavedQuery.objects.filter_for_user(self.USER_EDITOR)),
        )

    def test_filter_for_user_superuser_sees_private_queries(self):
        private = self.create_saved_query(
            user=self.USER_EDITOR, visibility=SavedQueryVisibility.PRIVATE
        )
        superuser = User.objects.create_user(
            "root@bluesquarehub.com", "rootpassword", is_superuser=True
        )
        self.assertIn(private, SavedQuery.objects.filter_for_user(superuser))

    def test_filter_for_user_anonymous_sees_nothing(self):
        self.create_saved_query(user=self.USER_EDITOR)
        self.assertEqual(0, SavedQuery.objects.filter_for_user(AnonymousUser()).count())

    def test_filter_for_user_pipeline_run_user_only_sees_shared_queries(self):
        # A pipeline run impersonates the workspace, not a person, so it can never
        # be the author of a private query.
        private = self.create_saved_query(
            user=self.USER_EDITOR, visibility=SavedQueryVisibility.PRIVATE
        )
        shared = self.create_saved_query(user=self.USER_EDITOR, name="Shared")

        pipeline_run = MagicMock(PipelineRun)
        pipeline_run.pipeline = MagicMock(Pipeline)
        pipeline_run.pipeline.workspace = self.WORKSPACE
        pipeline_run.pipeline.workspace_id = self.WORKSPACE.id
        visible = set(SavedQuery.objects.filter_for_user(PipelineRunUser(pipeline_run)))

        self.assertIn(shared, visible)
        self.assertNotIn(private, visible)

    def test_update_by_author(self):
        query = self.create_saved_query(user=self.USER_VIEWER)
        query.update_if_has_perm(principal=self.USER_VIEWER, name="Renamed")
        query.refresh_from_db()
        self.assertEqual(query.name, "Renamed")

    def test_update_by_editor(self):
        query = self.create_saved_query(user=self.USER_ADMIN)
        query.update_if_has_perm(principal=self.USER_EDITOR, content="SELECT 2")
        query.refresh_from_db()
        self.assertEqual(query.content, "SELECT 2")

    def test_update_by_viewer_non_author_denied(self):
        query = self.create_saved_query(user=self.USER_EDITOR)
        with self.assertRaises(PermissionDenied):
            query.update_if_has_perm(principal=self.USER_VIEWER, name="Nope")

    def test_update_private_query_by_editor_denied(self):
        query = self.create_saved_query(
            user=self.USER_VIEWER, visibility=SavedQueryVisibility.PRIVATE
        )
        with self.assertRaises(PermissionDenied):
            query.update_if_has_perm(principal=self.USER_EDITOR, name="Nope")

    def test_update_of_a_query_made_private_since_it_was_loaded_denied(self):
        query = self.create_saved_query(user=self.USER_VIEWER)
        stale = SavedQuery.objects.get(id=query.id)
        query.update_if_has_perm(
            principal=self.USER_VIEWER, visibility=SavedQueryVisibility.PRIVATE
        )
        with self.assertRaises(PermissionDenied):
            stale.update_if_has_perm(principal=self.USER_EDITOR, name="Nope")
        query.refresh_from_db()
        self.assertEqual("My query", query.name)

    def test_author_changes_visibility(self):
        query = self.create_saved_query(
            user=self.USER_VIEWER, visibility=SavedQueryVisibility.PRIVATE
        )
        query.update_if_has_perm(
            principal=self.USER_VIEWER, visibility=SavedQueryVisibility.WORKSPACE
        )
        query.refresh_from_db()
        self.assertEqual(SavedQueryVisibility.WORKSPACE, query.visibility)

    def test_editor_cannot_change_visibility_of_shared_query(self):
        query = self.create_saved_query(user=self.USER_ADMIN)
        with self.assertRaises(PermissionDenied):
            query.update_if_has_perm(
                principal=self.USER_EDITOR, visibility=SavedQueryVisibility.PRIVATE
            )
        query.refresh_from_db()
        self.assertEqual(SavedQueryVisibility.WORKSPACE, query.visibility)

    def test_editor_can_edit_shared_query_echoing_current_visibility(self):
        # A client sending the whole object back must not need the author's rights
        # just because `visibility` is part of the payload.
        query = self.create_saved_query(user=self.USER_ADMIN)
        query.update_if_has_perm(
            principal=self.USER_EDITOR,
            name="Renamed",
            visibility=SavedQueryVisibility.WORKSPACE,
        )
        query.refresh_from_db()
        self.assertEqual("Renamed", query.name)

    def test_delete_by_author(self):
        query = self.create_saved_query(user=self.USER_VIEWER)
        query.delete_if_has_perm(principal=self.USER_VIEWER)
        self.assertFalse(SavedQuery.objects.filter(id=query.id).exists())

    def test_delete_by_viewer_non_author_denied(self):
        query = self.create_saved_query(user=self.USER_EDITOR)
        with self.assertRaises(PermissionDenied):
            query.delete_if_has_perm(principal=self.USER_VIEWER)

    def test_delete_private_query_by_editor_denied(self):
        query = self.create_saved_query(
            user=self.USER_VIEWER, visibility=SavedQueryVisibility.PRIVATE
        )
        with self.assertRaises(PermissionDenied):
            query.delete_if_has_perm(principal=self.USER_EDITOR)

    def test_content_is_stored_runnable(self):
        # SQL pasted from a chat or a document carries blanks PostgreSQL rejects.
        # Storing them would keep the query broken every time it is reopened.
        query = SavedQuery.objects.create_if_has_perm(
            self.USER_EDITOR,
            self.WORKSPACE,
            name="Pasted query",
            content="SELECT\u00a0id\u200b FROM demo",
        )
        self.assertEqual("SELECT id FROM demo", query.content)

        query.update_if_has_perm(
            principal=self.USER_EDITOR, content="SELECT\u00a0label FROM demo"
        )
        query.refresh_from_db()
        self.assertEqual("SELECT label FROM demo", query.content)

    def test_slug_generated_from_name(self):
        self.assertEqual("my-query", self.create_saved_query(name="My query").slug)

    def test_slug_suffixed_on_collision(self):
        first = self.create_saved_query(name="My query")
        second = self.create_saved_query(name="My query")
        self.assertEqual("my-query", first.slug)
        self.assertNotEqual(first.slug, second.slug)
        self.assertTrue(second.slug.startswith("my-query-"))

    def test_slug_unchanged_on_rename(self):
        # Web apps address a saved query by slug: a rename must not break them.
        query = self.create_saved_query(name="My query")
        query.update_if_has_perm(principal=self.USER_EDITOR, name="Something else")
        query.refresh_from_db()
        self.assertEqual("my-query", query.slug)

    def test_slug_of_a_deleted_query_is_not_handed_out_again(self):
        # The repository holding a query's history is named after its slug, so the
        # slug stays taken for as long as that history exists - which is forever.
        first = self.create_saved_query(name="My query")
        first.delete()

        second = self.create_saved_query(name="My query")

        self.assertNotEqual(first.slug, second.slug)

    def test_slug_falls_back_when_name_has_nothing_to_slugify(self):
        self.assertEqual("query", self.create_saved_query(name="!@#$%").slug)

    def test_slug_unique_across_workspaces(self):
        # The slug identifies a saved query on its own, so the same name in
        # another workspace has to be suffixed rather than reused.
        first = self.create_saved_query(user=self.USER_ADMIN, workspace=self.WORKSPACE)
        second = self.create_saved_query(
            user=self.USER_ADMIN, workspace=self.WORKSPACE_2
        )
        self.assertNotEqual(first.slug, second.slug)
        self.assertTrue(second.slug.startswith(f"{first.slug}-"))

    def test_slug_generation_gives_up_instead_of_looping(self):
        # Only a slugify that ignores the suffix can collide every time; a real
        # run varies it and settles on the first or second attempt.
        self.create_saved_query(name="My query")

        with (
            patch("hexa.data_studio.models.slugify", return_value="my-query"),
            self.assertRaises(RuntimeError),
        ):
            self.create_saved_query(name="My query")

    def test_content_keeps_literals_verbatim(self):
        # PostgreSQL accepts any character inside a literal, so an exotic blank
        # there is data the user meant to write.
        content = "SELECT 'a\u00a0b' AS x"
        query = SavedQuery.objects.create_if_has_perm(
            self.USER_EDITOR, self.WORKSPACE, name="Literal query", content=content
        )
        self.assertEqual(content, query.content)


class SavedQueryPublicVisibilityTest(SavedQueryTestMixin, TestCase):
    def test_author_creates_a_public_query(self):
        query = self.create_saved_query(
            user=self.USER_EDITOR, visibility=SavedQueryVisibility.PUBLIC
        )
        self.assertTrue(query.is_public)

    def test_viewer_cannot_create_a_public_query(self):
        # A read-only role must not hand what it reads to anyone on the internet.
        with self.assertRaises(PermissionDenied):
            self.create_saved_query(
                user=self.USER_VIEWER, visibility=SavedQueryVisibility.PUBLIC
            )
        self.assertFalse(SavedQuery.objects.exists())

    def test_viewer_cannot_share_their_own_query_publicly(self):
        query = self.create_saved_query(user=self.USER_VIEWER)
        with self.assertRaises(PermissionDenied):
            query.update_if_has_perm(
                principal=self.USER_VIEWER, visibility=SavedQueryVisibility.PUBLIC
            )

    def test_workspace_admin_shares_a_workspace_query_publicly(self):
        query = self.create_saved_query(user=self.USER_VIEWER)
        query.update_if_has_perm(
            principal=self.USER_ADMIN, visibility=SavedQueryVisibility.PUBLIC
        )
        query.refresh_from_db()
        self.assertEqual(SavedQueryVisibility.PUBLIC, query.visibility)

    def test_editor_cannot_share_publicly(self):
        query = self.create_saved_query(user=self.USER_VIEWER)
        with self.assertRaises(PermissionDenied):
            query.update_if_has_perm(
                principal=self.USER_EDITOR, visibility=SavedQueryVisibility.PUBLIC
            )

    def test_workspace_admin_takes_a_public_query_back_to_the_workspace(self):
        query = self.create_saved_query(
            user=self.USER_EDITOR, visibility=SavedQueryVisibility.PUBLIC
        )
        query.update_if_has_perm(
            principal=self.USER_ADMIN, visibility=SavedQueryVisibility.WORKSPACE
        )
        query.refresh_from_db()
        self.assertEqual(SavedQueryVisibility.WORKSPACE, query.visibility)

    def test_only_the_author_makes_a_public_query_private(self):
        # Anyone else would hand the query to its author and lose it themselves.
        query = self.create_saved_query(
            user=self.USER_EDITOR, visibility=SavedQueryVisibility.PUBLIC
        )
        with self.assertRaises(PermissionDenied):
            query.update_if_has_perm(
                principal=self.USER_ADMIN, visibility=SavedQueryVisibility.PRIVATE
            )
        query.update_if_has_perm(
            principal=self.USER_EDITOR, visibility=SavedQueryVisibility.PRIVATE
        )
        query.refresh_from_db()
        self.assertEqual(SavedQueryVisibility.PRIVATE, query.visibility)

    def _published_by_admin(self, author, content="SELECT {{ a }}"):
        query = self.create_saved_query(
            user=author,
            content=content,
            parameters=[{"name": "a", "type": "INTEGER"}],
        )
        query.update_if_has_perm(
            principal=self.USER_ADMIN, visibility=SavedQueryVisibility.PUBLIC
        )
        return query

    def test_viewer_author_cannot_change_the_sql_of_a_public_query(self):
        query = self._published_by_admin(self.USER_VIEWER)
        with self.assertRaises(PermissionDenied):
            query.update_if_has_perm(
                principal=self.USER_VIEWER, content="SELECT * FROM secrets"
            )
        query.refresh_from_db()
        self.assertEqual("SELECT {{ a }}", query.content)

    def test_viewer_author_cannot_change_the_parameters_of_a_public_query(self):
        query = self._published_by_admin(self.USER_VIEWER)
        with self.assertRaises(PermissionDenied):
            query.update_if_has_perm(
                principal=self.USER_VIEWER,
                parameters=[{"name": "a", "type": "STRING"}],
            )
        query.refresh_from_db()
        self.assertEqual("INTEGER", query.parameters[0]["type"])

    def test_viewer_author_still_edits_the_details_of_a_public_query(self):
        query = self._published_by_admin(self.USER_VIEWER)
        query.update_if_has_perm(
            principal=self.USER_VIEWER, name="Renamed", description="New"
        )
        query.refresh_from_db()
        self.assertEqual(("Renamed", "New"), (query.name, query.description))

    def test_echoing_the_sql_of_a_public_query_is_not_a_change(self):
        query = self._published_by_admin(self.USER_VIEWER)
        query.update_if_has_perm(
            principal=self.USER_VIEWER,
            name="Renamed",
            content=query.content,
            parameters=query.parameters,
        )
        query.refresh_from_db()
        self.assertEqual("Renamed", query.name)

    def test_non_author_editor_cannot_change_the_sql_of_a_public_query(self):
        query = self._published_by_admin(self.USER_VIEWER)
        with self.assertRaises(PermissionDenied):
            query.update_if_has_perm(principal=self.USER_EDITOR, content="SELECT 2")

    def test_demoted_author_cannot_change_the_sql_of_their_public_query(self):
        query = self.create_saved_query(
            user=self.USER_EDITOR, visibility=SavedQueryVisibility.PUBLIC
        )
        WorkspaceMembership.objects.filter(
            workspace=self.WORKSPACE, user=self.USER_EDITOR
        ).update(role=WorkspaceMembershipRole.VIEWER)
        with self.assertRaises(PermissionDenied):
            query.update_if_has_perm(principal=self.USER_EDITOR, content="SELECT 2")

    def test_those_who_may_share_change_the_sql_of_a_public_query(self):
        query = self._published_by_admin(self.USER_EDITOR)
        query.update_if_has_perm(principal=self.USER_EDITOR, content="SELECT 2")
        query.update_if_has_perm(principal=self.USER_ADMIN, content="SELECT 3")
        query.refresh_from_db()
        self.assertEqual("SELECT 3", query.content)

    def test_author_changes_the_sql_while_making_a_public_query_private(self):
        query = self._published_by_admin(self.USER_VIEWER)
        query.update_if_has_perm(
            principal=self.USER_VIEWER,
            visibility=SavedQueryVisibility.PRIVATE,
            content="SELECT 2",
        )
        query.refresh_from_db()
        self.assertEqual(
            (SavedQueryVisibility.PRIVATE, "SELECT 2"),
            (query.visibility, query.content),
        )

    def test_refused_sql_change_records_no_version(self):
        query = self._published_by_admin(self.USER_VIEWER)
        with (
            patch.object(SavedQuery, "commit_version") as commit_version,
            self.assertRaises(PermissionDenied),
        ):
            query.update_if_has_perm(principal=self.USER_VIEWER, content="SELECT 2")
        commit_version.assert_not_called()

    def test_filter_for_user_keeps_public_queries_to_their_workspace(self):
        # Only the permalink lookups reach public queries from outside (see schema.py)
        public = self.create_saved_query(
            name="public", visibility=SavedQueryVisibility.PUBLIC
        )
        shared = self.create_saved_query(name="shared")

        for user in [AnonymousUser(), self.USER_OUTSIDER]:
            self.assertFalse(SavedQuery.objects.filter_for_user(user).exists())
        self.assertEqual(
            {public, shared},
            set(SavedQuery.objects.filter_for_user(self.USER_VIEWER)),
        )


class SavedQueryAuthorDeletionTest(SavedQueryTestMixin, TestCase):
    """What saved queries survive the deletion of the account that wrote them.

    Deletion is exercised through `User.delete()` rather than by calling the handler
    directly: it is the ORM wiring - not the partitioning - that decides whether the
    Django admin, a shell or a cascade all get the same behaviour.
    """

    def _create_private(self, user, **kwargs):
        return self.create_saved_query(
            user=user, visibility=SavedQueryVisibility.PRIVATE, **kwargs
        )

    def test_private_queries_go_with_their_author(self):
        query = self._create_private(self.USER_VIEWER)

        self.USER_VIEWER.delete()

        self.assertFalse(SavedQuery.objects.filter(id=query.id).exists())

    def test_a_private_query_is_kept_soft_deleted(self):
        # Its slug names the repository holding its history, so the row stays to hold
        # the slug rather than releasing it to the next query of that name.
        query = self._create_private(self.USER_VIEWER)

        self.USER_VIEWER.delete()

        query.refresh_from_db()
        self.assertTrue(query.is_deleted)
        self.assertIsNone(query.created_by)

    def test_shared_queries_outlive_their_author(self):
        # Colleagues, and the webapps and pipelines built on a shared query, must not
        # lose it because its author left.
        query = self.create_saved_query(user=self.USER_EDITOR)

        self.USER_EDITOR.delete()

        query.refresh_from_db()
        self.assertIsNone(query.created_by)

    def test_only_the_deleted_authors_queries_are_affected(self):
        deleted_author_query = self._create_private(self.USER_VIEWER, name="Theirs")
        other_query = self._create_private(self.USER_EDITOR, name="Mine")

        self.USER_VIEWER.delete()

        self.assertEqual(
            [other_query], list(SavedQuery.objects.filter(id=other_query.id))
        )
        self.assertFalse(SavedQuery.objects.filter(id=deleted_author_query.id).exists())

    def test_bulk_deletion_splits_a_mixed_batch(self):
        # Deleting from the Django admin deletes a queryset of users at once, so the
        # handler gets both authors' queries in a single batch.
        private_query = self._create_private(self.USER_VIEWER)
        shared_query = self.create_saved_query(user=self.USER_EDITOR)

        User.objects.filter(id__in=[self.USER_VIEWER.id, self.USER_EDITOR.id]).delete()

        self.assertFalse(SavedQuery.objects.filter(id=private_query.id).exists())
        shared_query.refresh_from_db()
        self.assertIsNone(shared_query.created_by)

    def test_policy_applies_in_every_workspace(self):
        query = self._create_private(self.USER_ADMIN, workspace=self.WORKSPACE)
        query_2 = self._create_private(self.USER_ADMIN, workspace=self.WORKSPACE_2)

        self.USER_ADMIN.delete()

        self.assertFalse(
            SavedQuery.objects.filter(id__in=[query.id, query_2.id]).exists()
        )

    def test_author_without_queries(self):
        self.USER_VIEWER.delete()

        self.assertFalse(User.objects.filter(id=self.USER_VIEWER.id).exists())

    def test_orphaned_shared_query_stays_visible_to_members(self):
        query = self.create_saved_query(user=self.USER_EDITOR)

        self.USER_EDITOR.delete()

        self.assertEqual(
            [query], list(SavedQuery.objects.filter_for_user(self.USER_ADMIN))
        )

    def test_workspace_deletion_removes_every_query(self):
        # The workspace cascade is unconditional - a private query is not kept alive by
        # the workspace it belonged to disappearing - and it is a hard delete: the
        # database cascade never reaches a model method. That releases the slugs, the
        # one path that still does (see `hexa/git` README).
        private_query = self._create_private(
            self.USER_ADMIN, workspace=self.WORKSPACE_2
        )
        shared_query = self.create_saved_query(
            user=self.USER_ADMIN, workspace=self.WORKSPACE_2, name="Shared"
        )

        self.WORKSPACE_2.delete()

        self.assertFalse(
            SavedQuery.all_objects.filter(
                id__in=[private_query.id, shared_query.id]
            ).exists()
        )

    def test_private_query_cannot_lose_its_author(self):
        # Nothing can read an author-less private query, so the database refuses to
        # store one rather than let it linger invisible.
        query = self._create_private(self.USER_VIEWER)

        with self.assertRaises(IntegrityError), transaction.atomic():
            SavedQuery.objects.filter(id=query.id).update(created_by=None)

    def test_the_admin_announces_what_the_deletion_touches(self):
        # The confirmation page is the whole UI of this feature - user deletion has no
        # mutation - so what the collector reports is what the person about to delete
        # an account gets to see.
        query = self._create_private(self.USER_VIEWER)
        collector = NestedObjects(using=router.db_for_write(User))

        collector.collect([self.USER_VIEWER])

        self.assertIn(
            query, collector.field_updates[(SavedQuery.created_by.field, None)][0]
        )


class SavedQueryMembershipRemovalTest(SavedQueryTestMixin, TestCase):
    """Losing access to a workspace is not losing the query.

    Nothing deletes saved queries when a membership goes away, and these tests pin
    that absence rather than any code: `hexa.pipelines.signals` already hangs a
    `post_delete` receiver on WorkspaceMembership to clean up after a departing
    member, which is exactly where someone would reach for saved queries next.
    """

    def _revoke_membership(self, user):
        WorkspaceMembership.objects.get(workspace=self.WORKSPACE, user=user).delete()

    def test_private_query_is_hidden_not_deleted(self):
        query = self.create_saved_query(
            user=self.USER_VIEWER, visibility=SavedQueryVisibility.PRIVATE
        )

        self._revoke_membership(self.USER_VIEWER)

        query.refresh_from_db()
        self.assertEqual(self.USER_VIEWER, query.created_by)
        self.assertFalse(
            SavedQuery.objects.filter_for_user(self.USER_VIEWER)
            .filter(id=query.id)
            .exists()
        )

    def test_rejoining_the_workspace_brings_the_query_back(self):
        query = self.create_saved_query(
            user=self.USER_VIEWER, visibility=SavedQueryVisibility.PRIVATE
        )

        self._revoke_membership(self.USER_VIEWER)
        # Pinned in the middle, not just at the end: "brings the query back" would
        # hold trivially if revoking the membership had never hidden it.
        self.assertEqual([], list(SavedQuery.objects.filter_for_user(self.USER_VIEWER)))

        WorkspaceMembership.objects.create(
            workspace=self.WORKSPACE,
            user=self.USER_VIEWER,
            role=WorkspaceMembershipRole.VIEWER,
        )

        self.assertEqual(
            [query], list(SavedQuery.objects.filter_for_user(self.USER_VIEWER))
        )

    def test_a_hidden_query_still_goes_with_its_deleted_author(self):
        # The half of the promise that survives the other one: a query kept through a
        # membership change is not thereby kept forever.
        query = self.create_saved_query(
            user=self.USER_VIEWER, visibility=SavedQueryVisibility.PRIVATE
        )
        self._revoke_membership(self.USER_VIEWER)

        self.USER_VIEWER.delete()

        self.assertFalse(SavedQuery.objects.filter(id=query.id).exists())


class QueryLogModelTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.USER_SUPERUSER = User.objects.create_user(
            "superuser@bluesquarehub.com", "superuserpassword", is_superuser=True
        )
        cls.USER_MEMBER = User.objects.create_user(
            "member@bluesquarehub.com", "memberpassword"
        )
        cls.USER_OUTSIDER = User.objects.create_user(
            "outsider@bluesquarehub.com", "outsiderpassword"
        )
        cls.WORKSPACE_1 = create_workspace(
            cls.USER_SUPERUSER,
            name="Workspace 1",
            description="First workspace",
            countries=[],
        )
        cls.WORKSPACE_2 = create_workspace(
            cls.USER_SUPERUSER,
            name="Workspace 2",
            description="Second workspace",
            countries=[],
        )
        WorkspaceMembership.objects.create(
            user=cls.USER_MEMBER,
            workspace=cls.WORKSPACE_1,
            role=WorkspaceMembershipRole.VIEWER,
        )
        cls.LOG_WS1_MEMBER = QueryLog.objects.create(
            workspace=cls.WORKSPACE_1,
            user=cls.USER_MEMBER,
            query="SELECT 1",
            status=QueryLog.Status.SUCCESS,
            result_code="00000",
            target="workspace_database",
        )
        cls.LOG_WS1_OTHER_USER = QueryLog.objects.create(
            workspace=cls.WORKSPACE_1,
            user=cls.USER_SUPERUSER,
            query="SELECT 2",
            status=QueryLog.Status.ERROR,
            result_code="42601",
            target="workspace_database",
        )
        cls.LOG_WS2 = QueryLog.objects.create(
            workspace=cls.WORKSPACE_2,
            user=cls.USER_SUPERUSER,
            query="SELECT 3",
            status=QueryLog.Status.SUCCESS,
            result_code="00000",
            target="workspace_database",
        )

    def test_filter_for_user_member_sees_own_workspace_logs(self):
        # Members see all logs of their workspaces, not only their own queries
        self.assertEqual(
            {self.LOG_WS1_MEMBER, self.LOG_WS1_OTHER_USER},
            set(QueryLog.objects.filter_for_user(self.USER_MEMBER)),
        )

    def test_filter_for_user_outsider_sees_nothing(self):
        self.assertEqual(
            0, QueryLog.objects.filter_for_user(self.USER_OUTSIDER).count()
        )

    def test_filter_for_user_anonymous_sees_nothing(self):
        self.assertEqual(0, QueryLog.objects.filter_for_user(AnonymousUser()).count())

    def test_filter_for_user_superuser_sees_everything(self):
        self.assertEqual(
            3, QueryLog.objects.filter_for_user(self.USER_SUPERUSER).count()
        )

    def test_filter_for_user_pipeline_run_user_sees_its_workspace_logs(self):
        pipeline_run = MagicMock(PipelineRun)
        pipeline_run.pipeline = MagicMock(Pipeline)
        pipeline_run.pipeline.workspace = self.WORKSPACE_1
        pipeline_run.pipeline.workspace_id = self.WORKSPACE_1.id
        pipeline_user = PipelineRunUser(pipeline_run)

        self.assertEqual(
            {self.LOG_WS1_MEMBER, self.LOG_WS1_OTHER_USER},
            set(QueryLog.objects.filter_for_user(pipeline_user)),
        )

    def test_log_survives_user_deletion(self):
        # The audit trail must be kept even after the author is deleted
        self.USER_MEMBER.delete()
        self.LOG_WS1_MEMBER.refresh_from_db()
        self.assertIsNone(self.LOG_WS1_MEMBER.user)

    def test_workspace_deletion_removes_logs(self):
        self.WORKSPACE_2.delete()
        self.assertFalse(QueryLog.objects.filter(id=self.LOG_WS2.id).exists())
