"""Offline unit tests for tools/install.py."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools import install  # noqa: E402


class TestInstaller(unittest.TestCase):
    def test_default_ide_paths_contains_expected_presets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            paths = install.default_ide_paths(home=Path(tmp))
            self.assertEqual(
                set(paths.keys()),
                {"antigravity", "claude", "codex", "agents", "hermes"},
            )
            for path in paths.values():
                self.assertEqual(path.name, install.SKILL_NAME)

    def test_detect_available_ides(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / ".agents" / "skills").mkdir(parents=True)
            (home / ".claude" / "skills").mkdir(parents=True)
            detected = install.detect_available_ides(home=home)
            self.assertEqual(sorted(detected), ["agents", "claude"])

    def test_resolve_targets_deduplicates_and_appends_skill_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            custom = home / "my-custom-skills"
            targets = install.resolve_targets(
                ["claude", "claude"],
                custom_targets=[custom],
                home=home,
            )
            self.assertEqual(len(targets), 2)
            self.assertEqual(targets[0][0], "claude")
            self.assertEqual(targets[1][0], "custom")
            self.assertEqual(targets[1][1], custom / install.SKILL_NAME)

    def test_resolve_targets_invalid_ide_raises(self) -> None:
        with self.assertRaises(ValueError):
            install.resolve_targets(["unknown-ide"])

    def test_install_copy_with_and_without_templates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dest_full = Path(tmp) / "full" / install.SKILL_NAME
            res_full = install.install_to_target("custom", dest_full, mode="copy")
            self.assertEqual(res_full.status, "installed")
            self.assertTrue((dest_full / "SKILL.md").is_file())
            self.assertTrue((dest_full / "templates" / "test_repo_integrity.py").is_file())
            self.assertTrue((dest_full / "templates" / ".github" / "PULL_REQUEST_TEMPLATE.md").is_file())
            self.assertTrue((dest_full / "tools" / "doctor.py").is_file())
            self.assertTrue((dest_full / "tools" / "bootstrap_github.py").is_file())
            self.assertTrue((dest_full / "docs" / "branching.md").is_file())
            self.assertTrue((dest_full / "docs" / "troubleshooting.md").is_file())

            dest_min = Path(tmp) / "min" / install.SKILL_NAME
            res_min = install.install_to_target(
                "custom", dest_min, mode="copy", include_templates=False
            )
            self.assertEqual(res_min.status, "installed")
            self.assertTrue((dest_min / "SKILL.md").is_file())
            self.assertFalse((dest_min / "templates").exists())
            self.assertFalse((dest_min / "tools").exists())
            self.assertFalse((dest_min / "docs").exists())

    def test_install_dry_run_makes_no_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "dry" / install.SKILL_NAME
            res = install.install_to_target("custom", dest, mode="copy", dry_run=True)
            self.assertEqual(res.status, "planned")
            self.assertFalse(dest.exists())

    def test_cli_list_and_dry_run_json(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = install.main(["--list", "--json"])
        self.assertEqual(code, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["skill"], install.SKILL_NAME)
        self.assertGreaterEqual(len(data["presets"]), 5)

        with tempfile.TemporaryDirectory() as tmp:
            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                code2 = install.main(["--target", tmp, "--dry-run", "--json"])
            self.assertEqual(code2, 0)
            payload = json.loads(buf2.getvalue())
            self.assertTrue(payload["dry_run"])
            self.assertEqual(payload["results"][0]["status"], "planned")

    def test_cli_doctor_mode_json(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = install.main(["--doctor", str(REPO_ROOT), "--strict", "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["summary"]["fail"], 0)
        self.assertEqual(payload["summary"]["warn"], 0)


if __name__ == "__main__":
    unittest.main()
