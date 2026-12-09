from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from hexa.security_events.models import SecurityEvent


class Command(BaseCommand):
    help = "Delete security events older than the retention period."

    def add_arguments(self, parser):
        parser.add_argument("--older-than-days", type=int, default=180)

    def handle(self, *args, older_than_days, **options):
        cutoff = timezone.now() - timedelta(days=older_than_days)
        deleted, _ = SecurityEvent.objects.filter(created_at__lt=cutoff).delete()
        self.stdout.write(f"Deleted {deleted} security events older than {cutoff}.")
