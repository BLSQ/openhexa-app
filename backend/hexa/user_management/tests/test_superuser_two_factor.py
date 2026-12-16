from django.core import mail
from django.test import Client, override_settings
from django_otp import devices_for_user

from hexa.core.test import GraphQLTestCase
from hexa.user_management.models import ServiceAccount, User

ME_QUERY = """
    query {
        me {
            twoFactorPending
            hasTwoFactorEnabled
            user {
                email
            }
        }
    }
"""

ENABLE_TWO_FACTOR_MUTATION = """
    mutation {
        enableTwoFactor {
            success
            errors
        }
    }
"""

VERIFY_DEVICE_MUTATION = """
    mutation verifyDevice($input: VerifyDeviceInput!) {
        verifyDevice(input: $input) {
            success
            errors
        }
    }
"""


@override_settings(SUPERUSER_TWO_FACTOR_REQUIRED=True)
class SuperuserTwoFactorTest(GraphQLTestCase):
    client_class = Client

    @classmethod
    def setUpTestData(cls):
        cls.SUPERUSER = User.objects.create_user(
            "root@bluesquarehub.com", "password", is_superuser=True, is_staff=True
        )
        cls.REGULAR_USER = User.objects.create_user("jim@bluesquarehub.com", "password")

    def me(self, headers={}):
        return self.run_query(ME_QUERY, headers=headers)["data"]["me"]

    def assert_logged_in(self, user, has_two_factor=False):
        self.assertEqual(
            {
                "twoFactorPending": False,
                "hasTwoFactorEnabled": has_two_factor,
                "user": {"email": user.email},
            },
            self.me(),
        )

    def assert_pending_setup(self):
        self.assertEqual(
            {"twoFactorPending": True, "hasTwoFactorEnabled": False, "user": None},
            self.me(),
        )

    def test_superuser_without_two_factor_is_blocked(self):
        self.client.force_login(self.SUPERUSER)

        self.assert_pending_setup()
        r = self.run_query("query { organizations { id } }")
        self.assertEqual("UNAUTHENTICATED", r["errors"][0]["extensions"]["code"])
        self.assertEqual(302, self.client.get("/admin/").status_code)

    def test_superuser_gets_access_after_setup(self):
        self.client.force_login(self.SUPERUSER)

        r = self.run_query(ENABLE_TWO_FACTOR_MUTATION)
        self.assertEqual({"success": True, "errors": []}, r["data"]["enableTwoFactor"])
        self.assertEqual([self.SUPERUSER.email], mail.outbox[0].to)
        self.assert_pending_setup()

        device = next(devices_for_user(self.SUPERUSER, confirmed=False))
        r = self.run_query(VERIFY_DEVICE_MUTATION, {"input": {"token": device.token}})
        self.assertEqual({"success": True, "errors": []}, r["data"]["verifyDevice"])

        self.assert_logged_in(self.SUPERUSER, has_two_factor=True)
        self.assertEqual(200, self.client.get("/admin/").status_code)

    def test_code_email_is_branded_and_in_the_user_language(self):
        User.objects.filter(pk=self.SUPERUSER.pk).update(language="fr")
        self.client.force_login(self.SUPERUSER)

        self.run_query(ENABLE_TWO_FACTOR_MUTATION)

        token = next(devices_for_user(self.SUPERUSER, confirmed=False)).token
        email = mail.outbox[0]
        html, mimetype = email.alternatives[0]
        self.assertEqual("Votre code de vérification OpenHEXA", email.subject)
        self.assertIn(token, email.body)
        self.assertEqual("text/html", mimetype)
        self.assertIn(token, html)
        self.assertIn("Ce code expirera dans 5 minutes.", html)
        self.assertEqual(
            "<logo_with_text_white.png>", email.attachments[0]["Content-ID"]
        )

    @override_settings(
        OTP_EMAIL_SENDER="security@example.org",
        OTP_EMAIL_SUBJECT="Custom subject",
        OTP_EMAIL_BODY_TEMPLATE_PATH="otp/email/token.txt",
    )
    def test_code_email_follows_the_configured_settings(self):
        self.client.force_login(self.SUPERUSER)

        self.run_query(ENABLE_TWO_FACTOR_MUTATION)

        token = next(devices_for_user(self.SUPERUSER, confirmed=False)).token
        email = mail.outbox[0]
        self.assertEqual("security@example.org", email.from_email)
        self.assertEqual("Custom subject", email.subject)
        self.assertEqual(token, email.body.strip())

    def test_wrong_code_keeps_superuser_blocked(self):
        self.client.force_login(self.SUPERUSER)
        self.run_query(ENABLE_TWO_FACTOR_MUTATION)

        r = self.run_query(VERIFY_DEVICE_MUTATION, {"input": {"token": "000000"}})

        self.assertEqual(
            {"success": False, "errors": ["INVALID_OTP"]}, r["data"]["verifyDevice"]
        )
        self.assert_pending_setup()

    def test_regular_user_is_not_affected(self):
        self.client.force_login(self.REGULAR_USER)

        self.assert_logged_in(self.REGULAR_USER)

    def test_superuser_service_account_is_not_affected(self):
        service_account = ServiceAccount(
            email="service@bluesquarehub.com", is_superuser=True
        )
        token = service_account.generate_token()
        service_account.save()

        me = self.me(headers={"HTTP_AUTHORIZATION": f"Bearer {token}"})

        self.assertFalse(me["twoFactorPending"])
        self.assertEqual({"email": service_account.email}, me["user"])

    @override_settings(SUPERUSER_TWO_FACTOR_REQUIRED=False)
    def test_superuser_is_not_blocked_when_not_required(self):
        self.client.force_login(self.SUPERUSER)

        self.assert_logged_in(self.SUPERUSER)

    def test_second_code_is_not_sent_within_the_cooldown(self):
        self.client.force_login(self.SUPERUSER)
        self.run_query(ENABLE_TWO_FACTOR_MUTATION)
        self.run_query(ENABLE_TWO_FACTOR_MUTATION)

        self.assertEqual(1, len(mail.outbox))
