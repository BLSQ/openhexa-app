def is_safe_repo_path(path: str) -> bool:
    """Whether `path` can only name something inside a repository.

    Refused: absolute paths, and any empty, `.` or `..` segment, which an HTTP client
    would collapse and so climb out of the repository's URL. Applies to file paths and to
    refs alike, since Git also splits refs on `/` (a branch such as `feature/x`).
    Unlike `hexa.files.utils.is_safe_path`, it accepts every other name Git allows, such
    as `backup~.txt`, and does not normalise `src/../x` into something acceptable.
    """
    if not path or "\x00" in path:
        return False
    return all(segment not in ("", ".", "..") for segment in path.split("/"))
