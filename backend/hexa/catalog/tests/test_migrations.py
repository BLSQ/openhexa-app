import uuid

from django.contrib.admin.models import CHANGE, LogEntry
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.db import connection
from django.db.migrations.exceptions import IrreversibleError
from django.db.migrations.executor import MigrationExecutor
from django.db.migrations.recorder import MigrationRecorder

from hexa.catalog.models import Index, IndexPermission
from hexa.core.test import TestCase
from hexa.user_management.models import Team, User

ACCESSMOD_TABLES = [
    f"connector_accessmod_{model}"
    for model in (
        "accessibilityanalysis",
        "accessmodprofile",
        "accessrequest",
        "analysis",
        "file",
        "fileset",
        "filesetrole",
        "fileupload",
        "geographiccoverageanalysis",
        "project",
        "projectpermission",
        "validatefilesetjob",
        "zonalstatisticsanalysis",
    )
]


class DropAccessmodTest(TestCase):
    """Run the real migration, with the historical models, on a database that still has AccessMod."""

    NODE = ("catalog", "0024_drop_accessmod")

    @classmethod
    def setUpTestData(cls):
        cls.USER = User.objects.create_user("admin@openhexa.org", "password")

    def setUp(self):
        super().setUp()
        self.executor = MigrationExecutor(connection)
        self.migration = self.executor.loader.get_migration(*self.NODE)
        self.state_before = self.executor.loader.project_state(self.NODE, at_end=False)

    def create_accessmod_tables(self):
        with connection.cursor() as cursor:
            for table in ACCESSMOD_TABLES:
                cursor.execute(f"CREATE TABLE {table} (id uuid PRIMARY KEY)")
            # Projects and filesets reference each other, as they did in the app
            cursor.execute(
                "ALTER TABLE connector_accessmod_fileset ADD project_id uuid "
                "REFERENCES connector_accessmod_project (id)"
            )
            cursor.execute(
                "ALTER TABLE connector_accessmod_project ADD dem_id uuid "
                "REFERENCES connector_accessmod_fileset (id)"
            )

    def create_references(self, app_label):
        """Create one row of each kind that can point to a model of the app."""
        content_type = ContentType.objects.create(app_label=app_label, model="fileset")
        index = Index.objects.create(content_type=content_type, object_id=uuid.uuid4())
        return {
            "content_type": content_type,
            "index": index,
            "index_permission": IndexPermission.objects.create(
                index=index,
                team=Team.objects.create(name=app_label),
                permission_type=content_type,
                permission_id=uuid.uuid4(),
            ),
            "permission": Permission.objects.create(
                content_type=content_type, codename="view_fileset", name="Can view"
            ),
            "log_entry": LogEntry.objects.create(
                user=self.USER, content_type=content_type, action_flag=CHANGE
            ),
        }

    def remaining(self, references):
        return {
            name
            for name, instance in references.items()
            if type(instance).objects.filter(pk=instance.pk).exists()
        }

    def test_accessmod_is_removed_and_the_rest_is_kept(self):
        self.create_accessmod_tables()
        accessmod = self.create_references("connector_accessmod")
        other = self.create_references("other_app")
        recorder = MigrationRecorder(connection)
        recorder.record_applied("connector_accessmod", "0001_initial")
        recorder.record_applied("other_app", "0001_initial")

        self.executor.apply_migration(self.state_before, self.migration)

        self.assertFalse(
            set(ACCESSMOD_TABLES) & set(connection.introspection.table_names())
        )
        self.assertEqual({"log_entry"}, self.remaining(accessmod))
        accessmod["log_entry"].refresh_from_db()
        self.assertIsNone(accessmod["log_entry"].content_type_id)
        self.assertEqual(set(other), self.remaining(other))
        other["log_entry"].refresh_from_db()
        self.assertEqual(other["content_type"], other["log_entry"].content_type)
        applied = recorder.applied_migrations()
        self.assertNotIn(("connector_accessmod", "0001_initial"), applied)
        self.assertIn(("other_app", "0001_initial"), applied)

    def test_it_runs_on_a_database_that_never_had_accessmod(self):
        self.executor.apply_migration(self.state_before, self.migration)

    def test_it_cannot_be_reversed(self):
        with self.assertRaises(IrreversibleError):
            self.executor.unapply_migration(self.state_before, self.migration)
