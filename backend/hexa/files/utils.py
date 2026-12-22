import posixpath
import re

# Bounded so that int() never meets a huge digit run, which raises past 4300 digits.
BYTE_RANGE_RE = re.compile(r"bytes=([0-9]{0,19})-([0-9]{0,19})", re.IGNORECASE)


class RangeNotSatisfiable(Exception):
    pass


def is_safe_relative_path(path: str) -> bool:
    """Whether `path`, taken as written, is relative with no empty, `.` or `..` segment.

    For paths sent on as they are, such as Git file paths and refs, which an HTTP client
    would collapse and so climb out of the repository's URL. Accepts every other name Git
    allows, such as `backup~.txt`.
    """
    if not path or "\x00" in path:
        return False
    return all(segment not in ("", ".", "..") for segment in path.split("/"))


def is_safe_path(path: str, allow_tilde: bool = False) -> bool:
    if "\x00" in path or ("~" in path and not allow_tilde):
        return False
    normalized = posixpath.normpath(path)
    # normpath turns an empty path into ".", which has always been accepted here.
    return normalized == "." or is_safe_relative_path(normalized)


def parse_byte_range(header: str | None, size: int) -> tuple[int, int] | None:
    """Inclusive (start, end) bytes requested by a `Range` header, for a file of `size` bytes.

    Returns None when the whole file should be served: no header, a malformed one, or several
    ranges, which RFC 9110 allows a server to ignore. Raises `RangeNotSatisfiable` when the
    range starts past the end of the file.
    """
    if not header:
        return None
    match = BYTE_RANGE_RE.fullmatch(header.strip())
    if match is None:
        return None
    first, last = match.groups()
    if not first and not last:
        return None

    if not first:
        suffix_length = int(last)
        if suffix_length == 0 or size == 0:
            raise RangeNotSatisfiable
        return max(size - suffix_length, 0), size - 1

    start = int(first)
    if last and int(last) < start:
        return None
    if start >= size:
        raise RangeNotSatisfiable
    end = int(last) if last else size - 1
    return start, min(end, size - 1)
