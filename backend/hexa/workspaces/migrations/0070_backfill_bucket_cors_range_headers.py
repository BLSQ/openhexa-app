import logging

from django.conf import settings
from django.db import migrations

from hexa.files import storage
from hexa.files.backends.base import SupportsBucketCors

logger = logging.getLogger(__name__)


def backfill_bucket_cors(apps, schema_editor):
    """Re-apply the storage backend CORS policy to every workspace bucket and to the datasets
    bucket, so that existing S3 buckets expose the headers range readers need (HEXA-1834).
    """
    if not isinstance(storage, SupportsBucketCors):
        return

    Workspace = apps.get_model("workspaces", "Workspace")
    bucket_names = list(
        Workspace.objects.exclude(bucket_name__isnull=True)
        .exclude(bucket_name="")
        .values_list("bucket_name", flat=True)
    )
    if settings.WORKSPACE_DATASETS_BUCKET:
        bucket_names.append(settings.WORKSPACE_DATASETS_BUCKET)

    failed = []
    for bucket_name in bucket_names:
        try:
            storage.set_bucket_cors(bucket_name)
        except Exception as exc:
            failed.append(bucket_name)
            logger.warning("[0070] Skipping %s: %s", bucket_name, exc)

    # Same as 0064: a CORS policy is not a schema invariant, so a failure must never
    # block the upgrade.
    if failed:
        logger.warning(
            "[0070] CORS backfill failed for %s/%s buckets. Check the storage "
            "credentials and that the role is allowed to update bucket "
            "configuration.",
            len(failed),
            len(bucket_names),
        )


class Migration(migrations.Migration):
    atomic = False

    dependencies = [
        ("workspaces", "0069_rotate_workspace_database_passwords"),
    ]

    operations = [
        migrations.RunPython(
            backfill_bucket_cors,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
