"""Re-encrypt every EncryptedTextField value with the current ENCRYPTION_KEY.

Key rotation procedure: set ENCRYPTION_KEY to the new key and
ENCRYPTION_KEY_FALLBACKS to the retired one, restart every process, run this
command, check that ``--dry-run`` reports nothing left to rotate, then remove the
fallback.

Processes still running with only the retired key cannot read values written
with the new one. To avoid that during a rolling deploy, first roll out the new
key as a fallback of the retired one, then swap them.
"""

from cryptography.fernet import Fernet, InvalidToken
from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import models
from django.db.models.functions import Cast

from hexa.core.models.cryptography import EncryptedTextField, get_fernet


class Command(BaseCommand):
    help = "Re-encrypt all encrypted model fields with the current ENCRYPTION_KEY"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report what would be re-encrypted without writing anything",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        primary = Fernet(settings.ENCRYPTION_KEY)
        multi = get_fernet()
        rotated = current = failed = 0

        for model in apps.get_models():
            fields = [
                field
                for field in model._meta.local_concrete_fields
                if isinstance(field, EncryptedTextField)
            ]
            # Proxies share their parent's table, which is already handled.
            if model._meta.proxy or not fields:
                continue

            # _base_manager also returns soft-deleted rows. The casts read and
            # write ciphertext as-is, bypassing the field's own decryption and
            # encryption.
            raw = {
                f"raw_{field.attname}": Cast(field.attname, models.TextField())
                for field in fields
            }
            rows = model._base_manager.annotate(**raw)
            counts = {"rotated": 0, "current": 0, "failed": 0}
            for row in rows.values("pk", *raw):
                unchanged = {}
                updates = {}
                for field in fields:
                    token = row[f"raw_{field.attname}"]
                    if token is None:
                        continue
                    try:
                        primary.decrypt(token.encode("utf-8"))
                        counts["current"] += 1
                        continue
                    except InvalidToken:
                        pass
                    try:
                        new_token = multi.rotate(token.encode("utf-8"))
                    except InvalidToken:
                        counts["failed"] += 1
                        self.stderr.write(
                            self.style.ERROR(
                                f"{model._meta.label}.{field.attname} "
                                f"(pk={row['pk']}): cannot be decrypted with "
                                "any configured key"
                            )
                        )
                        continue
                    unchanged[f"raw_{field.attname}"] = token
                    updates[field.attname] = models.Value(
                        new_token.decode("utf-8"),
                        output_field=models.TextField(),
                    )
                    counts["rotated"] += 1
                if updates and not dry_run:
                    # Matching on the ciphertext that was read, instead of
                    # locking rows, leaves a value alone when the application
                    # rewrote it in the meantime (with the current key).
                    rows.filter(pk=row["pk"], **unchanged).update(**updates)

            self.stdout.write(
                f"{model._meta.label}: {counts['rotated']} "
                f"{'to rotate' if dry_run else 'rotated'}, "
                f"{counts['current']} already current, "
                f"{counts['failed']} failed"
            )
            rotated += counts["rotated"]
            current += counts["current"]
            failed += counts["failed"]

        summary = (
            f"{rotated} value(s) {'to rotate' if dry_run else 'rotated'}, "
            f"{current} already current, {failed} failed"
        )
        if failed:
            raise CommandError(summary)
        self.stdout.write(self.style.SUCCESS(summary))
