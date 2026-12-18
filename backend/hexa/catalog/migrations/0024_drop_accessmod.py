"""Drop what the removed ``connector_accessmod`` app left in the database.

This lives in the catalog because Django does not run the migrations of an app
that is no longer installed. It is irreversible on purpose: the data is only
recoverable from a backup.
"""

from django.db import migrations

APP_LABEL = "connector_accessmod"

# A single statement, as the tables reference each other. No CASCADE, so that an
# unexpected reference from another table stops the migration.
DROP_TABLES = """
DROP TABLE IF EXISTS
    connector_accessmod_accessibilityanalysis,
    connector_accessmod_accessmodprofile,
    connector_accessmod_accessrequest,
    connector_accessmod_analysis,
    connector_accessmod_file,
    connector_accessmod_fileset,
    connector_accessmod_filesetrole,
    connector_accessmod_fileupload,
    connector_accessmod_geographiccoverageanalysis,
    connector_accessmod_project,
    connector_accessmod_projectpermission,
    connector_accessmod_validatefilesetjob,
    connector_accessmod_zonalstatisticsanalysis;
"""


def delete_content_types(apps, schema_editor):
    """Delete the app's content types, and by cascade its catalog indexes and permissions.

    Admin log entries are kept, without their content type.
    """
    ContentType = apps.get_model("contenttypes", "ContentType")
    ContentType.objects.filter(app_label=APP_LABEL).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0023_rename_datasourcessyncjob_datasourcesworkjob_and_more"),
        # Deleting the content types only updates the models of the migration state
        ("admin", "0003_logentry_add_action_flag_choices"),
        ("auth", "0012_alter_user_first_name_max_length"),
        ("contenttypes", "0002_remove_content_type_name"),
        # Renames the table linking users to permissions, which the deletion cleans up
        ("user_management", "0012_rename_identity_tables"),
    ]

    operations = [
        migrations.RunSQL(DROP_TABLES),
        migrations.RunPython(delete_content_types),
        # Without this, checking out a version that still has the app would not
        # recreate its tables.
        migrations.RunSQL(
            "DELETE FROM django_migrations WHERE app = 'connector_accessmod';"
        ),
    ]
