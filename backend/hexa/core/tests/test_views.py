import uuid

from django.urls import reverse

from hexa.core.test import TestCase
from hexa.user_management.models import User


class CoreTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.USER_REGULAR = User.objects.create_user(
            "simi@bluesquarehub.com",
            "regular_password",
        )

    def test_ready_200(self):
        response = self.client.get(reverse("core:ready"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode(), "ok")

    def test_graphql_error_with_null_data_returns_200(self):
        response = self.client.post(
            "/graphql/",
            {
                "query": f'mutation {{ runPipeline(input: {{id: "{uuid.uuid4()}", '
                "config: {}}) { success } }"
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIsNone(data["data"])
        self.assertEqual(data["errors"][0]["extensions"]["code"], "UNAUTHENTICATED")

    def test_graphql_unparsable_query_returns_400(self):
        response = self.client.post(
            "/graphql/", {"query": "{"}, content_type="application/json"
        )

        self.assertEqual(response.status_code, 400)
        self.assertNotIn("data", response.json())

    def test_redirection_success(self):
        response = self.client.get(reverse("core:index"))
        self.assertEqual(response.status_code, 302)
