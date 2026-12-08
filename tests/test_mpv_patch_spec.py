import subprocess
import tempfile
import unittest
from pathlib import Path


PATCH = Path(__file__).parents[1] / "packages" / "mpv" / "patch-spec.py"
SPEC_SNIPPET = """%bcond x11 %[%{undefined rhel} || 0%{?rhel} < 10]
Name: mpv
Version: 0.40.0
Release: 1%{?dist}
"""


class MpvPatchSpecTests(unittest.TestCase):
    def run_patch(self, text):
        with tempfile.TemporaryDirectory() as td:
            spec = Path(td) / "mpv.spec"
            spec.write_text(text, encoding="utf-8")
            return subprocess.run(
                [str(PATCH), str(spec)],
                text=True,
                capture_output=True,
            ), spec.read_text(encoding="utf-8")

    def test_enables_x11_and_increments_release(self):
        result, patched = self.run_patch(SPEC_SNIPPET)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("%bcond x11 1\n", patched)
        self.assertIn("Release: 2%{?dist}\n", patched)

    def test_fails_loudly_if_x11_anchor_changes(self):
        result, _ = self.run_patch(SPEC_SNIPPET.replace("%bcond", "%bcond_extra"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("review the upstream spec", result.stderr)


if __name__ == "__main__":
    unittest.main()
