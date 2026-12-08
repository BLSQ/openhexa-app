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
    together: a failure rolls both back and leaves that workspace on its previous
    passwords. The migration then raises once every workspace has been tried, so
    that it stays unapplied and can be run again; workspaces already rotated
    simply get new passwords once more.

    Pipeline runs and notebook servers started before the migration keep the old
    passwords in their environment and must be restarted to reconnect.
    """
    Workspace = apps.get_model("workspaces", "Workspace")

    # values_list skips decrypting the current passwords, which may no longer
    # be readable after an ENCRYPTION_KEY rotation.
    workspaces = list(Workspace.objects.values_list("pk", "db_name"))
    if not workspaces:
        return

    conn = psycopg2.connect(
        host=settings.WORKSPACES_DATABASE_HOST,
        port=settings.WORKSPACES_DATABASE_PORT,
        dbname=settings.WORKSPACES_DATABASE_DEFAULT_DB,
        user=settings.WORKSPACES_DATABASE_ROLE,
        password=settings.WORKSPACES_DATABASE_PASSWORD,
    )
    rotated = 0
    missing_roles = []
    failed = []
    out_of_sync = []
    try:
        for pk, db_name in workspaces:
            passwords = {
                "db_password": make_random_password(),
                "db_ro_password": make_random_password(),
            }
            roles_committed = False
            try:
                with conn.cursor() as cursor:
                    for role, password in (
                        (db_name, passwords["db_password"]),
                        (f"{db_name}_ro", passwords["db_ro_password"]),
                    ):
                        cursor.execute(
                            "SELECT 1 FROM pg_roles WHERE rolname = %s", [role]
                        )
                        # A role that does not exist has no password to rotate,
                        # and failing on it would block the migration for good.
                        if cursor.fetchone() is None:
                            missing_roles.append(role)
                            continue
                        cursor.execute(
                            sql.SQL(
                                "ALTER ROLE {role} WITH PASSWORD {password}"
                            ).format(
                                role=sql.Identifier(role),
                                password=sql.Literal(password),
                            )
                        )
                with transaction.atomic():
                    Workspace.objects.filter(pk=pk).update(**passwords)
                    conn.commit()
                    roles_committed = True
                rotated += 1
            except Exception as exc:
                print(f"[0069] Failed on workspace {pk} ({db_name}): {exc}")
                if not roles_committed:
                    conn.rollback()
                    failed.append(db_name)
                    continue
                # The roles changed but storing their passwords failed: store
                # them again, as the workspace is locked out otherwise.
                try:
                    Workspace.objects.filter(pk=pk).update(**passwords)
                    rotated += 1
                except Exception as retry_exc:
                    out_of_sync.append(db_name)
                    print(f"[0069] Retry failed on workspace {pk}: {retry_exc}")
    finally:
        conn.close()

    print(
        f"[0069] Rotated database passwords for {rotated}/{len(workspaces)} workspace(s)."
    )
    if missing_roles:
        print(
            f"[0069] {len(missing_roles)} role(s) do not exist: {', '.join(missing_roles)}"
        )
    if out_of_sync:
        print(
            f"[0069] {len(out_of_sync)} workspace(s) have new role passwords that "
            f"could not be stored: {', '.join(out_of_sync)}"
        )
    if failed or out_of_sync:
        raise RuntimeError(
            "Database passwords were not rotated for: "
            f"{', '.join(failed + out_of_sync)}. Run the migration again."
        )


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
