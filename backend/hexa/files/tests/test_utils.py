from unittest import TestCase

from hexa.files.utils import (
    RangeNotSatisfiable,
    is_safe_path,
    is_safe_relative_path,
    parse_byte_range,
)

UNSAFE_PATHS = [
    "/etc/passwd",
    "/var/log/syslog",
    "..",
    "../etc/passwd",
    "../../secret",
    "foo/../..",
    "foo/bar/../../../secret",
    "foo/./../../secret",
    "foo//../../secret",
    "//etc/passwd",
    "foo\x00bar",
    "~/secret",
]

SAFE_PATHS = [
    "file.txt",
    "foo/bar/baz.txt",
    ".",
    "",
    ".hidden",
    "foo/../bar",
    "foo/./bar",
    "foo//bar",
    "a/b/c/d/e/f.txt",
    "..hidden",
    "...hidden",
    "foo/..bar",
]


class IsSafePathTest(TestCase):
    def test_unsafe_paths(self):
        for path in UNSAFE_PATHS:
            with self.subTest(path=path):
                self.assertFalse(is_safe_path(path))

    def test_safe_paths(self):
        for path in SAFE_PATHS:
            with self.subTest(path=path):
                self.assertTrue(is_safe_path(path))

    def test_tilde_is_rejected_unless_allowed(self):
        for path in ["~/secret", "data~backup.csv", "~$report.xlsx"]:
            with self.subTest(path=path):
                self.assertFalse(is_safe_path(path))
                self.assertTrue(is_safe_path(path, allow_tilde=True))
        self.assertFalse(is_safe_path("~/../../secret", allow_tilde=True))


class IsSafeRelativePathTest(TestCase):
    def test_accepts_names_git_allows(self):
        for path in [
            "index.html",
            "src/index.html",
            "backup~.txt",
            "assets/my folder/données.json",
            "feature/new-ui",
            "a..b/c.d",
        ]:
            with self.subTest(path=path):
                self.assertTrue(is_safe_relative_path(path))

    def test_refuses_paths_that_could_leave_the_repository(self):
        for path in [
            "",
            ".",
            "..",
            "./index.html",
            "src//index.html",
            "src/../index.html",
            "../other-org/other-repo",
            "/etc/passwd",
            "src/",
            "index.html\x00.png",
        ]:
            with self.subTest(path=path):
                self.assertFalse(is_safe_relative_path(path))


class ParseByteRangeTest(TestCase):
    def test_served_in_full(self):
        for header in [
            None,
            "",
            "bytes=-",
            "items=0-10",
            "bytes=abc-def",
            "bytes=0-10,20-30",
            "bytes=10-5",
            "bytes=" + "1" * 5000 + "-",
            "bytes=0-" + "9" * 5000,
            "bytes=\u0661-\u0662",
        ]:
            with self.subTest(header=header):
                self.assertIsNone(parse_byte_range(header, 100))

    def test_ranges(self):
        for header, expected in [
            ("bytes=0-9", (0, 9)),
            ("bytes=10-", (10, 99)),
            ("bytes=-10", (90, 99)),
            ("bytes=-500", (0, 99)),
            ("bytes=90-500", (90, 99)),
            ("bytes=99-99", (99, 99)),
            ("Bytes=0-9", (0, 9)),
            ("BYTES=-10", (90, 99)),
        ]:
            with self.subTest(header=header):
                self.assertEqual(parse_byte_range(header, 100), expected)

    def test_not_satisfiable(self):
        for header, size in [
            ("bytes=100-", 100),
            ("bytes=200-300", 100),
            ("bytes=-0", 100),
            ("bytes=0-", 0),
            ("bytes=-10", 0),
        ]:
            with self.subTest(header=header, size=size):
                with self.assertRaises(RangeNotSatisfiable):
                    parse_byte_range(header, size)
