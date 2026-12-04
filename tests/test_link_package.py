import importlib.util
import io
import os
import unittest
from pathlib import Path
from unittest.mock import patch


MODULE_PATH = Path(__file__).parents[1] / "ci" / "link-package.py"
spec = importlib.util.spec_from_file_location("link_package", MODULE_PATH)
link_package = importlib.util.module_from_spec(spec)
spec.loader.exec_module(link_package)


class LinkPackageTests(unittest.TestCase):
    def run_main(self, entries, *extra_args):
        argv = [
            "link-package.py",
            "https://forge.example.com",
            "anders",
            "rpm",
            "scx-scheds",
            "el-packages",
            *extra_args,
        ]
        with (
            patch.object(link_package, "package_entries", return_value=entries),
            patch.object(link_package, "request_json") as request,
            patch.dict(os.environ, {"FORGEJO_TOKEN": "token"}),
            patch("sys.stdout", io.StringIO()),
        ):
            link_package.main(argv)
        return request

    def test_already_linked_does_not_post(self):
        request = self.run_main([
            {"name": "scx-scheds", "repository": {"name": "el-packages"}}
        ])
        request.assert_not_called()

    def test_unlinked_package_posts_to_link_endpoint(self):
        request = self.run_main([
            {"name": "scx-scheds", "repository": None}
        ])
        request.assert_called_once_with(
            "https://forge.example.com/api/v1/packages/anders/rpm/scx-scheds/-/link/el-packages",
            "token",
            method="POST",
        )

    def test_missing_package_can_be_skipped(self):
        request = self.run_main([], "--missing-ok")
        request.assert_not_called()

    def test_missing_package_is_an_error_without_missing_ok(self):
        with self.assertRaises(SystemExit):
            self.run_main([])


if __name__ == "__main__":
    unittest.main()
