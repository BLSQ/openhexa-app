class GitError(Exception):
    """Base class for errors raised by the git client layer.

    Lets callers handle git failures without depending on a specific backend
    (e.g. Forgejo) or on transport details such as HTTP status codes.
    """


class GitFileNotFound(GitError):
    """A requested file path does not exist in the repository."""


class GitRefNotFound(GitError):
    """A ref or commit sha that cannot name anything in the repository."""


class GitFileTooLarge(GitError):
    """A blob exists but the backend refused to return its content."""

    def __init__(self, path: str, size: int):
        self.path = path
        self.size = size
        super().__init__(
            f"{path} is too large to read through the git API ({size} bytes)"
        )


class GitServerUnavailable(GitError):
    """The git server could not answer: it timed out, refused the connection, or failed with a 5xx."""
