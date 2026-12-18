import importlib.util
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


MODULE_PATH = Path(__file__).parents[1] / "ci" / "check-mock-results.py"
spec = importlib.util.spec_from_file_location("check_mock_results", MODULE_PATH)
check_mock_results = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_mock_results)


class CheckMockResultsTests(unittest.TestCase):
    def validate_with_tags(self, files, package="mpv", expected="0.40.0-2.el10_3"):
        with tempfile.TemporaryDirectory() as td:
            for filename in files:
                (Path(td) / filename).write_bytes(b"")
            tags = {
                filename: (
                    filename.rsplit("-0.40.0-", 1)[0],
                    "0.40.0-" + filename.rsplit("-0.40.0-", 1)[1].split(".x86_64.rpm", 1)[0],
                )
                for filename in files
            }

            def fake_tags(path):
                return tags[Path(path).name]

            with (
                patch.object(check_mock_results, "rpm_name_nvr", side_effect=fake_tags),
                patch("sys.stdout", io.StringIO()),
            ):
                return check_mock_results.validate(package, expected, td)

    def test_exact_main_package_nvr_passes(self):
        self.assertEqual(
            self.validate_with_tags([
                "mpv-0.40.0-2.el10_3.x86_64.rpm",
                "mpv-libs-0.40.0-2.el10_3.x86_64.rpm",
            ]),
            "",
        )

    def test_wrong_dist_is_an_error(self):
        error = self.validate_with_tags(["mpv-0.40.0-2.el10.x86_64.rpm"])
        self.assertIn("expected mpv 0.40.0-2.el10_3", error)
        self.assertIn("0.40.0-2.el10", error)

    def test_missing_main_package_is_an_error(self):
        error = self.validate_with_tags(["mpv-libs-0.40.0-2.el10_3.x86_64.rpm"])
        self.assertIn("no binary RPM named mpv", error)

    def test_missing_binary_rpms_is_an_error(self):
        self.assertIn("no binary RPMs", self.validate_with_tags([]))


if __name__ == "__main__":
    unittest.main()
