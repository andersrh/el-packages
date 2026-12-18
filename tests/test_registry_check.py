import importlib.util
import unittest
from pathlib import Path


MODULE_PATH = Path(__file__).parents[1] / "ci" / "registry-check.py"
spec = importlib.util.spec_from_file_location("registry_check", MODULE_PATH)
registry_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(registry_check)


def entry(name, version):
    return {"name": name, "version": version}


class RegistryCheckTests(unittest.TestCase):
    def test_not_published_builds(self):
        self.assertEqual(
            registry_check.decide("scx-scheds", "1.1.5-1.el10", "false", [], ".el10"),
            (True, "", "", "not-published"),
        )

    def test_same_upstream_nvr_does_not_build(self):
        entries = [entry("scx-scheds", "1.1.5-1.el10")]
        self.assertEqual(
            registry_check.decide("scx-scheds", "1.1.5-1.el10", "false", entries, ".el10"),
            (False, "", "1.1.5-1.el10", "already-published"),
        )

    def test_force_rebuild_increments_counter(self):
        entries = [
            entry("scx-scheds", "1.1.5-1.el10"),
            entry("scx-scheds", "1.1.5-1.1.el10"),
        ]
        self.assertEqual(
            registry_check.decide("scx-scheds", "1.1.5-1.el10", "true", entries, ".el10"),
            (True, ".2", "1.1.5-1.1.el10", "forced-rebuild"),
        )

    def test_newer_upstream_builds_even_with_old_rebuilds(self):
        entries = [
            entry("scx-scheds", "1.1.4-1.el10"),
            entry("scx-scheds", "1.1.4-1.2.el10"),
        ]
        self.assertEqual(
            registry_check.decide("scx-scheds", "1.1.5-1.el10", "false", entries, ".el10"),
            (True, "", "1.1.4-1.2.el10", "upstream-newer"),
        )

    def test_older_upstream_does_not_downgrade(self):
        entries = [entry("scx-scheds", "1.1.6-1.el10")]
        self.assertEqual(
            registry_check.decide("scx-scheds", "1.1.5-1.el10", "true", entries, ".el10"),
            (False, "", "1.1.6-1.el10", "registry-newer"),
        )


    def test_changed_dist_builds_even_if_old_forced_rebuild_is_newer(self):
        entries = [entry("mpv", "0.40.0-2.1.el10_3")]
        self.assertEqual(
            registry_check.decide("mpv", "0.40.0-2.el10_4", "false", entries, ".el10_4"),
            (True, "", "0.40.0-2.1.el10_3", "dist-changed"),
        )

    def test_dist_without_minor_does_not_satisfy_minor_candidate(self):
        entries = [entry("mpv", "0.40.0-2.el10")]
        self.assertEqual(
            registry_check.decide("mpv", "0.40.0-2.el10_3", "false", entries, ".el10_3"),
            (True, "", "0.40.0-2.el10", "dist-changed"),
        )

    def test_exact_minorred_dist_is_already_published(self):
        entries = [
            entry("mpv", "0.40.0-2.el10"),
            entry("mpv", "0.40.0-2.el10_3"),
        ]
        self.assertEqual(
            registry_check.decide("mpv", "0.40.0-2.el10_3", "false", entries, ".el10_3"),
            (False, "", "0.40.0-2.el10_3", "already-published"),
        )

    def test_subpackages_are_ignored(self):
        entries = [entry("scx-scheds-devel", "1.1.5-1.el10")]
        self.assertEqual(
            registry_check.decide("scx-scheds", "1.1.5-1.el10", "false", entries, ".el10"),
            (True, "", "", "not-published"),
        )


if __name__ == "__main__":
    unittest.main()
