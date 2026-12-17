import json
import threading
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
from urllib.parse import urlsplit

from asgiref.sync import async_to_sync
from django.test import override_settings
from django.utils import timezone

from hexa.core.test import GraphQLTestCase
from hexa.security_events.models import SecurityEvent
from hexa.user_management.models import User
from hexa.workspaces.authentication import WorkspaceToken
from hexa.workspaces.models import (
    Connection,
    ConnectionProxy,
    ConnectionProxyToken,
    ConnectionProxyUsage,
    ConnectionType,
    InvalidConnectionProxy,
    WorkspaceMembership,
    WorkspaceMembershipRole,
)
from hexa.workspaces.tests.testutils import create_workspace

SECRET = "s3cret-api-key"


class FakeApi(BaseHTTPRequestHandler):
    """Answers with what it received, except on a few paths."""

    def handle_request(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        path = urlsplit(self.path).path
        if path == "/api/redirect":
            return self.answer(302, b"", Location="http://169.254.169.254/")
        if path == "/api/forbidden":
            return self.answer(403, b'{"error": "from the API"}')
        self.answer(
            200,
            json.dumps(
                {
                    "method": self.command,
                    "path": self.path,
                    "headers": {k.lower(): v for k, v in self.headers.items()},
                    "body_size": len(body),
                }
            ).encode(),
            **{
                "Set-Cookie": "sessionid=evil",
                "Access-Control-Allow-Origin": "https://evil.example",
                "Content-Disposition": 'attachment; filename="a.json"',
            },
        )

    do_GET = do_HEAD = do_POST = do_PUT = do_PATCH = do_DELETE = handle_request

    def answer(self, status, body, **headers):
        self.send_response(status)
        for name, value in {"Content-Type": "application/json", **headers}.items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def log_message(self, *args):
        pass


class ConnectionProxyTestCase(GraphQLTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeApi)
        cls.API_URL = f"http://127.0.0.1:{cls.server.server_port}/api"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(cls.server.shutdown)

    @classmethod
    def setUpTestData(cls):
        cls.ADMIN = User.objects.create_user(
            "admin@bluesquarehub.com", "password", is_superuser=True
        )
        cls.EDITOR = User.objects.create_user("editor@bluesquarehub.com", "password")
        cls.VIEWER = User.objects.create_user("viewer@bluesquarehub.com", "password")
        cls.OUTSIDER = User.objects.create_user("out@bluesquarehub.com", "password")
        cls.WORKSPACE = create_workspace(
            cls.ADMIN, name="Strapi", description="", countries=[]
        )
        cls.MEMBERSHIP = WorkspaceMembership.objects.create(
            workspace=cls.WORKSPACE,
            user=cls.EDITOR,
            role=WorkspaceMembershipRole.EDITOR,
        )
        WorkspaceMembership.objects.create(
            workspace=cls.WORKSPACE,
            user=cls.VIEWER,
            role=WorkspaceMembershipRole.VIEWER,
        )

    def create_connection(self, url="https://api.example", secret=SECRET, **proxy):
        return Connection.objects.create_if_has_perm(
            self.EDITOR,
            self.WORKSPACE,
            name="Strapi",
            slug="strapi",
            connection_type=ConnectionType.CUSTOM,
            fields=[
                {"code": "URL", "value": url, "secret": False},
                {"code": "USER", "value": "jane", "secret": False},
                {"code": "API_KEY", "value": secret, "secret": True},
            ],
            proxy={
                "url_field": "URL",
                "secret_field": "API_KEY",
                "auth_scheme": "BEARER",
                **proxy,
            },
        )

    def generate_token(self, user, slug="strapi"):
        self.client.force_login(user)
        response = self.run_query(
            """
            mutation ($input: GenerateConnectionProxyTokenInput!) {
                generateConnectionProxyToken(input: $input) {
                    success errors url token expiresAt
                }
            }
            """,
            {"input": {"workspaceSlug": self.WORKSPACE.slug, "connectionSlug": slug}},
        )
        self.client.logout()
        return response["data"]["generateConnectionProxyToken"]


class ConnectionProxySettingsTest(ConnectionProxyTestCase):
    UPDATE = """
        mutation ($input: UpdateConnectionInput!) {
            updateConnection(input: $input) {
                success errors
                connection {
                    ... on CustomConnection {
                        proxy {
                            urlField secretField authScheme
                            usernameField headerName readOnly
                        }
                    }
                }
            }
        }
    """

    def update(self, **values):
        self.client.force_login(self.EDITOR)
        return self.run_query(self.UPDATE, {"input": values})["data"][
            "updateConnection"
        ]

    def test_create_replace_and_remove(self):
        self.client.force_login(self.EDITOR)
        response = self.run_query(
            """
            mutation ($input: CreateConnectionInput!) {
                createConnection(input: $input) { success errors connection { id } }
            }
            """,
            {
                "input": {
                    "workspaceSlug": self.WORKSPACE.slug,
                    "name": "Strapi",
                    "type": "CUSTOM",
                    "fields": [
                        {"code": "URL", "value": "https://a.example", "secret": False},
                        {"code": "API_KEY", "value": SECRET, "secret": True},
                    ],
                    "proxy": {
                        "urlField": "URL",
                        "secretField": "API_KEY",
                        "authScheme": "HEADER",
                        "headerName": "X-API-Key",
                        "readOnly": True,
                    },
                }
            },
        )["data"]["createConnection"]
        self.assertEqual([], response["errors"])
        id = response["connection"]["id"]

        # Left out: kept
        result = self.update(id=id, name="New name")
        self.assertEqual(
            {
                "urlField": "URL",
                "secretField": "API_KEY",
                "authScheme": "HEADER",
                "usernameField": "",
                "headerName": "X-API-Key",
                "readOnly": True,
            },
            result["connection"]["proxy"],
        )
        # Given: replaced as a whole
        proxy = {"urlField": "URL", "secretField": "API_KEY", "authScheme": "BEARER"}
        result = self.update(id=id, proxy=proxy)
        self.assertEqual("", result["connection"]["proxy"]["headerName"])
        self.assertFalse(result["connection"]["proxy"]["readOnly"])
        # Null: off
        result = self.update(id=id, proxy=None)
        self.assertTrue(result["success"])
        self.assertIsNone(result["connection"]["proxy"])

    def test_invalid_settings(self):
        cases = {
            "unknown URL field": {"url_field": "NOPE"},
            "secret URL field": {"url_field": "API_KEY"},
            "plain secret field": {"secret_field": "USER"},
            "basic without username": {"auth_scheme": "BASIC"},
            "header without name": {"auth_scheme": "HEADER"},
            "forbidden header": {"auth_scheme": "HEADER", "header_name": "Host"},
            "header injection": {"auth_scheme": "HEADER", "header_name": "X-A\r\nB"},
        }
        for name, settings in cases.items():
            with self.subTest(name), self.assertRaises(InvalidConnectionProxy):
                self.create_connection(**settings)
            Connection.objects.all().delete()

    def test_only_custom_connections(self):
        with self.assertRaises(InvalidConnectionProxy):
            Connection.objects.create_if_has_perm(
                self.EDITOR,
                self.WORKSPACE,
                name="DHIS2",
                connection_type=ConnectionType.DHIS2,
                fields=[
                    {"code": "url", "value": "https://a.example", "secret": False},
                    {"code": "password", "value": SECRET, "secret": True},
                ],
                proxy={
                    "url_field": "url",
                    "secret_field": "password",
                    "auth_scheme": "BEARER",
                },
            )

    def test_fields_used_by_the_proxy_cannot_be_removed(self):
        connection = self.create_connection()
        result = self.update(
            id=str(connection.id),
            fields=[{"code": "API_KEY", "value": SECRET, "secret": True}],
        )
        self.assertEqual(["INVALID_PROXY"], result["errors"])
        self.assertEqual(3, connection.fields.count())


class GenerateConnectionProxyTokenTest(ConnectionProxyTestCase):
    def test_editor(self):
        connection = self.create_connection()
        result = self.generate_token(self.EDITOR)
        self.assertEqual([], result["errors"])
        self.assertTrue(
            result["url"].endswith(f"/workspaces/connections/{connection.id}/proxy")
        )
        event = SecurityEvent.objects.get(target_id=str(connection.id))
        self.assertEqual("connection_proxy", event.details["token_type"])
        self.assertNotIn(result["token"], json.dumps(event.details))

    def test_refused(self):
        self.create_connection()
        self.assertEqual(
            ["PERMISSION_DENIED"], self.generate_token(self.VIEWER)["errors"]
        )
        self.assertEqual(
            ["CONNECTION_NOT_FOUND"], self.generate_token(self.OUTSIDER)["errors"]
        )

    def test_proxy_not_enabled(self):
        self.create_connection().set_proxy(None)
        self.assertEqual(
            ["PROXY_NOT_ENABLED"], self.generate_token(self.EDITOR)["errors"]
        )

    def test_only_the_hash_is_stored(self):
        connection = self.create_connection()
        result = self.generate_token(self.EDITOR)
        token = ConnectionProxyToken.objects.get()
        self.assertEqual(connection.id, token.proxy_id)
        self.assertEqual(self.EDITOR, token.user)
        self.assertEqual(
            ConnectionProxyToken.hash_token(result["token"]), token.token_hash
        )
        self.assertNotIn(result["token"], token.token_hash)
        self.assertAlmostEqual(
            timezone.now() + timedelta(hours=1),
            token.expires_at,
            delta=timedelta(minutes=1),
        )

    def test_expired_tokens_are_deleted(self):
        self.create_connection()
        self.generate_token(self.EDITOR)
        ConnectionProxyToken.objects.update(expires_at=timezone.now())
        self.generate_token(self.EDITOR)
        self.assertEqual(1, ConnectionProxyToken.objects.count())


class RevokeConnectionProxyTokensTest(ConnectionProxyTestCase):
    def revoke(self, user, **values):
        self.client.force_login(user)
        response = self.run_query(
            """
            mutation ($input: RevokeConnectionProxyTokensInput!) {
                revokeConnectionProxyTokens(input: $input) {
                    success errors revokedCount
                }
            }
            """,
            {
                "input": {
                    "workspaceSlug": self.WORKSPACE.slug,
                    "connectionSlug": "strapi",
                    **values,
                }
            },
        )
        self.client.logout()
        return response["data"]["revokeConnectionProxyTokens"]

    def test_revoke(self):
        connection = self.create_connection()
        self.generate_token(self.EDITOR)
        self.generate_token(self.ADMIN)

        result = self.revoke(self.ADMIN, userId=str(self.EDITOR.id))
        self.assertEqual({"success": True, "errors": [], "revokedCount": 1}, result)
        self.assertEqual(
            [self.ADMIN.id],
            list(ConnectionProxyToken.objects.values_list("user_id", flat=True)),
        )
        self.assertEqual(1, self.revoke(self.EDITOR)["revokedCount"])
        self.assertFalse(ConnectionProxyToken.objects.exists())

        event = SecurityEvent.objects.filter(
            type="WORKSPACE_TOKEN_REVOKED", target_id=str(connection.id)
        ).first()
        self.assertEqual("connection_proxy", event.details["token_type"])
        self.assertEqual(str(self.EDITOR.id), event.details["user_id"])

    def test_refused(self):
        self.create_connection()
        self.generate_token(self.EDITOR)
        self.assertEqual(["PERMISSION_DENIED"], self.revoke(self.VIEWER)["errors"])
        self.assertEqual(["CONNECTION_NOT_FOUND"], self.revoke(self.OUTSIDER)["errors"])
        self.assertEqual(1, ConnectionProxyToken.objects.count())

    def test_changes_to_the_connection(self):
        connection = self.create_connection()
        fields = [
            {"code": "URL", "value": "https://api.example", "secret": False},
            {"code": "USER", "value": "jane", "secret": False},
            {"code": "API_KEY", "value": SECRET, "secret": True},
        ]
        proxy = {"url_field": "URL", "secret_field": "API_KEY", "auth_scheme": "BEARER"}
        changes = {
            "name": ({"name": "New name", "fields": fields}, True),
            "secret": ({"fields": fields[:2] + [{**fields[2], "value": "new"}]}, False),
            "url": (
                {"fields": [{**fields[0], "value": "https://b.example"}, *fields[1:]]},
                False,
            ),
            "same proxy settings": ({"proxy": proxy}, True),
            "proxy settings": ({"proxy": {**proxy, "read_only": True}}, False),
            "proxy turned off": ({"proxy": None}, False),
        }
        for name, (change, kept) in changes.items():
            with self.subTest(name):
                self.generate_token(self.EDITOR)
                connection.refresh_from_db()
                connection.update_if_has_perm(self.EDITOR, **change)
                self.assertEqual(kept, ConnectionProxyToken.objects.exists())
                ConnectionProxyToken.objects.all().delete()


@override_settings(CONNECTION_PROXY_ALLOW_PRIVATE_ADDRESSES=True)
class ConnectionProxyViewTest(ConnectionProxyTestCase):
    def call(self, method="GET", path="/items", token=None, **kwargs):
        access = self.generate_token(self.EDITOR)
        return self.client.generic(
            method,
            urlsplit(access["url"]).path + path,
            headers={
                "Authorization": f"Bearer {token or access['token']}",
                **kwargs.pop("headers", {}),
            },
            **kwargs,
        )

    def read(self, response) -> dict:
        async def read():
            return b"".join([chunk async for chunk in response])

        return json.loads(async_to_sync(read)())

    def test_request_is_forwarded_with_the_secret(self):
        self.create_connection(self.API_URL)
        self.client.cookies["sessionid"] = "openhexa-session"
        response = self.call(
            "POST",
            "/graphql?a=1&b=%2F",
            data=b'{"query": "{ a }"}',
            content_type="application/json",
            headers={"X-Forwarded-For": "1.2.3.4", "Referer": "https://app.example"},
        )
        received = self.read(response)
        self.assertEqual(200, response.status_code)
        self.assertEqual("POST", received["method"])
        self.assertEqual("/api/graphql?a=1&b=%2F", received["path"])
        self.assertEqual(18, received["body_size"])
        self.assertEqual(f"Bearer {SECRET}", received["headers"]["authorization"])
        self.assertEqual("application/json", received["headers"]["content-type"])
        for header in ("cookie", "x-forwarded-for", "referer"):
            self.assertNotIn(header, received["headers"])

    def test_response_headers(self):
        self.create_connection(self.API_URL)
        response = self.call()
        self.assertNotIn("Set-Cookie", response.headers)
        self.assertFalse(response.cookies)
        self.assertNotIn("Access-Control-Allow-Origin", response.headers)
        self.assertEqual(
            'attachment; filename="a.json"', response["Content-Disposition"]
        )
        self.assertIn("sandbox", response["Content-Security-Policy"])

    def test_auth_schemes(self):
        cases = [
            (
                {"auth_scheme": "BASIC", "username_field": "USER"},
                "authorization",
                "Basic amFuZTpzM2NyZXQtYXBpLWtleQ==",
            ),
            (
                {"auth_scheme": "HEADER", "header_name": "X-API-Key"},
                "x-api-key",
                SECRET,
            ),
        ]
        for proxy, header, value in cases:
            with self.subTest(proxy["auth_scheme"]):
                self.create_connection(self.API_URL, **proxy)
                received = self.read(self.call())
                self.assertEqual(value, received["headers"][header])
                # The proxy token stays here
                if header != "authorization":
                    self.assertNotIn("authorization", received["headers"])
            Connection.objects.all().delete()

    @override_settings(DATA_UPLOAD_MAX_MEMORY_SIZE=2000)
    def test_large_upload(self):
        self.create_connection(self.API_URL)
        response = self.call(
            "POST",
            "/upload",
            data=b"a" * 100_000,
            content_type="multipart/form-data; boundary=b",
        )
        self.assertEqual(100_000, self.read(response)["body_size"])

    def test_paths(self):
        self.create_connection(self.API_URL)
        cases = {
            # The route needs its trailing slash to reach the URL itself
            "/": "/api",
            "/a/": "/api/a/",
            "/a%20b%3Fc": "/api/a%20b%3Fc",
            "//evil.example/a": "/api//evil.example/a",
        }
        for path, expected in cases.items():
            with self.subTest(path):
                received = self.read(self.call(path=path))
                self.assertEqual(expected, received["path"])

    def test_path_cannot_leave_the_base_url(self):
        self.create_connection(self.API_URL)
        for path in ("/../admin", "/%2e%2e/admin", "/a/%2E%2E/%2e%2e/admin", "/./a"):
            with self.subTest(path):
                response = self.call(path=path)
                self.assertEqual(502, response.status_code)
                self.assertEqual("INVALID_DESTINATION", response.json()["error"])

    def test_api_errors_are_passed_on(self):
        self.create_connection(self.API_URL)
        response = self.call(path="/forbidden")
        self.assertEqual(403, response.status_code)
        self.assertEqual({"error": "from the API"}, self.read(response))

    def test_redirects_are_not_followed(self):
        self.create_connection(self.API_URL)
        response = self.call(path="/redirect")
        self.assertEqual(502, response.status_code)
        self.assertEqual("REDIRECTED", response.json()["error"])
        self.assertNotIn("Location", response.headers)

    def test_unreachable(self):
        self.create_connection("http://127.0.0.1:1")
        response = self.call()
        self.assertEqual(502, response.status_code)
        self.assertEqual("UNREACHABLE", response.json()["error"])

    def test_secret_that_cannot_be_a_header(self):
        self.create_connection(self.API_URL, secret=f"{SECRET}\n")
        response = self.call()
        self.assertEqual("INVALID_DESTINATION", response.json()["error"])
        self.assertNotIn(SECRET, response.content.decode())

    def test_read_only(self):
        self.create_connection(self.API_URL, read_only=True)
        self.assertEqual(200, self.call("GET").status_code)
        response = self.call("POST")
        self.assertEqual(403, response.status_code)
        self.assertEqual("READ_ONLY", response.json()["error"])

    def test_methods(self):
        self.create_connection(self.API_URL)
        for method in ("PUT", "PATCH", "DELETE"):
            with self.subTest(method):
                self.assertEqual(method, self.read(self.call(method))["method"])
        # TRACE would echo the secret
        self.assertEqual(405, self.call("TRACE").status_code)

    def test_access_is_checked_on_each_call(self):
        connection = self.create_connection(self.API_URL)
        token = self.generate_token(self.EDITOR)
        path = urlsplit(token["url"]).path + "/items"
        headers = {"Authorization": f"Bearer {token['token']}"}
        self.assertEqual(200, self.client.get(path, headers=headers).status_code)

        with self.subTest("expired"):
            token_row = ConnectionProxyToken.objects.get()
            ConnectionProxyToken.objects.update(expires_at=timezone.now())
            self.assertEqual(401, self.client.get(path, headers=headers).status_code)
            ConnectionProxyToken.objects.update(expires_at=token_row.expires_at)
        with self.subTest("revoked"):
            ConnectionProxyToken.objects.all().delete()
            self.assertEqual(401, self.client.get(path, headers=headers).status_code)
            token = self.generate_token(self.EDITOR)
            headers = {"Authorization": f"Bearer {token['token']}"}
        with self.subTest("demoted"):
            self.MEMBERSHIP.role = WorkspaceMembershipRole.VIEWER
            self.MEMBERSHIP.save()
            self.assertEqual(401, self.client.get(path, headers=headers).status_code)
            self.MEMBERSHIP.role = WorkspaceMembershipRole.EDITOR
            self.MEMBERSHIP.save()
        with self.subTest("deactivated"):
            User.objects.filter(id=self.EDITOR.id).update(is_active=False)
            self.assertEqual(401, self.client.get(path, headers=headers).status_code)
            User.objects.filter(id=self.EDITOR.id).update(is_active=True)
        with self.subTest("turned off"):
            ConnectionProxy.objects.filter(connection=connection).delete()
            self.assertEqual(401, self.client.get(path, headers=headers).status_code)

    def test_other_credentials_are_refused(self):
        connection = self.create_connection(self.API_URL)
        path = f"/workspaces/connections/{connection.id}/proxy/items"
        stored = ConnectionProxyToken.objects.filter(
            token_hash=ConnectionProxyToken.hash_token(
                self.generate_token(self.EDITOR)["token"]
            )
        ).get()
        tokens = {
            "workspace token": WorkspaceToken.issue(
                user=self.EDITOR, workspace=self.WORKSPACE, membership=self.MEMBERSHIP
            ).sign(),
            "stored hash": stored.token_hash,
            "garbage": "é",
        }
        # A session is not enough: it would expose the API to cross-site requests
        self.client.force_login(self.EDITOR)
        self.assertEqual(401, self.client.get(path).status_code)
        for name, token in tokens.items():
            with self.subTest(name):
                response = self.client.get(
                    path, headers={"Authorization": f"Bearer {token}"}
                )
                self.assertEqual(401, response.status_code)

    def test_token_of_another_connection(self):
        self.create_connection(self.API_URL)
        token = self.generate_token(self.EDITOR)["token"]
        Connection.objects.all().delete()
        self.create_connection(self.API_URL)
        self.assertEqual(401, self.call(token=token).status_code)

    def test_proxy_token_is_not_a_login(self):
        self.create_connection(self.API_URL)
        token = self.generate_token(self.EDITOR)["token"]
        self.assertIsNone(WorkspaceToken.authenticate(token))

    @override_settings(CONNECTION_PROXY_RATE_LIMIT_PER_MINUTE=2)
    def test_rate_limit(self):
        self.create_connection(self.API_URL)
        token = self.generate_token(self.EDITOR)
        path = urlsplit(token["url"]).path + "/items"
        headers = {"Authorization": f"Bearer {token['token']}"}
        self.assertEqual(200, self.client.get(path, headers=headers).status_code)
        self.assertEqual(200, self.client.get(path, headers=headers).status_code)

        response = self.client.get(path, headers=headers)
        self.assertEqual(429, response.status_code)
        self.assertEqual("RATE_LIMITED", response.json()["error"])
        self.assertIn(int(response["Retry-After"]), range(1, 61))

        with self.subTest("other users have their own limit"):
            admin_token = self.generate_token(self.ADMIN)["token"]
            response = self.client.get(
                path, headers={"Authorization": f"Bearer {admin_token}"}
            )
            self.assertEqual(200, response.status_code)
        with self.subTest("next minute"):
            ConnectionProxyUsage.objects.update(
                window_start=timezone.now() - timedelta(minutes=1)
            )
            self.assertEqual(200, self.client.get(path, headers=headers).status_code)
            self.assertEqual(
                1, ConnectionProxyUsage.objects.get(user=self.EDITOR).count
            )
        with self.subTest("invalid tokens are not counted"):
            self.client.get(path, headers={"Authorization": "Bearer nope"})
            self.assertEqual(2, ConnectionProxyUsage.objects.count())

    def test_preflight(self):
        connection = self.create_connection(self.API_URL)
        response = self.client.options(
            f"/workspaces/connections/{connection.id}/proxy/graphql",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "authorization,content-type",
            },
        )
        self.assertEqual(200, response.status_code)
        self.assertEqual(
            "http://localhost:3000", response["Access-Control-Allow-Origin"]
        )

    def test_headers_exposed_to_other_origins(self):
        self.create_connection(self.API_URL)
        response = self.call(headers={"Origin": "http://localhost:3000"})
        self.read(response)
        exposed = response["Access-Control-Expose-Headers"].split(",")
        self.assertEqual(
            {"content-disposition", "retry-after"},
            {header.strip().lower() for header in exposed},
        )


class ConnectionProxyDestinationTest(ConnectionProxyTestCase):
    def assert_refused(self, url, addresses=("93.184.216.34",)):
        Connection.objects.all().delete()
        self.create_connection(url)
        token = self.generate_token(self.EDITOR)
        infos = [(None, None, None, "", (address, 443)) for address in addresses]
        with (
            patch(
                "hexa.workspaces.connection_proxy.socket.getaddrinfo",
                return_value=infos,
            ),
            patch("urllib3.HTTPSConnectionPool.urlopen") as https,
            patch("urllib3.HTTPConnectionPool.urlopen") as http,
        ):
            response = self.client.get(
                urlsplit(token["url"]).path + "/",
                headers={"Authorization": f"Bearer {token['token']}"},
            )
        self.assertEqual("INVALID_DESTINATION", response.json()["error"])
        https.assert_not_called()
        http.assert_not_called()

    def test_private_addresses(self):
        for address in (
            "127.0.0.1",
            "10.0.0.1",
            "169.254.169.254",
            "::1",
            "fd00::1",
            "::ffff:10.0.0.1",
            "0.0.0.0",
        ):
            with self.subTest(address):
                self.assert_refused("https://api.example", [address])
        with self.subTest("one private address is enough"):
            self.assert_refused("https://api.example", ["93.184.216.34", "10.0.0.1"])

    def test_invalid_urls(self):
        for url in (
            "",
            "api.example",
            "http://api.example",
            "file:///etc/passwd",
            "https://",
            "https://user:pass@api.example",
            "https://api.example?a=1",
            "https://api.example:99999",
        ):
            with self.subTest(url):
                self.assert_refused(url)

    def test_connects_to_the_checked_address(self):
        self.create_connection("https://api.example/v1")
        token = self.generate_token(self.EDITOR)
        with (
            patch(
                "hexa.workspaces.connection_proxy.socket.getaddrinfo",
                return_value=[(None, None, None, "", ("93.184.216.34", 443))],
            ),
            patch("hexa.workspaces.connection_proxy.urllib3.HTTPSConnectionPool") as p,
        ):
            p.return_value.urlopen.side_effect = RuntimeError("stop here")
            with self.assertRaisesMessage(RuntimeError, "stop here"):
                self.client.get(
                    urlsplit(token["url"]).path + "/items",
                    headers={"Authorization": f"Bearer {token['token']}"},
                )
        self.assertEqual(("93.184.216.34", 443), p.call_args.args)
        self.assertEqual("api.example", p.call_args.kwargs["server_hostname"])
        self.assertEqual("api.example", p.call_args.kwargs["assert_hostname"])
        self.assertEqual(
            "api.example", p.return_value.urlopen.call_args.kwargs["headers"]["Host"]
        )
