from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.utils import timezone

from hexa.core.test import TestCase
from hexa.security_events.models import SecurityEvent, SecurityEventType


class PruneSecurityEventsTest(TestCase):
    def test_deletes_only_events_older_than_the_retention(self):
        old, recent = (
            SecurityEvent.objects.create(type=SecurityEventType.LOGIN_LINK_USED)
            for _ in range(2)
        )
        SecurityEvent.objects.filter(pk=old.pk).update(
            created_at=timezone.now() - timedelta(days=181)
        )

        call_command("prune_security_events", stdout=StringIO())

        self.assertEqual(list(SecurityEvent.objects.all()), [recent])
