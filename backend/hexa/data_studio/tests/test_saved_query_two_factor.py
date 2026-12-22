from django.test import Client
from django_otp import DEVICE_ID_SESSION_KEY
from django_otp.plugins.otp_email.models import EmailDevice

from hexa.core.test import GraphQLTestCase
from hexa.data_studio.models import SavedQueryVisibility
from hexa.data_studio.tests.testutils import SavedQueryTestMixin

SAVED_QUERY = """
query ($id: ID!, $slug: String!) {
    savedQuery(id: $id) { content }
    savedQueryBySlug(slug: $slug) { content }
}
"""

EXECUTE_SAVED_QUERY = """
query ($input: ExecuteSavedQueryInput!) {
    executeSavedQuery(input: $input) { success errors }
}
"""


class SavedQueryTwoFactorTest(SavedQueryTestMixin, GraphQLTestCase):
    """A session that has not passed its second factor reads and runs no private
    saved query, as `@loginRequired` already refuses it everywhere else.
    """

    # The default test client marks every login as having passed 2FA.
    client_class = Client

    def setUp(self):
        super().setUp()
        self.device = EmailDevice.objects.create(
            user=self.USER_EDITOR, name="default", confirmed=True
        )
        self.saved_query = self.create_saved_query(
            content="SELECT secret FROM private_table",
            visibility=SavedQueryVisibility.PRIVATE,
        )
        self.variables = {
            "id": str(self.saved_query.id),
            "slug": self.saved_query.slug,
        }
        self.client.force_login(self.USER_EDITOR)

    def pass_second_factor(self):
        session = self.client.session
        session[DEVICE_ID_SESSION_KEY] = self.device.persistent_id
        session.save()

    def test_pending_second_factor_reads_no_saved_query(self):
        response = self.run_query(SAVED_QUERY, self.variables)

        self.assertIsNone(response["data"]["savedQuery"])
        self.assertIsNone(response["data"]["savedQueryBySlug"])

    def test_pending_second_factor_runs_no_private_saved_query(self):
        response = self.run_query(
            EXECUTE_SAVED_QUERY, {"input": {"slug": self.saved_query.slug}}
        )

        self.assertEqual(
            {"success": False, "errors": ["SAVED_QUERY_NOT_FOUND"]},
            response["data"]["executeSavedQuery"],
        )

    def test_verified_second_factor_reads_saved_query(self):
        self.pass_second_factor()

        response = self.run_query(SAVED_QUERY, self.variables)

        self.assertEqual(
            "SELECT secret FROM private_table",
            response["data"]["savedQuery"]["content"],
        )
        self.assertEqual(
            "SELECT secret FROM private_table",
            response["data"]["savedQueryBySlug"]["content"],
        )
