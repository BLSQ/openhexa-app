from unittest.mock import patch

from django.contrib.auth.hashers import make_password
from django.test import SimpleTestCase, override_settings

from hexa.user_management.utils import is_known_password_hash, is_signup_blocked


class IsKnownPasswordHashTest(SimpleTestCase):
    def test_known_hash(self):
        self.assertTrue(is_known_password_hash(make_password("secret")))

    @override_settings(OIDC_PROVIDERS=[{"id": "google"}])
    def test_unusable_password_with_google_sign_in(self):
        self.assertTrue(is_known_password_hash(make_password(None)))

    def test_unusable_password_without_google_sign_in(self):
        for providers in ([], [{"id": "other"}]):
            with (
                self.subTest(providers=providers),
                override_settings(OIDC_PROVIDERS=providers),
            ):
                self.assertFalse(is_known_password_hash(make_password(None)))

    def test_unknown_algorithm(self):
        self.assertFalse(is_known_password_hash("unknown_hasher$1$abc"))

    @override_settings(
        PASSWORD_HASHERS=["django.contrib.auth.hashers.BCryptSHA256PasswordHasher"]
    )
    def test_hasher_library_not_installed(self):
        with patch(
            "django.contrib.auth.hashers.importlib.import_module",
            side_effect=ImportError("No module named 'bcrypt'"),
        ):
            self.assertFalse(
                is_known_password_hash("bcrypt_sha256$$2b$12$abcdefghijklmnopqrstuv")
            )


class IsSignupBlockedTest(SimpleTestCase):
    def test_disposable_domain_blocked_by_default(self):
        self.assertTrue(is_signup_blocked("someone@mailinator.com"))

    @override_settings(SIGNUP_BLOCKED_EMAIL_DOMAINS={"blocked.com"})
    def test_listed_domain_case_insensitive(self):
        self.assertTrue(is_signup_blocked("Someone@Blocked.COM"))

    @override_settings(SIGNUP_BLOCKED_EMAIL_DOMAINS={"blocked.com"})
    def test_subdomain_of_listed_domain(self):
        self.assertTrue(is_signup_blocked("someone@mail.blocked.com"))

    @override_settings(SIGNUP_BLOCKED_EMAIL_DOMAINS={"blocked.com"})
    def test_domain_that_only_ends_like_a_listed_one(self):
        self.assertFalse(is_signup_blocked("someone@notblocked.com"))

    @override_settings(SIGNUP_BLOCKED_EMAIL_DOMAINS={"blocked.com"})
    def test_other_domain(self):
        self.assertFalse(is_signup_blocked("someone@who.int"))

    @override_settings(SIGNUP_BLOCKED_EMAIL_DOMAINS={"blocked.com"})
    def test_surrounding_whitespace(self):
        self.assertTrue(is_signup_blocked(" someone@blocked.com "))

    def test_no_allowlist_allows_any_domain(self):
        self.assertFalse(is_signup_blocked("someone@gmail.com"))


@override_settings(SIGNUP_ALLOWED_EMAIL_DOMAINS={"bluesquarehub.com"})
class IsSignupBlockedAllowlistTest(SimpleTestCase):
    def test_allowed_domain(self):
        self.assertFalse(is_signup_blocked("Someone@BluesquareHub.com"))

    def test_subdomain_of_allowed_domain(self):
        self.assertFalse(is_signup_blocked("someone@team.bluesquarehub.com"))

    def test_other_domain(self):
        self.assertTrue(is_signup_blocked("someone@gmail.com"))

    def test_domain_that_only_ends_like_the_allowed_one(self):
        self.assertTrue(is_signup_blocked("someone@notbluesquarehub.com"))

    @override_settings(SIGNUP_BLOCKED_EMAIL_DOMAINS={"bluesquarehub.com"})
    def test_blocklist_wins_over_allowlist(self):
        self.assertTrue(is_signup_blocked("someone@bluesquarehub.com"))
