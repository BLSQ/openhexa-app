from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("workspaces", "0071_workspacetokenuser"),
    ]

    operations = [
        migrations.AddField(
            model_name="workspacetokenusage",
            name="owner_has_access",
            field=models.BooleanField(
                help_text="Whether the token's owner has access to a workspace the request was blocked from: likely a script to fix if so, probing if not.",
                null=True,
            ),
        ),
        migrations.AlterField(
            model_name="workspacetokenusage",
            name="verdict",
            field=models.CharField(
                choices=[
                    ("IN_SCOPE", "In scope"),
                    ("CROSS_REACHABLE", "Reachable from the token's workspace"),
                    ("OUT_OF_SCOPE", "Out of scope"),
                    ("BLOCKED", "Blocked"),
                ],
                max_length=20,
            ),
        ),
    ]
