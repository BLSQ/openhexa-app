from django.test import TestCase

from hexa.workspace_copier.models import WorkspaceCopyRun
from hexa.workspace_copier.progress import HIDDEN_DETAILS, DatabaseReporter


class DatabaseReporterTest(TestCase):
    def setUp(self):
        self.run = WorkspaceCopyRun.objects.create(source_slug="my-ws")

    def _logs(self):
        self.run.refresh_from_db()
        return self.run.logs

    def test_buffers_info_lines_until_batch_is_full(self):
        reporter = DatabaseReporter(self.run, flush_interval=3600, max_buffer=3)
        reporter.info("one")
        reporter.info("two")
        self.assertEqual(self._logs(), "")

        reporter.info("three")
        lines = self._logs().splitlines()
        self.assertEqual(len(lines), 3)
        self.assertTrue(lines[2].endswith("three"))

    def test_warning_and_error_flush_immediately(self):
        reporter = DatabaseReporter(self.run, flush_interval=3600, max_buffer=50)
        reporter.info("before")
        reporter.warning("careful")
        self.assertIn("before", self._logs())
        self.assertIn("[WARNING] careful", self._logs())

        reporter.error("broken")
        self.assertIn("[ERROR] broken", self._logs())

    def test_flush_appends_to_existing_logs(self):
        WorkspaceCopyRun.objects.filter(pk=self.run.pk).update(logs="earlier\n")
        reporter = DatabaseReporter(self.run, flush_interval=3600)
        reporter.info("later")
        reporter.flush()
        self.assertTrue(self._logs().startswith("earlier\n"))
        self.assertIn("later", self._logs())

    def test_flush_with_empty_buffer_does_not_query(self):
        reporter = DatabaseReporter(self.run)
        with self.assertNumQueries(0):
            reporter.flush()

    def test_step_flushes_the_logs_and_records_the_status(self):
        reporter = DatabaseReporter(self.run, flush_interval=3600, max_buffer=50)
        reporter.info("=> Copying files ...")

        reporter.step("workspace", "SUCCESS")
        reporter.step("files", "RUNNING")

        self.assertIn("Copying files", self._logs())
        self.assertEqual({"workspace": "SUCCESS", "files": "RUNNING"}, self.run.steps)

    def test_describes_an_exception_in_full_for_an_admin_run(self):
        reporter = DatabaseReporter(self.run)

        self.assertEqual(
            "host 10.2.3.4 refused",
            reporter.describe(Exception("host 10.2.3.4 refused\n")),
        )

    def test_keeps_an_exception_of_an_app_run_in_the_server_log(self):
        self.run.acts_as_requester = True
        reporter = DatabaseReporter(self.run)

        with self.assertLogs("hexa.workspace_copier.progress", level="WARNING") as logs:
            detail = reporter.describe(Exception("host 10.2.3.4 refused"))

        self.assertEqual(HIDDEN_DETAILS, detail)
        self.assertIn("10.2.3.4", logs.output[0])
