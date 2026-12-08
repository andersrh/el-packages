import importlib.util
import unittest
from pathlib import Path


MODULE_PATH = Path(__file__).parents[1] / "ci" / "latest-epel-branch.py"
spec = importlib.util.spec_from_file_location("latest_epel_branch", MODULE_PATH)
latest_epel_branch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(latest_epel_branch)


class LatestEpelBranchTests(unittest.TestCase):
    def test_selects_highest_numeric_minor(self):
        branches = ["epel10", "epel10.2", "epel10.10", "epel10.3", "epel9.9"]
        self.assertEqual(
            latest_epel_branch.latest_minor_branch(branches, "10"),
            ("epel10.10", 10),
        )

    def test_ignores_non_minor_epel_branch(self):
        with self.assertRaises(ValueError):
            latest_epel_branch.latest_minor_branch(["epel10", "epel9.3"], "10")


if __name__ == "__main__":
    unittest.main()
