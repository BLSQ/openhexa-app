from django.db import migrations

import hexa.user_management.models


class Migration(migrations.Migration):
    dependencies = [
        ("user_management", "0046_invitation_language"),
        ("workspaces", "0070_backfill_bucket_cors_range_headers"),
    ]

    operations = [
        migrations.CreateModel(
            name="WorkspaceTokenUser",
            fields=[],
            options={
                "proxy": True,
                "indexes": [],
                "constraints": [],
            },
            bases=(
                "user_management.user",
                hexa.user_management.models.WorkspaceTokenPrincipal,
            ),
            managers=[
                ("objects", hexa.user_management.models.UserManager()),
            ],
        ),
    ]
