import secrets

import psycopg2
from django.conf import settings
from django.db import migrations, transaction
from psycopg2 import sql

PASSWORD_CHARS = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def make_random_password():
    return "".join(secrets.choice(PASSWORD_CHARS) for _ in range(16))


def rotate_workspace_database_passwords(apps, schema_editor):
    """
    Give the read-write and read-only database roles of every workspace a new password.

    For each workspace the role changes and the stored passwords are committed
    together: a failure rolls both back, leaving that workspace on its previous
    passwords, and is reported without stopping the others.

    Pipeline runs and notebook servers started before the migration keep the old
    passwords in their environment and must be restarted to reconnect.
    """
    Workspace = apps.get_model("workspaces", "Workspace")

    conn = psycopg2.connect(
        host=settings.WORKSPACES_DATABASE_HOST,
        port=settings.WORKSPACES_DATABASE_PORT,
        dbname=settings.WORKSPACES_DATABASE_DEFAULT_DB,
        user=settings.WORKSPACES_DATABASE_ROLE,
        password=settings.WORKSPACES_DATABASE_PASSWORD,
    )
    rotated = 0
    failed = []
    try:
        # values_list skips decrypting the current passwords, which may no longer
        # be readable after an ENCRYPTION_KEY rotation.
        workspaces = list(Workspace.objects.values_list("pk", "db_name"))
        for pk, db_name in workspaces:
            passwords = {
                "db_password": make_random_password(),
                "db_ro_password": make_random_password(),
            }
            try:
                with transaction.atomic(), conn.cursor() as cursor:
                    for role, password in (
                        (db_name, passwords["db_password"]),
                        (f"{db_name}_ro", passwords["db_ro_password"]),
                    ):
                        cursor.execute(
                            sql.SQL(
                                "ALTER ROLE {role} WITH PASSWORD {password}"
                            ).format(
                                role=sql.Identifier(role),
                                password=sql.Literal(password),
                            )
                        )
                    Workspace.objects.filter(pk=pk).update(**passwords)
                    conn.commit()
                rotated += 1
            except Exception as exc:
                conn.rollback()
                failed.append(db_name)
                print(f"[0069] Failed on workspace {pk} ({db_name}): {exc}")
    finally:
        conn.close()

    print(
        f"[0069] Done. Rotated database passwords for {rotated}/{len(workspaces)} workspace(s)."
    )
    if failed:
        print(f"[0069] {len(failed)} failed: {', '.join(failed)}")


class Migration(migrations.Migration):
    # Each workspace must be committed on its own: rolling back the stored
    # passwords of workspaces whose roles were already changed would lock them out.
    atomic = False

    dependencies = [
        ("workspaces", "0068_workspace_ai_enabled"),
    ]

    operations = [
        migrations.RunPython(
            rotate_workspace_database_passwords,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
