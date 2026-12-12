import logging
import uuid

from django.test import SimpleTestCase

from config.logging import GCPHandler


class GCPHandlerTest(SimpleTestCase):
    def test_keeps_extra_fields(self):
        event_id = uuid.uuid4()
        record = logging.makeLogRecord(
            {
                "name": "hexa.test",
                "levelname": "INFO",
                "msg": "hello %s",
                "args": ("world",),
                "event": {"id": event_id},
            }
        )

        self.assertEqual(
            GCPHandler().format(record),
            {
                "event": {"id": event_id},
                "severity": "INFO",
                "message": "hexa.test: hello world",
            },
        )
