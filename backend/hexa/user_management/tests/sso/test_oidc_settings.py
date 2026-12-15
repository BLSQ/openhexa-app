from unittest.mock import patch

from django.test import SimpleTestCase

from config.settings.base import _load_oidc_providers

_GOOGLE_ENV = {
    "OIDC_PROVIDERS": "google",
    "OIDC_GOOGLE_CLIENT_ID": "client-id",
    "OIDC_GOOGLE_SERVER_URL": "https://accounts.google.com",
}


class LoadOidcProvidersAllowSignupTest(SimpleTestCase):
    def load(self, env):
        with patch.dict("os.environ", env, clear=True):
            return _load_oidc_providers()[0]["allow_signup"]

    def test_allows_signup_by_default(self):
        self.assertTrue(self.load(_GOOGLE_ENV))

    def test_signup_can_be_turned_off(self):
        self.assertFalse(
            self.load({**_GOOGLE_ENV, "OIDC_GOOGLE_ALLOW_SIGNUP": "false"})
        )
