import time
from unittest.mock import patch

import responses
from django.conf import settings
from django.contrib.auth import SESSION_KEY
from django.core import signing
from django.urls import reverse
from django.utils import timezone

from hexa.core.test import TestCase
from hexa.security_events.models import SecurityEvent, SecurityEventType
from hexa.user_management.models import Organization, User
from hexa.user_management.utils import (
    LOGIN_LINK_MAX_AGE,
    LOGIN_LINK_SALT,
    get_login_url,
)


class ViewsTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.USER_REGULAR = User.objects.create_user(
            "john@bluesquarehub.com",
            "regular",
            is_superuser=True,
        )

    def test_any_page_anonymous_302(self):
        response = self.client.get(reverse("core:index"))

        # Check that the response is temporary redirection to /login.
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/login?next=/")

    def test_any_page_anonymous_200(self):
        self.client.login(email="john@bluesquarehub.com", password="regular")
        response = self.client.get(reverse("core:index"))

        self.assertEqual(response.status_code, 302)

    @responses.activate
    def test_logout_302(self):
        responses.add(
            responses.GET,
            f"{settings.NOTEBOOKS_HUB_URL}/logout",
            status=302,
        )

        self.client.login(email="john@bluesquarehub.com", password="regular")
        response = self.client.post(reverse("logout"))

        # Check that the response is temporary redirection to JupyterHub logout.
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/login")

    @responses.activate
    def test_logout_forwards_the_configured_cookie_names(self):
        responses.add(responses.GET, f"{settings.NOTEBOOKS_HUB_URL}/logout", status=302)

        with self.settings(
            SESSION_COOKIE_NAME="sessionid_demo", CSRF_COOKIE_NAME="csrftoken_demo"
        ):
            self.client.force_login(self.USER_REGULAR)
            session_key = self.client.cookies["sessionid_demo"].value
            self.client.post(reverse("logout"))

        cookie_header = responses.calls[0].request.headers["Cookie"]
        self.assertIn(f"sessionid_demo={session_key}", cookie_header)
        self.assertIn("csrftoken_demo=", cookie_header)

    def test_graphql_anonymous(self):
        response = self.client.get(reverse("graphql"))
        self.assertEqual(response.status_code, 200)

        response = self.client.get(reverse("graphql") + "MyQuery/")
        self.assertEqual(response.status_code, 200)


class AcceptTosTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.USER_REGULAR = User.objects.create_user(
            "john@bluesquarehub.com",
            "regular",
        )


class LoginLinkViewTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ORGANIZATION = Organization.objects.create(name="Org")
        cls.OWNER = User.objects.create_user("owner@example.org", "password")

    def test_logs_in_and_opens_organization(self):
        response = self.client.get(get_login_url(self.OWNER, self.ORGANIZATION))

        self.assertRedirects(
            response,
            f"{settings.NEW_FRONTEND_DOMAIN}/organizations/{self.ORGANIZATION.id}",
            fetch_redirect_response=False,
        )
        self.assertEqual(self.client.session[SESSION_KEY], str(self.OWNER.id))

    def test_login_link_use_is_recorded(self):
        self.client.get(get_login_url(self.OWNER, self.ORGANIZATION))

        event = SecurityEvent.objects.get()
        self.assertEqual(
            (event.type, event.actor_id, event.details["organization_id"]),
            (
                SecurityEventType.LOGIN_LINK_USED,
                self.OWNER.id,
                str(self.ORGANIZATION.id),
            ),
        )

    def test_reused_login_link_is_recorded_as_refused(self):
        url = get_login_url(self.OWNER, self.ORGANIZATION)
        self.client.get(url)
        self.client.logout()
        self.client.get(url)

        event = SecurityEvent.objects.get(type=SecurityEventType.LOGIN_LINK_REFUSED)
        self.assertEqual(
            (event.details["reason"], event.details["link_user"]),
            ("expired_or_used", self.OWNER.email),
        )

    def test_link_to_inactive_account_leads_to_login(self):
        url = get_login_url(self.OWNER, self.ORGANIZATION)
        User.objects.filter(id=self.OWNER.id).update(is_active=False)

        self._assert_redirects_to_login_then_organization(self.client.get(url))
        event = SecurityEvent.objects.get(type=SecurityEventType.LOGIN_LINK_REFUSED)
        self.assertIsNone(event.details["link_user"])

    def test_login_link_refusal_is_recorded_despite_an_invalid_forwarded_ip(self):
        url = get_login_url(self.OWNER, self.ORGANIZATION)
        with self.assertLogs("hexa.user_management.views", level="WARNING"):
            self.client.get(url.rstrip("/") + "x/", HTTP_X_FORWARDED_FOR="nope")

        event = SecurityEvent.objects.get(type=SecurityEventType.LOGIN_LINK_REFUSED)
        self.assertIsNone(event.ip)

    def test_tampered_login_link_is_recorded_as_refused(self):
        url = get_login_url(self.OWNER, self.ORGANIZATION)
        with self.assertLogs("hexa.user_management.views", level="WARNING"):
            self.client.get(url.rstrip("/") + "x/")

        event = SecurityEvent.objects.get()
        self.assertEqual(
            (event.type, event.details["reason"]),
            (SecurityEventType.LOGIN_LINK_REFUSED, "invalid"),
        )

    def _assert_redirects_to_login_then_organization(self, response):
        self.assertRedirects(
            response,
            f"{settings.NEW_FRONTEND_DOMAIN}/login?next=%2Forganizations%2F{self.ORGANIZATION.id}",
            fetch_redirect_response=False,
        )
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_used_link_leads_to_login_then_organization(self):
        url = get_login_url(self.OWNER, self.ORGANIZATION)
        self.client.get(url)
        self.client.logout()

        self._assert_redirects_to_login_then_organization(self.client.get(url))

    def test_used_link_opens_organization_for_its_logged_in_owner(self):
        url = get_login_url(self.OWNER, self.ORGANIZATION)
        self.client.get(url)

        response = self.client.get(url)

        self.assertRedirects(
            response,
            f"{settings.NEW_FRONTEND_DOMAIN}/organizations/{self.ORGANIZATION.id}",
            fetch_redirect_response=False,
        )

    def test_used_link_does_not_open_organization_for_another_user(self):
        url = get_login_url(self.OWNER, self.ORGANIZATION)
        self.client.get(url)
        self.client.logout()
        self.client.force_login(User.objects.create_user("other@example.org", "pw"))

        response = self.client.get(url)

        self.assertRedirects(
            response,
            f"{settings.NEW_FRONTEND_DOMAIN}/login?next=%2Forganizations%2F{self.ORGANIZATION.id}",
            fetch_redirect_response=False,
        )

    def test_expired_link_leads_to_login_then_organization(self):
        issued_at = time.time() - LOGIN_LINK_MAX_AGE.total_seconds() - 1
        with patch("django.core.signing.time.time", return_value=issued_at):
            url = get_login_url(self.OWNER, self.ORGANIZATION)

        self._assert_redirects_to_login_then_organization(self.client.get(url))

    def test_link_forged_with_secret_key_leads_to_login(self):
        """SECRET_KEY leaked in HEXA-1982: on its own it must not be enough to log in as someone."""
        forged = signing.dumps(
            {
                "user": str(self.OWNER.id),
                "organization": str(self.ORGANIZATION.id),
                "state": "",
            },
            salt=LOGIN_LINK_SALT,
        )

        self._assert_redirects_to_login_then_organization(
            self.client.get(reverse("login_link", args=[forged]))
        )

    def test_link_to_account_already_used_leads_to_login(self):
        url = get_login_url(self.OWNER, self.ORGANIZATION)
        User.objects.filter(id=self.OWNER.id).update(last_login=timezone.now())

        self._assert_redirects_to_login_then_organization(self.client.get(url))

    def test_tampered_link_leads_to_login(self):
        url = get_login_url(self.OWNER, self.ORGANIZATION)

        with self.assertLogs("hexa.user_management.views", level="WARNING"):
            response = self.client.get(url.rstrip("/") + "x/")

        self.assertRedirects(
            response,
            f"{settings.NEW_FRONTEND_DOMAIN}/login",
            fetch_redirect_response=False,
        )
        self.assertNotIn(SESSION_KEY, self.client.session)
