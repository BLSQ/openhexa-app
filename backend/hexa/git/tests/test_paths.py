from django.test import SimpleTestCase

from hexa.git.paths import is_safe_repo_path


class IsSafeRepoPathTest(SimpleTestCase):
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
                self.assertTrue(is_safe_repo_path(path))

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
                self.assertFalse(is_safe_repo_path(path))
