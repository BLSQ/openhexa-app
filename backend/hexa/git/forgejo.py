import base64
import io
import logging
import zipfile
from urllib.parse import quote

import requests
from django.conf import settings

from hexa.core.text_files import decode_text
from hexa.files.utils import is_safe_relative_path
from hexa.git.client import GitClient
from hexa.git.enums import FileEncoding, TreeEntryType
from hexa.git.exceptions import (
    GitError,
    GitFileNotFound,
    GitFileTooLarge,
    GitRefNotFound,
    GitServerUnavailable,
)

logger = logging.getLogger(__name__)

MAX_INLINE_BLOB_SIZE = 10 * 1024 * 1024
REQUEST_TIMEOUT = (5, 30)
MIGRATE_TIMEOUT = (5, 300)


def _commit_summary(payload: dict, *, fallback_id: str = "") -> dict:
    """Flatten a Forgejo commit payload into the shape every caller actually wants."""
    commit = payload.get("commit") or {}
    author = commit.get("author") or {}
    return {
        "id": payload.get("sha") or fallback_id,
        # A trailing newline is an artefact of how the message was written.
        "message": (commit.get("message") or "").strip(),
        "author_name": author.get("name", ""),
        "author_email": author.get("email", ""),
        "date": author.get("date", ""),
    }


class ForgejoAPIError(GitError):
    """A Forgejo call came back with an unexpected status.

    A `GitError`, in case a caller needs only "git is not answering";
    the status code is here for whoever acts on a specific one.
    """

    def __init__(self, method: str, url: str, status_code: int, detail: str = ""):
        self.method = method
        self.url = url
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"{method} {url}: {status_code} {detail}")

    @property
    def already_exists(self) -> bool:
        return self.status_code == 409 or (
            self.status_code == 403 and "already exist" in self.detail.lower()
        )


class ForgejoServerError(ForgejoAPIError, GitServerUnavailable):
    """Forgejo, or the proxy in front of it, failed with a 5xx."""


def _is_failure_status(status_code: int) -> bool:
    return status_code >= 300


def _api_error(method: str, url: str, response: requests.Response) -> ForgejoAPIError:
    error_class = ForgejoServerError if response.status_code >= 500 else ForgejoAPIError
    return error_class(method, url, response.status_code, _failure_detail(response))


def _failure_detail(response: requests.Response) -> str:
    """Describe a failed response, naming the target of an unfollowed redirect."""
    location = response.headers.get("Location")
    if location:
        return f"redirected to {location}"
    return response.text


def _ref_segment(ref: str) -> str:
    """Encode a ref or commit sha as a single URL path segment.

    Refs reach the client from API callers. Unencoded, `/`, `?` or `#` in one would let it
    point the admin-authenticated request at another Forgejo endpoint or repository. Dot and
    empty segments are refused before encoding, so the check does not rely on every layer
    between here and Forgejo keeping `%2F` encoded.
    """
    if not is_safe_relative_path(ref):
        raise GitRefNotFound(ref)
    return quote(ref, safe="")


def _file_path(path: str) -> str:
    """Encode a repository file path for a URL, refusing dot and empty segments.

    The HTTP client collapses `..` segments before sending, so they would climb out of the
    repository; no file in a git tree can have such a path anyway.
    """
    if not is_safe_relative_path(path):
        raise GitFileNotFound(path)
    return quote(path, safe="/")


class ForgejoClient(GitClient):
    def __init__(
        self, *, url: str, username: str, password: str, token: str | None = None
    ):
        self._url = url.rstrip("/")
        self._username = username
        self._password = password
        self._session = requests.Session()
        if token:
            self._session.headers["Authorization"] = f"token {token}"
        else:
            self._session.auth = (username, password)

    def _send(self, method: str, url: str, **kwargs) -> requests.Response:
        kwargs.setdefault("timeout", REQUEST_TIMEOUT)
        try:
            return self._session.request(method, url, allow_redirects=False, **kwargs)
        except (requests.Timeout, requests.ConnectionError) as e:
            raise GitServerUnavailable(f"{method} {url}: {e}") from e

    def _request(self, method: str, path: str, **kwargs) -> requests.Response:
        url = f"{self._url}/api/v1{path}"
        response = self._send(method, url, **kwargs)
        if _is_failure_status(response.status_code):
            raise _api_error(method.upper(), url, response)
        return response

    def create_organization(self, org_slug: str, display_name: str) -> dict:
        response = self._request(
            "POST",
            "/orgs",
            json={
                "username": org_slug,
                "full_name": display_name,
                "visibility": "private",
            },
        )
        return response.json()

    def create_repository(self, repo_name: str) -> dict:
        response = self._request(
            "POST",
            "/user/repos",
            json={
                "name": repo_name,
                "auto_init": True,
                "default_branch": "main",
            },
        )
        return response.json()

    def create_org_repository(
        self, org_slug: str, repo_name: str, *, auto_init: bool = True
    ) -> dict:
        response = self._request(
            "POST",
            f"/orgs/{org_slug}/repos",
            json={
                "name": repo_name,
                "auto_init": auto_init,
                "default_branch": "main",
            },
        )
        return response.json()

    def protect_branch(
        self, org_slug: str, repo_name: str, branch: str = "main"
    ) -> dict:
        response = self._request(
            "POST",
            f"/repos/{org_slug}/{repo_name}/branch_protections",
            json={
                "rule_name": branch,
                "enable_push": True,
                "block_admin_merge_override": True,
            },
        )
        return response.json()

    def add_collaborator(
        self, org_slug: str, repo_name: str, username: str, permission: str = "write"
    ) -> None:
        self._request(
            "PUT",
            f"/repos/{org_slug}/{repo_name}/collaborators/{username}",
            json={"permission": permission},
        )

    def ensure_user(self, username: str, password: str, email: str) -> None:
        """Create the user via the admin API, resyncing the password if it exists.

        Requires the client to be authenticated as a Forgejo admin. On a rotated
        password the PATCH keeps the account in sync so the proxy can keep
        authenticating as it.
        """
        if username == self._username:
            raise ValueError("Impossible to modify the current user.")

        try:
            self._request(
                "POST",
                "/admin/users",
                json={
                    "username": username,
                    "email": email,
                    "password": password,
                    "must_change_password": False,
                },
            )
            return
        except ForgejoAPIError as e:
            if not (e.status_code == 409 or "exist" in e.detail.lower()):
                raise

        self._request(
            "PATCH",
            f"/admin/users/{username}",
            json={
                "password": password,
                "must_change_password": False,
            },
        )

    def list_org_repositories(
        self, org_slug: str, page: int = 1, limit: int = 50
    ) -> list[dict]:
        response = self._request(
            "GET",
            f"/orgs/{org_slug}/repos",
            params={"page": page, "limit": limit},
        )
        return response.json()

    def unarchive_repository(self, org_slug: str, repo_name: str) -> dict:
        response = self._request(
            "PATCH",
            f"/repos/{org_slug}/{repo_name}",
            json={"archived": False},
        )
        return response.json()

    def archive_repository(self, org_slug: str, repo_name: str) -> dict:
        response = self._request(
            "PATCH",
            f"/repos/{org_slug}/{repo_name}",
            json={"archived": True},
        )
        return response.json()

    def get_repository(self, org_slug: str, repo_name: str) -> dict:
        response = self._request("GET", f"/repos/{org_slug}/{repo_name}")
        return response.json()

    def delete_repository(self, org_slug: str, repo_name: str) -> None:
        self._request("DELETE", f"/repos/{org_slug}/{repo_name}")

    def migrate_repository(
        self,
        *,
        source_org_slug: str,
        source_repo_name: str,
        target_org_slug: str,
        target_repo_name: str,
        private: bool,
    ) -> dict:
        """Clone a repository of this server into a new one, keeping its full history.

        Forgejo runs a ``git clone --mirror`` itself, so every branch, tag and
        commit sha is kept and nothing goes through the contents API size limit.
        The clone address is this client's own URL, which Forgejo only accepts
        when its host is listed in ``[migrations] ALLOWED_DOMAINS``: by default it
        refuses to import from private network addresses, itself included.
        Credentials go in their own fields since Forgejo rejects them in the URL.
        """
        response = self._request(
            "POST",
            "/repos/migrate",
            json={
                "clone_addr": f"{self._url}/{source_org_slug}/{source_repo_name}.git",
                "auth_username": self._username,
                "auth_password": self._password,
                "repo_owner": target_org_slug,
                "repo_name": target_repo_name,
                "service": "git",
                "private": private,
            },
            timeout=MIGRATE_TIMEOUT,
        )
        return response.json()

    def get_files_tree(
        self, repo_name: str, ref: str = "main", *, org_slug: str | None = None
    ) -> list[dict]:
        org_slug = org_slug or self._username
        response = self._request(
            "GET",
            f"/repos/{org_slug}/{repo_name}/git/trees/{_ref_segment(ref)}",
            params={"recursive": "true"},
        )
        return response.json().get("tree", [])

    def get_file(
        self,
        repo_name: str,
        path: str,
        ref: str = "main",
        *,
        org_slug: str | None = None,
    ) -> bytes:
        org_slug = org_slug or self._username
        file_path = _file_path(path)
        try:
            response = self._request(
                "GET",
                f"/repos/{org_slug}/{repo_name}/contents/{file_path}",
                params={"ref": ref},
            )
        except ForgejoAPIError as e:
            if e.status_code == 404:
                raise GitFileNotFound(path) from e
            raise
        payload = response.json()
        content = payload.get("content", "")
        size = payload.get("size", 0)
        if not content and size > 0:
            raise GitFileTooLarge(path, size)
        return base64.b64decode(content)

    def stream_file(
        self,
        repo_name: str,
        path: str,
        ref: str = "main",
        *,
        org_slug: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> requests.Response:
        org_slug = org_slug or self._username
        url = f"{self._url}/api/v1/repos/{org_slug}/{repo_name}/raw/{_file_path(path)}"
        response = self._send(
            "GET",
            url,
            params={"ref": ref},
            headers={"Accept-Encoding": "identity", **(headers or {})},
            stream=True,
        )
        if response.status_code == 404:
            response.close()
            raise GitFileNotFound(path)
        if response.status_code != 416 and _is_failure_status(response.status_code):
            error = _api_error("GET", url, response)
            response.close()
            raise error
        return response

    def commit_files(
        self,
        repo_name: str,
        files: list[dict],
        message: str,
        author_name: str,
        author_email: str,
        *,
        org_slug: str | None = None,
        delete_paths: list[str] | None = None,
    ) -> str:
        org_slug = org_slug or self._username
        commits = self.get_commits(org_slug, repo_name, limit=1)
        if commits:
            existing_tree = {
                entry["path"]: entry.get("sha", "")
                for entry in self.get_files_tree(repo_name, org_slug=org_slug)
            }
        else:
            existing_tree = {}

        operations = []
        for file in files:
            path = file["path"]
            is_update = path in existing_tree
            content = file["content"]
            if file.get("encoding") == FileEncoding.BASE64:
                encoded = content
            else:  # text encoding
                encoded = base64.b64encode(content.encode()).decode()
            op = {
                "operation": "update" if is_update else "create",
                "path": path,
                "content": encoded,
            }
            if is_update:
                op["sha"] = existing_tree[path]
            operations.append(op)

        for path in delete_paths or []:
            if path in existing_tree:
                operations.append(
                    {
                        "operation": "delete",
                        "path": path,
                        "sha": existing_tree[path],
                    }
                )

        if not operations:
            return commits[0]["id"] if commits else ""

        branch_key = "branch" if existing_tree else "new_branch"
        response = self._request(
            "POST",
            f"/repos/{org_slug}/{repo_name}/contents",
            json={
                branch_key: "main",
                "message": message,
                "author": {
                    "name": author_name,
                    "email": author_email,
                },
                "files": operations,
            },
        )
        return response.json().get("commit", {}).get("sha", "")

    def get_repository_files(
        self,
        repo_name: str,
        ref: str = "main",
        *,
        org_slug: str | None = None,
    ) -> list[dict]:
        tree = self.get_files_tree(repo_name, ref, org_slug=org_slug)
        return self.get_repository_files_from_tree(
            repo_name, tree, ref, org_slug=org_slug
        )

    def get_repository_files_from_tree(
        self,
        repo_name: str,
        tree: list[dict],
        ref: str = "main",
        *,
        org_slug: str | None = None,
    ) -> list[dict]:
        """Return the entries of `tree` as a flat list with path, type, content, and encoding.

        Content is either UTF-8 (for text files) or base64 (for binary files).
        To detect if a blob is binary, check for a NULL byte or a failed UTF-8 decode.
        Blobs too large to read carry too_large=True and no content.
        """
        try:
            archived = self._archive_contents(repo_name, ref, org_slug, tree)
        except (ForgejoAPIError, zipfile.BadZipFile):
            # Archives can be disabled on the server; per-file requests still work.
            logger.warning(
                "Archive of %s/%s@%s unavailable, fetching files one by one",
                org_slug or self._username,
                repo_name,
                ref,
                exc_info=True,
            )
            archived = {}
        nodes: list[dict] = []

        for entry in tree:
            path = entry.get("path", "")
            entry_type = entry.get("type", "")

            if entry_type == TreeEntryType.TREE:
                nodes.append(
                    {
                        "path": path,
                        "type": "directory",
                        "content": None,
                        "encoding": None,
                        "size": None,
                        "too_large": False,
                    }
                )
                continue
            if entry_type != TreeEntryType.BLOB:
                continue

            size = entry.get("size") or 0
            too_large_node = {
                "path": path,
                "type": "file",
                "content": None,
                "encoding": None,
                "size": size,
                "too_large": True,
            }
            if size >= MAX_INLINE_BLOB_SIZE:
                nodes.append(too_large_node)
                continue

            raw = archived.get(path)
            if raw is None:
                try:
                    raw = self.get_file(repo_name, path, ref, org_slug=org_slug)
                except GitFileTooLarge as e:
                    nodes.append({**too_large_node, "size": e.size})
                    continue
            text = decode_text(raw)
            if text is not None:
                content, encoding = text, FileEncoding.TEXT
            else:
                content = base64.b64encode(raw).decode("ascii")
                encoding = FileEncoding.BASE64

            nodes.append(
                {
                    "path": path,
                    "type": "file",
                    "content": content,
                    "encoding": encoding,
                    "size": size,
                    "too_large": False,
                }
            )

        return nodes

    def _archive_contents(
        self, repo_name: str, ref: str, org_slug: str | None, tree: list[dict]
    ) -> dict[str, bytes]:
        """Every blob of `ref` by path, from one archive download instead of one request
        per file, or nothing when the repository is too large to archive.

        An archive holds every file, so it is only used when the whole repository fits
        under MAX_INLINE_BLOB_SIZE: a large blob must not be downloaded only to be skipped.
        """
        sizes = [
            e.get("size") or 0 for e in tree if e.get("type") == TreeEntryType.BLOB
        ]
        if not sizes or sum(sizes) > MAX_INLINE_BLOB_SIZE:
            return {}
        org_slug = org_slug or self._username
        response = self._request(
            "GET",
            f"/repos/{org_slug}/{repo_name}/archive/{_ref_segment(ref)}.zip",
        )
        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            # Entries sit under a top-level `<repo>/` directory.
            return {
                name.split("/", 1)[1]: archive.read(name)
                for name in archive.namelist()
                if "/" in name and not name.endswith("/")
            }

    def get_commit(self, org_slug: str, repo_name: str, sha: str) -> dict:
        response = self._request(
            "GET", f"/repos/{org_slug}/{repo_name}/git/commits/{_ref_segment(sha)}"
        )
        return _commit_summary(response.json(), fallback_id=sha)

    def get_commit_diff(self, org_slug: str, repo_name: str, sha: str) -> str:
        response = self._request(
            "GET", f"/repos/{org_slug}/{repo_name}/git/commits/{_ref_segment(sha)}.diff"
        )
        return response.text

    def commit_exists(self, org_slug: str, repo_name: str, sha: str) -> bool:
        try:
            self._request(
                "GET",
                f"/repos/{org_slug}/{repo_name}/git/commits/{_ref_segment(sha)}",
            )
            return True
        except GitRefNotFound:
            return False
        except ForgejoAPIError as e:
            if e.status_code == 404:
                return False
            raise

    def get_commits(
        self,
        org_slug: str,
        repo_name: str,
        ref: str = "main",
        page: int = 1,
        limit: int = 20,
    ) -> list[dict]:
        try:
            response = self._request(
                "GET",
                f"/repos/{org_slug}/{repo_name}/commits",
                params={"sha": ref, "page": page, "limit": limit},
            )
        except ForgejoAPIError as e:
            if e.status_code == 409:
                return []
            raise
        return [_commit_summary(commit) for commit in response.json()]


_forgejo_client: ForgejoClient | None = None
_forgejo_read_client: ForgejoClient | None = None


def get_forgejo_client(*, read_only: bool = False) -> GitClient:
    """The client for the Forgejo server.

    With `read_only`, it authenticates with GIT_SERVER_READ_TOKEN, which can only read
    repositories, so a request a user manages to steer cannot reach the admin API or write.
    Until that token is set, it falls back to the admin client.
    """
    global _forgejo_client, _forgejo_read_client
    if read_only and settings.GIT_SERVER_READ_TOKEN:
        if _forgejo_read_client is None:
            _forgejo_read_client = ForgejoClient(
                url=settings.GIT_SERVER_URL,
                username=settings.GIT_SERVER_ADMIN_USERNAME,
                password="",
                token=settings.GIT_SERVER_READ_TOKEN,
            )
        return _forgejo_read_client
    if _forgejo_client is None:
        _forgejo_client = ForgejoClient(
            url=settings.GIT_SERVER_URL,
            username=settings.GIT_SERVER_ADMIN_USERNAME,
            password=settings.GIT_SERVER_ADMIN_PASSWORD,
            token=settings.GIT_SERVER_ADMIN_TOKEN,
        )
    return _forgejo_client
