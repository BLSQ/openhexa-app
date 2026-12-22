import logging
from collections import namedtuple

from django.conf import settings
from django.db import models

from hexa.core.text_files import TextFiles
from hexa.git.client import GitClient
from hexa.git.forgejo import ForgejoAPIError, get_forgejo_client
from hexa.git.repo_file_source import GitRepoFileSource
from hexa.user_management.models import User

logger = logging.getLogger(__name__)

GitOrg = namedtuple("GitOrg", ["slug", "display_name"])


class GitRepoMixin(models.Model):
    """A model whose history lives in a git repository of its own."""

    repository = models.CharField(max_length=255, unique=True)

    class Meta:
        abstract = True

    @property
    def git_org(self) -> GitOrg:
        raise NotImplementedError("Child classes must implement the org property")

    @property
    def client(self) -> GitClient:
        return get_forgejo_client()

    @property
    def read_client(self) -> GitClient:
        return get_forgejo_client(read_only=True)

    @property
    def has_history(self) -> bool:
        """Whether the repository exists on the server and holds something to read.

        True by default. If the model can be created without a repository, it overrides this.
        """
        return True

    def get_versions(self, page: int = 1, per_page: int = 20) -> dict:
        if not self.has_history:
            return {"items": [], "page": page}
        return {
            "items": self.read_client.get_commits(
                self.git_org.slug, self.repository, page=page, limit=per_page
            ),
            "page": page,
        }

    def get_text_files(self, ref: str = "main") -> TextFiles:
        """The repository's files for glob, grep and read: the text of each file, or None
        for binary and too large ones. Loaded like the file tree editors see it, so
        whatever a proposal can patch can be read first.
        """
        return TextFiles(
            GitRepoFileSource(
                self.read_client,
                self.repository,
                ref,
                org_slug=self.git_org.slug,
            )
        )

    def get_commit_diff(self, sha: str) -> dict:
        return {
            **self.read_client.get_commit(self.git_org.slug, self.repository, sha),
            "raw_diff": self.read_client.get_commit_diff(
                self.git_org.slug, self.repository, sha
            ),
        }

    def create_repo(self, *, files: list[dict] | None = None, user: User) -> str:
        try:
            self.client.create_org_repository(
                self.git_org.slug, self.repository, auto_init=not files
            )
            self._configure_repo()
        except ForgejoAPIError as e:
            if e.status_code == 409:
                logger.warning(
                    "Repository %s/%s already exists, reusing it",
                    self.git_org.slug,
                    self.repository,
                )
            else:
                raise

        if files:
            return self.client.commit_files(
                repo_name=self.repository,
                files=files,
                message="Initial content",
                author_name=user.display_name,
                author_email=user.email,
                org_slug=self.git_org.slug,
            )
        commits = self.client.get_commits(self.git_org.slug, self.repository, limit=1)
        return commits[0]["id"]

    def copy_repo_from(self, source: "GitRepoMixin") -> None:
        """Create this repository as a full copy of ``source``, on the same server.

        Branch protection and collaborators are repository settings, not git
        data, so the copy does not carry them and they are applied again. If that
        fails the copy is deleted, so a retry does not hit an unprotected leftover
        under the same name.
        """
        source_repo = self.client.get_repository(source.git_org.slug, source.repository)
        self.client.migrate_repository(
            source_org_slug=source.git_org.slug,
            source_repo_name=source.repository,
            target_org_slug=self.git_org.slug,
            target_repo_name=self.repository,
            private=source_repo["private"],
        )
        try:
            self._configure_repo()
        except Exception:
            self.delete_repo()
            raise

    def archive_repo(self):
        self.client.archive_repository(self.git_org.slug, self.repository)

    def delete_repo(self):
        self.client.delete_repository(self.git_org.slug, self.repository)

    def _configure_repo(self):
        self.client.protect_branch(self.git_org.slug, self.repository)
        if settings.GIT_PROXY_USERNAME:
            self.client.add_collaborator(
                self.git_org.slug, self.repository, settings.GIT_PROXY_USERNAME
            )
