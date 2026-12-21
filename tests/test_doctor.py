"""Offline unit tests for tools/doctor.py (synthetic temporary repos only)."""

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

from tools import doctor  # noqa: E402


class TestDoctor(unittest.TestCase):
    def test_parse_github_url(self) -> None:
        self.assertEqual(
            doctor.parse_github_url("https://github.com/Falioro/example.git"),
            ("Falioro", "example"),
        )
        self.assertEqual(
            doctor.parse_github_url("git@github.com:Falioro/example.git"),
            ("Falioro", "example"),
        )
        self.assertEqual(
            doctor.parse_github_url("https://github.com/Falioro/example/"),
            ("Falioro", "example"),
        )
        self.assertIsNone(doctor.parse_github_url("https://gitlab.com/a/b.git"))

    def test_is_forbidden_name(self) -> None:
        self.assertTrue(doctor.is_forbidden_name(".env"))
        self.assertTrue(doctor.is_forbidden_name(".env.local"))
        self.assertTrue(doctor.is_forbidden_name("dump.bin"))
        self.assertTrue(doctor.is_forbidden_name("secret.pem"))
        self.assertFalse(doctor.is_forbidden_name(".env.example"))
        self.assertFalse(doctor.is_forbidden_name("README.md"))

    def test_empty_repo_fails_and_fix_dry_run_makes_no_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "README.md").write_text("# Demo\n\nSee [missing](docs/nope.md).\n", encoding="utf-8")

            checks = doctor.run_checks(repo)
            by_id = {c.id: c for c in checks}
            self.assertEqual(by_id["hygiene.license"].status, doctor.FAIL)
            self.assertEqual(by_id["hygiene.gitignore"].status, doctor.FAIL)
            self.assertEqual(by_id["ci.workflow"].status, doctor.FAIL)
            self.assertEqual(by_id["content.links"].status, doctor.FAIL)
            self.assertEqual(doctor.exit_code_for(checks), 1)

            actions = doctor.apply_fixes(repo, checks, owner="acme", repo_name="demo", dry_run=True)
            self.assertTrue(actions)
            self.assertTrue(all(a.status == "planned" for a in actions))
            self.assertFalse((repo / "LICENSE").exists())
            self.assertFalse((repo / ".github" / "PULL_REQUEST_TEMPLATE.md").exists())

    def test_fix_creates_missing_without_overwriting_and_fills_placeholders(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            original_readme = "# Custom README\n\nKeep me.\n"
            (repo / "README.md").write_text(original_readme, encoding="utf-8")

            payload = doctor.run_doctor(
                repo,
                fix=True,
                owner="acme",
                repo_name="demo",
                project_name="Demo Tool",
            )
            self.assertEqual(payload["exit_code"], 0)
            self.assertEqual((repo / "README.md").read_text(encoding="utf-8"), original_readme)
            self.assertTrue((repo / "LICENSE").is_file())
            self.assertTrue((repo / ".gitignore").is_file())
            self.assertTrue((repo / "SECURITY.md").is_file())
            self.assertTrue((repo / ".github" / "PULL_REQUEST_TEMPLATE.md").is_file())
            self.assertTrue((repo / ".github" / "ISSUE_TEMPLATE" / "bug_report.yml").is_file())
            self.assertTrue((repo / ".github" / "CODEOWNERS").is_file())
            self.assertTrue((repo / ".github" / "dependabot.yml").is_file())
            self.assertTrue((repo / ".github" / "workflows" / "test.yml").is_file())
            self.assertTrue((repo / "tests" / "test_repo_integrity.py").is_file())

            codeowners = (repo / ".github" / "CODEOWNERS").read_text(encoding="utf-8")
            self.assertIn("@acme", codeowners)
            self.assertNotIn("<OWNER>", codeowners)

            readme_fr = (repo / "README.fr.md").read_text(encoding="utf-8")
            self.assertIn("Demo Tool", readme_fr)
            self.assertNotIn("<OWNER>", readme_fr)
            self.assertNotIn("<REPO>", readme_fr)

    def test_forbidden_files_and_unverified_markers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / ".env").write_text("TOKEN=secret\n", encoding="utf-8")
            (repo / "notes.md").write_text(
                "Real marker: [to " + "confirm]\nQuoted marker: `[to " + "confirm]`\n",
                encoding="utf-8",
            )
            checks_normal = {c.id: c for c in doctor.run_checks(repo, release=False)}
            self.assertEqual(checks_normal["content.forbidden_files"].status, doctor.FAIL)
            self.assertEqual(checks_normal["content.unverified_markers"].status, doctor.WARN)

            checks_release = {c.id: c for c in doctor.run_checks(repo, release=True)}
            self.assertEqual(checks_release["content.unverified_markers"].status, doctor.FAIL)

    def test_cli_json_and_missing_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = doctor.main([tmp, "--json"])
            self.assertEqual(code, 1)
            data = json.loads(buf.getvalue())
            self.assertIn("summary", data)
            self.assertIn("checks", data)
            self.assertGreater(data["summary"]["fail"], 0)

            missing = Path(tmp) / "does-not-exist"
            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                code2 = doctor.main([str(missing), "--json"])
            self.assertEqual(code2, 2)
            self.assertIn("error", json.loads(buf2.getvalue()))

    def test_blueprint_repo_and_after_example_pass_strict(self) -> None:
        for target in (REPO_ROOT, REPO_ROOT / "examples" / "after" / "tiny-hexdump"):
            checks = doctor.run_checks(target, release=True)
            non_pass = [f"{c.id}: {c.message}" for c in checks if c.status != doctor.PASS]
            self.assertEqual(non_pass, [], f"{target} had non-passing checks: {non_pass}")

        before_checks = doctor.run_checks(REPO_ROOT / "examples" / "before" / "tiny-hexdump")
        self.assertEqual(doctor.exit_code_for(before_checks), 1)


if __name__ == "__main__":
    unittest.main()
