import base64
import io
import json
import re
import zipfile
from unittest.mock import patch

import requests
import responses
from django.test import TestCase, override_settings

import hexa.git.forgejo as forgejo_module
from hexa.git.exceptions import (
    GitFileNotFound,
    GitFileTooLarge,
    GitRefNotFound,
    GitServerUnavailable,
)
from hexa.git.forgejo import (
    MAX_INLINE_BLOB_SIZE,
    REQUEST_TIMEOUT,
    ForgejoAPIError,
    ForgejoClient,
    get_forgejo_client,
)

FORGEJO_URL = "http://forgejo-test:3000"
USERNAME = "testuser"
PASSWORD = "testpass"

ARCHIVE_URL = f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/archive/main.zip"


def _zip(files: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for path, content in files.items():
            archive.writestr(f"my-repo/{path}", content)
    return buffer.getvalue()


def _archive_unavailable():
    responses.get(ARCHIVE_URL, status=404)


class ForgejoClientCreateRepositoryTest(TestCase):
    @responses.activate
    def test_create_repository_success(self):
        responses.post(
            f"{FORGEJO_URL}/api/v1/user/repos",
            json={"id": 1, "name": "my-repo", "full_name": f"{USERNAME}/my-repo"},
            status=201,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        result = client.create_repository("my-repo")

        self.assertEqual(result["name"], "my-repo")
        post_call = responses.calls[0]
        self.assertIn(b'"auto_init": true', post_call.request.body)

    @responses.activate
    def test_create_repository_already_exists(self):
        responses.post(
            f"{FORGEJO_URL}/api/v1/user/repos",
            json={"message": "repository already exists"},
            status=409,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        with self.assertRaises(ForgejoAPIError) as ctx:
            client.create_repository("my-repo")

        self.assertEqual(ctx.exception.status_code, 409)


class ForgejoClientEnsureUserTest(TestCase):
    @responses.activate
    def test_ensure_user_creates_when_absent(self):
        responses.post(
            f"{FORGEJO_URL}/api/v1/admin/users",
            json={"id": 2, "login": "proxy"},
            status=201,
        )

        client = ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)
        client.ensure_user("proxy", "secret", "proxy@openhexa.org")

        self.assertEqual(len(responses.calls), 1)
        body = json.loads(responses.calls[0].request.body)
        self.assertEqual(body["username"], "proxy")
        self.assertEqual(body["password"], "secret")
        self.assertFalse(body["must_change_password"])

    @responses.activate
    def test_ensure_user_resyncs_password_when_exists(self):
        responses.post(
            f"{FORGEJO_URL}/api/v1/admin/users",
            json={"message": "user already exists [name: proxy]"},
            status=422,
        )
        responses.patch(
            f"{FORGEJO_URL}/api/v1/admin/users/proxy",
            json={"id": 2, "login": "proxy"},
            status=200,
        )

        client = ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)
        client.ensure_user("proxy", "rotated", "proxy@openhexa.org")

        self.assertEqual(len(responses.calls), 2)
        patch_body = json.loads(responses.calls[1].request.body)
        self.assertEqual(patch_body["password"], "rotated")
        self.assertNotIn("login_name", patch_body)

    @responses.activate
    def test_ensure_user_refuses_to_modify_the_admin_account(self):
        client = ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)
        with self.assertRaises(ValueError):
            client.ensure_user(USERNAME, "secret", "admin@openhexa.org")

        self.assertEqual(len(responses.calls), 0)

    @responses.activate
    def test_ensure_user_raises_on_other_errors(self):
        responses.post(
            f"{FORGEJO_URL}/api/v1/admin/users",
            json={"message": "password too short"},
            status=422,
        )

        client = ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)
        with self.assertRaises(ForgejoAPIError):
            client.ensure_user("proxy", "x", "proxy@openhexa.org")

        self.assertEqual(len(responses.calls), 1)


class ForgejoClientGetFileTest(TestCase):
    @responses.activate
    def test_get_file(self):
        content = base64.b64encode(b"hello world").decode()
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/contents/README.md",
            json={"content": content, "name": "README.md"},
            status=200,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        data = client.get_file("my-repo", "README.md")

        self.assertEqual(data, b"hello world")

    @responses.activate
    def test_get_file_escapes_the_path_so_it_cannot_forge_query_params(self):
        responses.get(re.compile(r".*"), json={"content": ""}, status=200)

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        client.get_file("my-repo", "config.js?ref=attacker", "sha-1")

        url = responses.calls[0].request.url
        self.assertIn("/contents/config.js%3Fref%3Dattacker", url)
        self.assertIn("ref=sha-1", url)

    @responses.activate
    def test_get_file_raises_when_content_omitted_for_large_blob(self):
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/contents/big.pmtiles",
            json={"content": "", "encoding": None, "size": 108570598},
            status=200,
        )

        client = ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)

        with self.assertRaises(GitFileTooLarge) as ctx:
            client.get_file("my-repo", "big.pmtiles")

        self.assertEqual(ctx.exception.path, "big.pmtiles")
        self.assertEqual(ctx.exception.size, 108570598)

    @responses.activate
    def test_get_file_returns_empty_bytes_for_genuinely_empty_file(self):
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/contents/empty.txt",
            json={"content": "", "encoding": "base64", "size": 0},
            status=200,
        )

        client = ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)

        self.assertEqual(client.get_file("my-repo", "empty.txt"), b"")


class ForgejoClientStreamFileTest(TestCase):
    RAW_URL = f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/raw/big.pmtiles"

    def _client(self):
        return ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)

    @responses.activate
    def test_stream_file_forwards_range_and_returns_partial_content(self):
        responses.get(
            self.RAW_URL,
            body=b"PMTiles-header",
            status=206,
            headers={"Content-Range": "bytes 0-13/108570598"},
        )

        response = self._client().stream_file(
            "my-repo", "big.pmtiles", "sha-1", headers={"Range": "bytes=0-13"}
        )

        self.assertEqual(response.status_code, 206)
        self.assertEqual(response.headers["Content-Range"], "bytes 0-13/108570598")
        self.assertEqual(response.content, b"PMTiles-header")
        self.assertEqual(responses.calls[0].request.headers["Range"], "bytes=0-13")
        self.assertIn("ref=sha-1", responses.calls[0].request.url)

    @responses.activate
    def test_stream_file_asks_for_an_unencoded_body(self):
        responses.get(self.RAW_URL, body=b"whole file", status=200)

        self._client().stream_file("my-repo", "big.pmtiles", "sha-1")

        self.assertEqual(
            responses.calls[0].request.headers["Accept-Encoding"], "identity"
        )

    @responses.activate
    def test_stream_file_escapes_the_path_so_it_cannot_forge_query_params(self):
        responses.get(re.compile(r".*"), body=b"whole file", status=200)

        self._client().stream_file("my-repo", "config.js?ref=attacker", "sha-1")

        url = responses.calls[0].request.url
        self.assertIn("/raw/config.js%3Fref%3Dattacker", url)
        self.assertIn("ref=sha-1", url)

    @responses.activate
    def test_stream_file_sends_no_range_header_when_not_asked(self):
        responses.get(self.RAW_URL, body=b"whole file", status=200)

        self._client().stream_file("my-repo", "big.pmtiles", "sha-1")

        self.assertNotIn("Range", responses.calls[0].request.headers)

    @responses.activate
    def test_stream_file_passes_through_unsatisfiable_range(self):
        responses.get(
            self.RAW_URL,
            body=b"",
            status=416,
            headers={"Content-Range": "bytes */108570598"},
        )

        response = self._client().stream_file(
            "my-repo",
            "big.pmtiles",
            "sha-1",
            headers={"Range": "bytes=99999999999-"},
        )

        self.assertEqual(response.status_code, 416)
        self.assertEqual(response.headers["Content-Range"], "bytes */108570598")

    @responses.activate
    def test_stream_file_raises_on_redirect(self):
        responses.get(
            self.RAW_URL,
            body="",
            status=302,
            headers={"Location": f"{FORGEJO_URL}/user/login"},
        )

        with self.assertRaises(ForgejoAPIError) as ctx:
            self._client().stream_file("my-repo", "big.pmtiles", "sha-1")

        self.assertEqual(ctx.exception.status_code, 302)
        self.assertIn("/user/login", ctx.exception.detail)

    @responses.activate
    def test_stream_file_raises_not_found(self):
        responses.get(self.RAW_URL, body="not found", status=404)

        with self.assertRaises(GitFileNotFound):
            self._client().stream_file("my-repo", "big.pmtiles", "sha-1")

    @responses.activate
    def test_stream_file_raises_on_server_error(self):
        responses.get(self.RAW_URL, body="boom", status=500)

        with self.assertRaises(ForgejoAPIError) as ctx:
            self._client().stream_file("my-repo", "big.pmtiles", "sha-1")

        self.assertEqual(ctx.exception.status_code, 500)

    @responses.activate
    def test_stream_file_uses_org_slug_when_given(self):
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/ws-myworkspace/my-repo/raw/big.pmtiles",
            body=b"data",
            status=200,
        )

        response = self._client().stream_file(
            "my-repo", "big.pmtiles", "sha-1", org_slug="ws-myworkspace"
        )

        self.assertEqual(response.status_code, 200)


class ForgejoClientGetFilesTreeTest(TestCase):
    @responses.activate
    def test_get_files_tree(self):
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/git/trees/main",
            json={
                "sha": "abc123",
                "tree": [
                    {"path": "README.md", "type": "blob"},
                    {"path": "src/app.py", "type": "blob"},
                ],
            },
            status=200,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        tree = client.get_files_tree("my-repo")

        self.assertEqual(len(tree), 2)
        self.assertEqual(tree[0]["path"], "README.md")


class ForgejoClientUnavailableTest(TestCase):
    RAW_URL = f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/raw/big.pmtiles"
    TREE_URL = f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/git/trees/main"

    def _client(self):
        return ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)

    @responses.activate
    def test_stream_file_carries_a_timeout(self):
        responses.get(self.RAW_URL, body=b"data")
        client = self._client()

        with patch.object(
            client._session, "request", wraps=client._session.request
        ) as request:
            client.stream_file("my-repo", "big.pmtiles", "sha-1")

        self.assertEqual(request.call_args.kwargs["timeout"], REQUEST_TIMEOUT)

    @responses.activate
    def test_stream_file_server_error_is_unavailable(self):
        responses.get(self.RAW_URL, body="<html>502 Server Error</html>", status=502)

        with self.assertRaises(GitServerUnavailable) as ctx:
            self._client().stream_file("my-repo", "big.pmtiles", "sha-1")

        self.assertIsInstance(ctx.exception, ForgejoAPIError)
        self.assertEqual(ctx.exception.status_code, 502)

    @responses.activate
    def test_stream_file_timeout_is_unavailable(self):
        responses.get(self.RAW_URL, body=requests.exceptions.ReadTimeout())

        with self.assertRaises(GitServerUnavailable):
            self._client().stream_file("my-repo", "big.pmtiles", "sha-1")

    @responses.activate
    def test_client_error_is_not_unavailable(self):
        responses.get(self.TREE_URL, body="denied", status=401)

        with self.assertRaises(ForgejoAPIError) as ctx:
            self._client().get_files_tree("my-repo")

        self.assertNotIsInstance(ctx.exception, GitServerUnavailable)


class ForgejoClientPathTraversalTest(TestCase):
    """User-supplied refs and paths must not move the admin-authenticated request
    out of the repository it was made for.
    """

    REPO_PREFIX = "/api/v1/repos/my-org/my-repo/"
    # Refs with `..` are refused before sending (ForgejoClientRefTest); this one tries to
    # add its own query and cut off the rest of the URL instead.
    QUERY_INJECTION = "main?limit=50#"

    def _client(self):
        return ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)

    def _requested_path(self):
        return requests.utils.urlparse(responses.calls[0].request.url).path

    @responses.activate
    def test_commit_diff_ref_stays_in_the_repository(self):
        responses.get(re.compile(r".*"), body="", status=404)

        with self.assertRaises(ForgejoAPIError):
            self._client().get_commit_diff("my-org", "my-repo", self.QUERY_INJECTION)

        self.assertTrue(
            self._requested_path().startswith(f"{self.REPO_PREFIX}git/commits/")
        )
        self.assertEqual(
            requests.utils.urlparse(responses.calls[0].request.url).query, ""
        )

    @responses.activate
    def test_commit_ref_stays_in_the_repository(self):
        responses.get(re.compile(r".*"), json={}, status=404)

        with self.assertRaises(ForgejoAPIError):
            self._client().get_commit("my-org", "my-repo", self.QUERY_INJECTION)

        self.assertTrue(
            self._requested_path().startswith(f"{self.REPO_PREFIX}git/commits/")
        )

    @responses.activate
    def test_commit_exists_ref_stays_in_the_repository(self):
        responses.get(re.compile(r".*"), json={}, status=404)

        self.assertFalse(
            self._client().commit_exists("my-org", "my-repo", self.QUERY_INJECTION)
        )
        self.assertTrue(
            self._requested_path().startswith(f"{self.REPO_PREFIX}git/commits/")
        )

    @responses.activate
    def test_files_tree_ref_stays_in_the_repository(self):
        responses.get(re.compile(r".*"), json={}, status=404)

        with self.assertRaises(ForgejoAPIError):
            self._client().get_files_tree(
                "my-repo", self.QUERY_INJECTION, org_slug="my-org"
            )

        self.assertTrue(
            self._requested_path().startswith(f"{self.REPO_PREFIX}git/trees/")
        )

    @responses.activate
    def test_get_file_refuses_a_path_that_climbs_out(self):
        for path in [
            "../../../other-org/other-repo/contents/query.sql",
            "src/../../other-repo/contents/x",
            "./index.html",
            "/etc/passwd",
        ]:
            with self.subTest(path=path), self.assertRaises(GitFileNotFound):
                self._client().get_file("my-repo", path, "main", org_slug="my-org")

        self.assertEqual(len(responses.calls), 0)

    @responses.activate
    def test_stream_file_refuses_a_path_that_climbs_out(self):
        with self.assertRaises(GitFileNotFound):
            self._client().stream_file(
                "my-repo", "../../other-org/other-repo/raw/a.js", org_slug="my-org"
            )

        self.assertEqual(len(responses.calls), 0)


class ForgejoClientRefTest(TestCase):
    """Refs with a dot or empty segment are refused before any request; others are sent
    as one encoded segment.
    """

    def _client(self):
        return ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)

    @responses.activate
    def test_refs_with_a_dot_or_empty_segment_are_refused(self):
        client = self._client()
        for ref in [
            "",
            ".",
            "..",
            "feature/../main",
            "feature//x",
            "./main",
            "main/",
            "../../../../../repos/search?limit=50#",
        ]:
            with self.subTest(ref=ref):
                with self.assertRaises(GitRefNotFound):
                    client.get_commit("my-org", "my-repo", ref)
                with self.assertRaises(GitRefNotFound):
                    client.get_commit_diff("my-org", "my-repo", ref)
                with self.assertRaises(GitRefNotFound):
                    client.get_files_tree("my-repo", ref, org_slug="my-org")
                self.assertFalse(client.commit_exists("my-org", "my-repo", ref))

        self.assertEqual(len(responses.calls), 0)

    @responses.activate
    def test_branch_with_a_slash_is_sent_as_one_segment(self):
        responses.get(re.compile(r".*"), json={"tree": []}, status=200)

        self._client().get_files_tree("my-repo", "feature/new-ui", org_slug="my-org")
        self._client().get_commit("my-org", "my-repo", "feature/new-ui")

        self.assertTrue(
            responses.calls[0].request.url.startswith(
                f"{FORGEJO_URL}/api/v1/repos/my-org/my-repo/git/trees/feature%2Fnew-ui?"
            )
        )
        self.assertEqual(
            responses.calls[1].request.url,
            f"{FORGEJO_URL}/api/v1/repos/my-org/my-repo/git/commits/feature%2Fnew-ui",
        )

    @responses.activate
    def test_nested_path_with_spaces_and_unicode_is_kept(self):
        content = base64.b64encode(b"{}").decode()
        responses.get(re.compile(r".*"), json={"content": content}, status=200)

        data = self._client().get_file(
            "my-repo", "assets/my folder/données.json", "main", org_slug="my-org"
        )

        self.assertEqual(data, b"{}")
        self.assertTrue(
            responses.calls[0].request.url.startswith(
                f"{FORGEJO_URL}/api/v1/repos/my-org/my-repo/contents/"
                "assets/my%20folder/donn%C3%A9es.json?"
            )
        )


class ForgejoClientCommitFilesTest(TestCase):
    @responses.activate
    def test_commit_files_create(self):
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/commits",
            json={"message": "Git Repository is empty."},
            status=409,
        )
        responses.post(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/contents",
            json={"commit": {"sha": "newsha123"}},
            status=201,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        sha = client.commit_files(
            "my-repo",
            [{"path": "hello.txt", "content": "hello"}],
            "initial commit",
            "Test User",
            "test@example.com",
        )

        self.assertEqual(sha, "newsha123")
        post_body = responses.calls[1].request.body
        self.assertIn(b'"operation": "create"', post_body)

    @responses.activate
    def test_commit_files_update(self):
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/commits",
            json=[
                {
                    "sha": "existingsha",
                    "commit": {
                        "message": "previous commit",
                        "author": {
                            "name": "User",
                            "email": "u@example.com",
                            "date": "2024-01-01T00:00:00Z",
                        },
                    },
                }
            ],
            status=200,
        )
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/git/trees/main",
            json={
                "sha": "abc123",
                "tree": [{"path": "hello.txt", "type": "blob"}],
            },
            status=200,
        )
        responses.post(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/contents",
            json={"commit": {"sha": "updatedsha"}},
            status=201,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        sha = client.commit_files(
            "my-repo",
            [{"path": "hello.txt", "content": "updated"}],
            "update file",
            "Test User",
            "test@example.com",
        )

        self.assertEqual(sha, "updatedsha")
        post_body = responses.calls[2].request.body
        self.assertIn(b'"operation": "update"', post_body)

    @responses.activate
    def test_commit_files_delete(self):
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/commits",
            json=[
                {
                    "sha": "existingsha",
                    "commit": {
                        "message": "previous commit",
                        "author": {
                            "name": "User",
                            "email": "u@example.com",
                            "date": "2024-01-01T00:00:00Z",
                        },
                    },
                }
            ],
            status=200,
        )
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/git/trees/main",
            json={
                "sha": "abc123",
                "tree": [
                    {"path": "keep.txt", "type": "blob", "sha": "keepsha"},
                    {"path": "old.txt", "type": "blob", "sha": "oldsha"},
                ],
            },
            status=200,
        )
        responses.post(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/contents",
            json={"commit": {"sha": "deletedsha"}},
            status=201,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        sha = client.commit_files(
            "my-repo",
            [{"path": "new.txt", "content": "hi"}],
            "remove old, add new",
            "Test User",
            "test@example.com",
            delete_paths=["old.txt", "missing.txt"],
        )

        self.assertEqual(sha, "deletedsha")
        post_body = json.loads(responses.calls[2].request.body)
        operations = {op["operation"]: op for op in post_body["files"]}
        self.assertEqual(operations["create"]["path"], "new.txt")
        self.assertEqual(operations["delete"]["path"], "old.txt")
        self.assertEqual(operations["delete"]["sha"], "oldsha")
        self.assertNotIn("missing.txt", [op["path"] for op in post_body["files"]])

    @responses.activate
    def test_commit_files_delete_missing_path_is_noop(self):
        # Deleting a path that isn't in the repo produces no operation; with
        # nothing else to commit we return the current HEAD instead of sending
        # an empty (and rejected) commit to Forgejo.
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/commits",
            json=[
                {
                    "sha": "headsha",
                    "commit": {
                        "message": "previous commit",
                        "author": {
                            "name": "User",
                            "email": "u@example.com",
                            "date": "2024-01-01T00:00:00Z",
                        },
                    },
                }
            ],
            status=200,
        )
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/git/trees/main",
            json={"sha": "abc123", "tree": []},
            status=200,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        sha = client.commit_files(
            "my-repo",
            [],
            "nothing to do",
            "Test User",
            "test@example.com",
            delete_paths=["missing.txt"],
        )

        self.assertEqual(sha, "headsha")


class ForgejoAPIErrorTest(TestCase):
    def test_error_attributes(self):
        error = ForgejoAPIError("GET", "http://example.com/api", 404, "not found")

        self.assertEqual(error.method, "GET")
        self.assertEqual(error.url, "http://example.com/api")
        self.assertEqual(error.status_code, 404)
        self.assertEqual(error.detail, "not found")
        self.assertIn("404", str(error))

    @responses.activate
    def test_get_file_missing_raises_git_file_not_found(self):
        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )

        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/contents/missing.txt",
            json={"message": "not found"},
            status=404,
        )
        with self.assertRaises(GitFileNotFound):
            client.get_file("my-repo", "missing.txt")

    @responses.activate
    def test_get_file_raises_on_redirect(self):
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/contents/index.html",
            body="",
            status=302,
            headers={"Location": f"{FORGEJO_URL}/user/login"},
        )

        with self.assertRaises(ForgejoAPIError) as ctx:
            ForgejoClient(
                url=FORGEJO_URL, username=USERNAME, password=PASSWORD
            ).get_file("my-repo", "index.html")

        self.assertEqual(ctx.exception.status_code, 302)
        self.assertIn("/user/login", ctx.exception.detail)

    @responses.activate
    def test_get_file_other_error_propagates(self):
        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )

        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/contents/boom.txt",
            json={"message": "server error"},
            status=500,
        )
        with self.assertRaises(ForgejoAPIError) as ctx:
            client.get_file("my-repo", "boom.txt")

        self.assertEqual(ctx.exception.status_code, 500)
        self.assertEqual(ctx.exception.method, "GET")


class ForgejoClientCreateOrganizationTest(TestCase):
    @responses.activate
    def test_create_organization_success(self):
        responses.post(
            f"{FORGEJO_URL}/api/v1/orgs",
            json={"id": 1, "username": "ws-my-workspace"},
            status=201,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        result = client.create_organization("ws-my-workspace", "My Workspace")

        self.assertEqual(result["username"], "ws-my-workspace")

    @responses.activate
    def test_create_organization_already_exists(self):
        responses.post(
            f"{FORGEJO_URL}/api/v1/orgs",
            json={"message": "organization already exists"},
            status=409,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        with self.assertRaises(ForgejoAPIError) as ctx:
            client.create_organization("ws-my-workspace", "My Workspace")

        self.assertEqual(ctx.exception.status_code, 409)


class ForgejoClientCreateOrgRepositoryTest(TestCase):
    @responses.activate
    def test_create_org_repository_success(self):
        responses.post(
            f"{FORGEJO_URL}/api/v1/orgs/ws-myworkspace/repos",
            json={
                "id": 1,
                "name": "webapp-abc123",
                "full_name": "ws-myworkspace/webapp-abc123",
            },
            status=201,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        result = client.create_org_repository("ws-myworkspace", "webapp-abc123")

        self.assertEqual(result["name"], "webapp-abc123")

    @responses.activate
    def test_create_org_repository_already_exists(self):
        responses.post(
            f"{FORGEJO_URL}/api/v1/orgs/ws-myworkspace/repos",
            json={"message": "repository already exists"},
            status=409,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        with self.assertRaises(ForgejoAPIError) as ctx:
            client.create_org_repository("ws-myworkspace", "webapp-abc123")

        self.assertEqual(ctx.exception.status_code, 409)


class ForgejoClientArchiveRepositoryTest(TestCase):
    @responses.activate
    def test_archive_repository(self):
        responses.patch(
            f"{FORGEJO_URL}/api/v1/repos/ws-myworkspace/webapp-abc123",
            json={"name": "webapp-abc123", "archived": True},
            status=200,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        result = client.archive_repository("ws-myworkspace", "webapp-abc123")

        self.assertTrue(result["archived"])


class ForgejoClientMigrateRepositoryTest(TestCase):
    def setUp(self):
        self.client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )

    @responses.activate
    def test_migrate_repository_clones_from_this_server(self):
        responses.post(
            f"{FORGEJO_URL}/api/v1/repos/migrate",
            json={"name": "target-repo"},
            status=201,
        )

        result = self.client.migrate_repository(
            source_org_slug="source-org",
            source_repo_name="source-repo",
            target_org_slug="target-org",
            target_repo_name="target-repo",
            private=True,
        )

        self.assertEqual(result["name"], "target-repo")
        self.assertEqual(
            json.loads(responses.calls[0].request.body),
            {
                "clone_addr": f"{FORGEJO_URL}/source-org/source-repo.git",
                "auth_username": USERNAME,
                "auth_password": PASSWORD,
                "repo_owner": "target-org",
                "repo_name": "target-repo",
                "service": "git",
                "private": True,
            },
        )

    @responses.activate
    def test_migrate_repository_raises_when_refused(self):
        responses.post(
            f"{FORGEJO_URL}/api/v1/repos/migrate",
            json={"message": "You can not import from disallowed hosts."},
            status=422,
        )

        with self.assertRaises(ForgejoAPIError) as ctx:
            self.client.migrate_repository(
                source_org_slug="source-org",
                source_repo_name="source-repo",
                target_org_slug="target-org",
                target_repo_name="target-repo",
                private=False,
            )

        self.assertEqual(ctx.exception.status_code, 422)
        self.assertIn("disallowed hosts", ctx.exception.detail)

    @responses.activate
    def test_get_repository(self):
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/my-org/my-repo",
            json={"name": "my-repo", "private": True},
            status=200,
        )

        self.assertTrue(self.client.get_repository("my-org", "my-repo")["private"])

    @responses.activate
    def test_delete_repository(self):
        responses.delete(f"{FORGEJO_URL}/api/v1/repos/my-org/my-repo", status=204)

        self.client.delete_repository("my-org", "my-repo")

        self.assertEqual(len(responses.calls), 1)


class ForgejoClientGetFilesTreeWithOwnerTest(TestCase):
    @responses.activate
    def test_get_files_tree_with_owner(self):
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/ws-myworkspace/my-repo/git/trees/main",
            json={
                "sha": "abc123",
                "tree": [
                    {"path": "index.html", "type": "blob"},
                    {"path": "style.css", "type": "blob"},
                ],
            },
            status=200,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        tree = client.get_files_tree("my-repo", org_slug="ws-myworkspace")

        self.assertEqual(len(tree), 2)
        self.assertEqual(tree[0]["path"], "index.html")

    @responses.activate
    def test_get_files_tree_defaults_to_username(self):
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/git/trees/main",
            json={"sha": "abc", "tree": [{"path": "file.txt", "type": "blob"}]},
            status=200,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        tree = client.get_files_tree("my-repo")

        self.assertEqual(len(tree), 1)


class ForgejoClientGetFileWithOwnerTest(TestCase):
    @responses.activate
    def test_get_file_with_owner(self):
        content = base64.b64encode(b"<h1>Hello</h1>").decode()
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/ws-myworkspace/my-repo/contents/index.html",
            json={"content": content, "name": "index.html"},
            status=200,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        data = client.get_file("my-repo", "index.html", org_slug="ws-myworkspace")

        self.assertEqual(data, b"<h1>Hello</h1>")


class ForgejoClientCommitFilesWithOwnerTest(TestCase):
    @responses.activate
    def test_commit_files_with_owner(self):
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/ws-myworkspace/my-repo/commits",
            json={"message": "Git Repository is empty."},
            status=409,
        )
        responses.post(
            f"{FORGEJO_URL}/api/v1/repos/ws-myworkspace/my-repo/contents",
            json={"commit": {"sha": "newsha456"}},
            status=201,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        sha = client.commit_files(
            "my-repo",
            [{"path": "index.html", "content": "<h1>Hello</h1>"}],
            "initial commit",
            "Test User",
            "test@example.com",
            org_slug="ws-myworkspace",
        )

        self.assertEqual(sha, "newsha456")
        post_call = responses.calls[1]
        self.assertIn(b'"operation": "create"', post_call.request.body)
        self.assertIn("/repos/ws-myworkspace/my-repo/contents", post_call.request.url)


class ForgejoClientGetCommitsTest(TestCase):
    @responses.activate
    def test_get_commits(self):
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/ws-myworkspace/my-repo/commits",
            json=[
                {
                    "sha": "abc123",
                    "commit": {
                        "message": "initial commit",
                        "author": {
                            "name": "Test User",
                            "email": "test@example.com",
                            "date": "2024-01-01T00:00:00Z",
                        },
                    },
                },
                {
                    "sha": "def456",
                    "commit": {
                        "message": "second commit",
                        "author": {
                            "name": "Other User",
                            "email": "other@example.com",
                            "date": "2024-01-02T00:00:00Z",
                        },
                    },
                },
            ],
            status=200,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        commits = client.get_commits("ws-myworkspace", "my-repo")

        self.assertEqual(len(commits), 2)
        self.assertEqual(commits[0]["id"], "abc123")
        self.assertEqual(commits[0]["message"], "initial commit")

    @responses.activate
    def test_get_commits_with_pagination(self):
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/ws-myworkspace/my-repo/commits",
            json=[
                {
                    "sha": "abc",
                    "commit": {
                        "message": "msg",
                        "author": {
                            "name": "u",
                            "email": "e",
                            "date": "2024-01-01T00:00:00Z",
                        },
                    },
                }
            ],
            status=200,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        client.get_commits("ws-myworkspace", "my-repo", page=2, limit=5)

        get_call = responses.calls[0]
        self.assertIn("page=2", get_call.request.url)
        self.assertIn("limit=5", get_call.request.url)


class ForgejoClientListOrgRepositoriesTest(TestCase):
    @responses.activate
    def test_list_org_repositories(self):
        responses.get(
            f"{FORGEJO_URL}/api/v1/orgs/org-abc123/repos",
            json=[
                {"name": "repo-1", "archived": False},
                {"name": "repo-2", "archived": True},
            ],
            status=200,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        repos = client.list_org_repositories("org-abc123")

        self.assertEqual(len(repos), 2)
        self.assertEqual(repos[0]["name"], "repo-1")
        self.assertEqual(repos[1]["name"], "repo-2")

    @responses.activate
    def test_list_org_repositories_with_pagination(self):
        responses.get(
            f"{FORGEJO_URL}/api/v1/orgs/org-abc123/repos",
            json=[{"name": "repo-1", "archived": False}],
            status=200,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        client.list_org_repositories("org-abc123", page=2, limit=10)

        get_call = responses.calls[0]
        self.assertIn("page=2", get_call.request.url)
        self.assertIn("limit=10", get_call.request.url)

    @responses.activate
    def test_list_org_repositories_not_found(self):
        responses.get(
            f"{FORGEJO_URL}/api/v1/orgs/org-missing/repos",
            json={"message": "not found"},
            status=404,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        with self.assertRaises(ForgejoAPIError) as ctx:
            client.list_org_repositories("org-missing")

        self.assertEqual(ctx.exception.status_code, 404)


class ForgejoClientUnarchiveRepositoryTest(TestCase):
    @responses.activate
    def test_unarchive_repository(self):
        responses.patch(
            f"{FORGEJO_URL}/api/v1/repos/org-abc123/webapp-1",
            json={"name": "webapp-1", "archived": False},
            status=200,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        result = client.unarchive_repository("org-abc123", "webapp-1")

        self.assertFalse(result["archived"])

    @responses.activate
    def test_unarchive_repository_not_found(self):
        responses.patch(
            f"{FORGEJO_URL}/api/v1/repos/org-abc123/missing-repo",
            json={"message": "not found"},
            status=404,
        )

        client = ForgejoClient(
            url=FORGEJO_URL,
            username=USERNAME,
            password=PASSWORD,
        )
        with self.assertRaises(ForgejoAPIError) as ctx:
            client.unarchive_repository("org-abc123", "missing-repo")

        self.assertEqual(ctx.exception.status_code, 404)


class ForgejoClientFileEncodingTest(TestCase):
    @responses.activate
    def test_commit_files_text_encoding_base64_encodes_content(self):
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/commits",
            json={"message": "Git Repository is empty."},
            status=409,
        )
        responses.post(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/contents",
            json={"commit": {"sha": "sha-text"}},
            status=201,
        )

        client = ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)
        client.commit_files(
            "my-repo",
            [{"path": "hello.txt", "content": "héllo", "encoding": "TEXT"}],
            "msg",
            "u",
            "u@example.com",
        )

        body = json.loads(responses.calls[1].request.body)
        sent = body["files"][0]["content"]
        self.assertEqual(base64.b64decode(sent).decode("utf-8"), "héllo")

    @responses.activate
    def test_commit_files_base64_encoding_passes_through(self):
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/commits",
            json={"message": "Git Repository is empty."},
            status=409,
        )
        responses.post(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/contents",
            json={"commit": {"sha": "sha-bin"}},
            status=201,
        )

        # 1x1 transparent PNG bytes — must reach Forgejo intact.
        png = (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00"
            b"\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\rIDATx\x9c"
            b"c\xfa\xcf\x00\x00\x00\x02\x00\x01\xe2!\xbc\x33\x00\x00\x00\x00"
            b"IEND\xaeB`\x82"
        )
        b64 = base64.b64encode(png).decode("ascii")

        client = ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)
        client.commit_files(
            "my-repo",
            [{"path": "pixel.png", "content": b64, "encoding": "BASE64"}],
            "msg",
            "u",
            "u@example.com",
        )

        body = json.loads(responses.calls[1].request.body)
        sent = body["files"][0]["content"]
        self.assertEqual(sent, b64)
        self.assertEqual(base64.b64decode(sent), png)

    @responses.activate
    def test_get_repository_files_marks_text_files_as_text(self):
        _archive_unavailable()
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/git/trees/main",
            json={"sha": "abc", "tree": [{"path": "index.html", "type": "blob"}]},
            status=200,
        )
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/contents/index.html",
            json={"content": base64.b64encode(b"<h1>hi</h1>").decode("ascii")},
            status=200,
        )

        client = ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)
        files = client.get_repository_files("my-repo")

        self.assertEqual(len(files), 1)
        self.assertEqual(files[0]["encoding"], "TEXT")
        self.assertEqual(files[0]["content"], "<h1>hi</h1>")

    @responses.activate
    def test_get_repository_files_marks_binary_files_as_base64(self):
        _archive_unavailable()
        # PNG header contains a NULL byte, treated as binary
        png = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/git/trees/main",
            json={"sha": "abc", "tree": [{"path": "pixel.png", "type": "blob"}]},
            status=200,
        )
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/contents/pixel.png",
            json={"content": base64.b64encode(png).decode("ascii")},
            status=200,
        )

        client = ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)
        files = client.get_repository_files("my-repo")

        self.assertEqual(len(files), 1)
        self.assertEqual(files[0]["encoding"], "BASE64")
        self.assertEqual(base64.b64decode(files[0]["content"]), png)

    @responses.activate
    def test_get_repository_files_lists_too_large_blob_without_content(self):
        _archive_unavailable()
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/git/trees/main",
            json={
                "sha": "abc",
                "tree": [
                    {"path": "index.html", "type": "blob"},
                    {"path": "big.pmtiles", "type": "blob"},
                ],
            },
            status=200,
        )
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/contents/index.html",
            json={"content": base64.b64encode(b"<h1>hi</h1>").decode("ascii")},
            status=200,
        )
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/contents/big.pmtiles",
            json={"content": "", "encoding": None, "size": 108570598},
            status=200,
        )

        client = ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)
        files = client.get_repository_files("my-repo")

        by_path = {f["path"]: f for f in files}
        self.assertEqual(by_path["index.html"]["content"], "<h1>hi</h1>")
        self.assertIsNone(by_path["big.pmtiles"]["content"])
        self.assertIsNone(by_path["big.pmtiles"]["encoding"])
        self.assertTrue(by_path["big.pmtiles"]["too_large"])
        self.assertEqual(by_path["big.pmtiles"]["size"], 108570598)

    @responses.activate
    def test_get_repository_files_skips_fetching_oversized_blobs(self):
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/git/trees/main",
            json={
                "sha": "abc",
                "tree": [{"path": "big.pmtiles", "type": "blob", "size": 108570598}],
            },
            status=200,
        )

        client = ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)
        files = client.get_repository_files("my-repo")

        self.assertEqual(len(responses.calls), 1)
        self.assertEqual(
            files,
            [
                {
                    "path": "big.pmtiles",
                    "type": "file",
                    "content": None,
                    "encoding": None,
                    "size": 108570598,
                    "too_large": True,
                }
            ],
        )

    @responses.activate
    def test_get_repository_files_invalid_utf8_marked_base64(self):
        _archive_unavailable()
        # \xff is not valid as a UTF-8 lead byte, decoding fails and fallback to binary
        raw = b"\xff\xfe\xfd"
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/git/trees/main",
            json={"sha": "abc", "tree": [{"path": "blob.bin", "type": "blob"}]},
            status=200,
        )
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/contents/blob.bin",
            json={"content": base64.b64encode(raw).decode("ascii")},
            status=200,
        )

        client = ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)
        files = client.get_repository_files("my-repo")

        self.assertEqual(len(files), 1)
        self.assertEqual(files[0]["encoding"], "BASE64")
        self.assertEqual(base64.b64decode(files[0]["content"]), raw)


class ForgejoClientRepositoryArchiveTest(TestCase):
    TREE_URL = f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/git/trees/main"

    def _tree(self, *entries):
        responses.get(self.TREE_URL, json={"sha": "abc", "tree": list(entries)})

    @responses.activate
    def test_fetches_every_file_in_one_archive_request(self):
        self._tree(
            {"path": "css", "type": "tree"},
            {"path": "index.html", "type": "blob", "size": 11},
            {"path": "css/app.css", "type": "blob", "size": 7},
            {"path": "pixel.png", "type": "blob", "size": 5},
        )
        responses.get(
            ARCHIVE_URL,
            body=_zip(
                {
                    "index.html": b"<h1>hi</h1>",
                    "css/app.css": b"body {}",
                    "pixel.png": b"\x89PNG\x00",
                }
            ),
        )

        client = ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)
        by_path = {f["path"]: f for f in client.get_repository_files("my-repo")}

        self.assertEqual(len(responses.calls), 2)
        self.assertEqual(by_path["css"]["type"], "directory")
        self.assertEqual(by_path["index.html"]["content"], "<h1>hi</h1>")
        self.assertEqual(by_path["css/app.css"]["encoding"], "TEXT")
        self.assertEqual(by_path["pixel.png"]["encoding"], "BASE64")

    @responses.activate
    def test_reuses_a_tree_the_caller_already_has(self):
        responses.get(ARCHIVE_URL, body=_zip({"index.html": b"<h1>hi</h1>"}))

        client = ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)
        files = client.get_repository_files_from_tree(
            "my-repo", [{"path": "index.html", "type": "blob", "size": 11}]
        )

        self.assertEqual(len(responses.calls), 1)
        self.assertEqual(files[0]["content"], "<h1>hi</h1>")

    @responses.activate
    def test_falls_back_to_one_request_per_file_without_archive(self):
        self._tree({"path": "index.html", "type": "blob", "size": 11})
        _archive_unavailable()
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/contents/index.html",
            json={"content": base64.b64encode(b"<h1>hi</h1>").decode("ascii")},
        )

        client = ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)
        with self.assertLogs("hexa.git.forgejo", level="WARNING"):
            files = client.get_repository_files("my-repo")

        self.assertEqual(files[0]["content"], "<h1>hi</h1>")

    @responses.activate
    def test_skips_the_archive_for_a_repository_over_the_size_limit(self):
        self._tree(
            {"path": "index.html", "type": "blob", "size": 11},
            {"path": "data.json", "type": "blob", "size": MAX_INLINE_BLOB_SIZE},
        )
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/{USERNAME}/my-repo/contents/index.html",
            json={"content": base64.b64encode(b"<h1>hi</h1>").decode("ascii")},
        )

        client = ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)
        files = client.get_repository_files("my-repo")

        self.assertNotIn(ARCHIVE_URL, [call.request.url for call in responses.calls])
        self.assertTrue({f["path"]: f for f in files}["data.json"]["too_large"])


class ForgejoClientGetCommitTest(TestCase):
    @responses.activate
    def test_get_commit(self):
        sha = "abc123def456"
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/ws-myworkspace/my-repo/git/commits/{sha}",
            json={
                "sha": sha,
                "commit": {
                    "message": "Fix typo\n",
                    "author": {
                        "name": "Test User",
                        "email": "test@example.com",
                        "date": "2024-01-01T00:00:00Z",
                    },
                },
                "parents": [{"sha": "parentsha"}],
            },
            status=200,
        )

        client = ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)
        result = client.get_commit("ws-myworkspace", "my-repo", sha)

        # Flattened to the shape `get_commits` returns. What no caller reads
        # (`parents`) is dropped rather than passed through half-normalized.
        self.assertEqual(
            {
                "id": sha,
                "message": "Fix typo",
                "author_name": "Test User",
                "author_email": "test@example.com",
                "date": "2024-01-01T00:00:00Z",
            },
            result,
        )
        get_call = responses.calls[0]
        self.assertIn(f"/git/commits/{sha}", get_call.request.url)

    @responses.activate
    def test_get_commit_not_found(self):
        sha = "nonexistent"
        responses.get(
            f"{FORGEJO_URL}/api/v1/repos/ws-myworkspace/my-repo/git/commits/{sha}",
            json={"message": "object does not exist"},
            status=404,
        )

        client = ForgejoClient(url=FORGEJO_URL, username=USERNAME, password=PASSWORD)
        with self.assertRaises(ForgejoAPIError) as ctx:
            client.get_commit("ws-myworkspace", "my-repo", sha)

        self.assertEqual(ctx.exception.status_code, 404)


class ForgejoClientGetForgejoClientTest(TestCase):
    @override_settings(
        GIT_SERVER_URL="http://test-forgejo:3000",
        GIT_SERVER_ADMIN_USERNAME="admin",
        GIT_SERVER_ADMIN_PASSWORD="secret",
        GIT_SERVER_ADMIN_TOKEN="tok",
    )
    def test_get_forgejo_client(self):
        import hexa.git.forgejo as forgejo_module

        forgejo_module._forgejo_client = None
        client = get_forgejo_client()

        self.assertIsInstance(client, ForgejoClient)
        self.assertEqual(client._url, "http://test-forgejo:3000")
        self.assertEqual(client._username, "admin")
        self.assertEqual(client._session.headers["Authorization"], "token tok")

        forgejo_module._forgejo_client = None

    @override_settings(
        GIT_SERVER_URL="http://test-forgejo:3000",
        GIT_SERVER_ADMIN_USERNAME="admin",
        GIT_SERVER_ADMIN_PASSWORD="secret",
        GIT_SERVER_ADMIN_TOKEN="tok",
        GIT_SERVER_READ_TOKEN="read-tok",
    )
    def test_read_only_client_uses_the_read_token(self):
        self.addCleanup(self._reset_clients)
        self._reset_clients()

        read_client = get_forgejo_client(read_only=True)

        self.assertEqual(
            read_client._session.headers["Authorization"], "token read-tok"
        )
        self.assertEqual(
            get_forgejo_client()._session.headers["Authorization"], "token tok"
        )

    @override_settings(
        GIT_SERVER_URL="http://test-forgejo:3000",
        GIT_SERVER_ADMIN_USERNAME="admin",
        GIT_SERVER_ADMIN_PASSWORD="secret",
        GIT_SERVER_ADMIN_TOKEN="tok",
        GIT_SERVER_READ_TOKEN=None,
    )
    def test_read_only_client_falls_back_to_the_admin_client(self):
        self.addCleanup(self._reset_clients)
        self._reset_clients()

        self.assertIs(get_forgejo_client(read_only=True), get_forgejo_client())

    @staticmethod
    def _reset_clients():
        forgejo_module._forgejo_client = None
        forgejo_module._forgejo_read_client = None
