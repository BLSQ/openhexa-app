from unittest.mock import patch

from django.db import DatabaseError
from django.test import TransactionTestCase
from psycopg2 import OperationalError, sql
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

from hexa.core.test.migrator import Migrator
from hexa.databases.api import get_database_connection
from hexa.databases.utils import (
    get_workspace_database_connection,
    get_workspace_database_ro_connection,
)
from hexa.files import storage
from hexa.user_management.models import User
from hexa.workspaces.models import Workspace
from hexa.workspaces.tests.testutils import create_workspace


class Migration0069Test(TransactionTestCase):
    migrate_from = ("workspaces", "0068_workspace_ai_enabled")
    migrate_to = ("workspaces", "0069_rotate_workspace_database_passwords")

    def setUp(self):
        storage.reset()
        self.migrator = Migrator()
        self.user = User.objects.create_user(
            "migration-test@example.com", "password", is_superuser=True
        )
        self.workspace = create_workspace(
            self.user, name="Rotated WS", description="", provision_db_on=self
        )
        self.old_passwords = (
            self.workspace.db_password,
            self.workspace.db_ro_password,
        )
        self.migrator.migrate(*self.migrate_from)

    def _connect_with_old_passwords(self):
        for role, password in zip(
            (self.workspace.db_name, self.workspace.db_ro_username),
            self.old_passwords,
        ):
            with self.assertRaises(OperationalError):
                get_database_connection(
                    self.workspace.db_name, user=role, password=password
                )

    def test_migration_rotates_both_passwords(self):
        self.migrator.migrate(*self.migrate_to)

        workspace = Workspace.objects.get(pk=self.workspace.pk)
        self.assertNotEqual(workspace.db_password, self.old_passwords[0])
        self.assertNotEqual(workspace.db_ro_password, self.old_passwords[1])
        self.assertNotEqual(workspace.db_password, workspace.db_ro_password)
        get_workspace_database_connection(workspace).close()
        get_workspace_database_ro_connection(workspace).close()
        self._connect_with_old_passwords()

    def test_migration_fails_and_keeps_passwords_when_storing_fails(self):
        with (
            patch(
                "django.db.models.query.QuerySet.update",
                side_effect=DatabaseError("boom"),
            ),
            self.assertRaises(RuntimeError),
        ):
            self.migrator.migrate(*self.migrate_to)

        workspace = Workspace.objects.get(pk=self.workspace.pk)
        self.assertEqual(workspace.db_password, self.old_passwords[0])
        self.assertEqual(workspace.db_ro_password, self.old_passwords[1])
        get_workspace_database_connection(workspace).close()
        get_workspace_database_ro_connection(workspace).close()

    def test_migration_skips_a_missing_role(self):
        ro_role = self.workspace.db_ro_username
        renamed_role = f"{self.workspace.db_name}_renamed"
        self._rename_role(ro_role, renamed_role)
        # The database cleanup drops the read-only role by its original name.
        self.addCleanup(self._rename_role, renamed_role, ro_role)

        self.migrator.migrate(*self.migrate_to)

        workspace = Workspace.objects.get(pk=self.workspace.pk)
        self.assertNotEqual(workspace.db_password, self.old_passwords[0])
        get_workspace_database_connection(workspace).close()

    def _rename_role(self, role, new_role):
        conn = get_database_connection(self.workspace.db_name)
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        with conn.cursor() as cursor:
            cursor.execute(
                sql.SQL("ALTER ROLE {role} RENAME TO {new_role}").format(
                    role=sql.Identifier(role), new_role=sql.Identifier(new_role)
                )
            )
        conn.close()
