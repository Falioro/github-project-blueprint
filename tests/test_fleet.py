"""Offline unit tests for tools/fleet.py."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import fleet  # noqa: E402


def _make_sample_repo(base: Path, name: str, *, with_rust: bool = False) -> Path:
    repo = base / name
    repo.mkdir(parents=True, exist_ok=True)
    (repo / "README.md").write_text(
        f"# {name}\n\n"
        "> **Ecosystem:** [A](https://example.com/a)\n\n"
        "[![CI](https://github.com/o/r/actions/workflows/test.yml/badge.svg)](https://github.com/o/r)\n\n"
        "| # | System | Status |\n"
        "|---|---|---|\n"
        "| 00 | Container | ✅ |\n"
        "| 01 | Save | ✅ |\n"
        "| 02 | RNG | 🟡 |\n"
        "| 03 | AI | ❌ |\n\n"
        "✅ proven · 🟡 partial · ❌ unknown\n\n"
        "## Quick Start\n\nRun tests.\n",
        encoding="utf-8",
    )
    (repo / "CHANGELOG.md").write_text(
        "# Changelog\n\n## [1.2.3] - 2026-12-29\n\n- Initial.\n",
        encoding="utf-8",
    )
    (repo / "LICENSE").write_text("MIT\n", encoding="utf-8")
    (repo / ".gitignore").write_text(".env\n__pycache__/\n", encoding="utf-8")
    wf = repo / ".github" / "workflows"
    wf.mkdir(parents=True, exist_ok=True)
    (wf / "test.yml").write_text(
        "name: Tests\njobs:\n  t:\n    strategy:\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n"
        "    steps:\n      - run: python -m unittest discover -s tests\n",
        encoding="utf-8",
    )
    if with_rust:
        rust_dir = repo / "rust"
        rust_dir.mkdir(exist_ok=True)
        (rust_dir / "Cargo.toml").write_text('[package]\nname = "demo"\nversion = "0.1.0"\n', encoding="utf-8")
    return repo


class TestFleetHelpers(unittest.TestCase):
    def test_count_readme_statuses_ignores_legend(self) -> None:
        md = (
            "| Page | Status |\n"
            "|---|---|\n"
            "| A | ✅ |\n"
            "| B | ✅ |\n"
            "| C | 🟡 |\n"
            "| D | ❌ |\n"
            "| Legend | ✅ done · 🟡 partial · ❌ todo |\n"
        )
        self.assertEqual(fleet.count_readme_statuses(md), {"done": 2, "partial": 1, "unknown": 1})

    def test_extract_latest_version(self) -> None:
        self.assertEqual(fleet.extract_latest_version("## [1.4.1] - 2026-12-29\n"), "v1.4.1")
        self.assertEqual(fleet.extract_latest_version("## 2.0 - 2026-01-01\n"), "v2.0")
        self.assertIsNone(fleet.extract_latest_version("# Empty\n"))

    def test_render_progress_bar(self) -> None:
        self.assertEqual(fleet.render_progress_bar(0, 0), "—")
        self.assertEqual(fleet.render_progress_bar(3, 4, width=8), "`██████░░` 75% (3/4)")
        self.assertEqual(fleet.render_progress_bar(5, 5, width=5), "`█████` 100% (5/5)")


class TestFleetWorkflow(unittest.TestCase):
    def test_manifest_audit_and_dashboard_inject(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            _make_sample_repo(tmp_path, "alpha-map", with_rust=True)
            _make_sample_repo(tmp_path, "beta-tool", with_rust=False)

            manifest = tmp_path / "fleet.json"
            manifest.write_text(
                json.dumps(
                    {
                        "repos": [
                            {"name": "alpha-map", "path": "alpha-map", "url": "https://github.com/o/alpha-map", "domain": "3DS RE"},
                            {"name": "beta-tool", "path": "beta-tool", "url": "https://github.com/o/beta-tool", "domain": "Tooling"},
                        ]
                    }
                ),
                encoding="utf-8",
            )

            entries = fleet.load_manifest(manifest)
            payload = fleet.audit_fleet(entries)
            self.assertEqual(payload["exit_code"], 0)
            self.assertEqual(payload["totals"]["repos"], 2)
            self.assertEqual(payload["totals"]["status_done"], 4)
            self.assertEqual(payload["totals"]["status_partial"], 2)
            self.assertEqual(payload["totals"]["status_unknown"], 2)
            self.assertTrue(payload["repos"][0]["has_rust"])
            self.assertFalse(payload["repos"][1]["has_rust"])
            self.assertEqual(payload["repos"][0]["version"], "v1.2.3")

            profile = tmp_path / "PROFILE.md"
            profile.write_text(
                f"# Profile\n\n{fleet.START_MARKER}\nold\n{fleet.END_MARKER}\n",
                encoding="utf-8",
            )
            md = fleet.render_dashboard_markdown(payload, lang="en")
            self.assertIn("[**alpha-map**](https://github.com/o/alpha-map)", md)
            self.assertIn("Python + Rust", md)

            dry = fleet.inject_dashboard(profile, md, dry_run=True)
            self.assertEqual(dry["status"], "planned")
            self.assertIn("old", profile.read_text(encoding="utf-8"))

            written = fleet.inject_dashboard(profile, md, dry_run=False)
            self.assertEqual(written["status"], "updated")
            self.assertIn("alpha-map", profile.read_text(encoding="utf-8"))

            again = fleet.inject_dashboard(profile, md, dry_run=False)
            self.assertEqual(again["status"], "unchanged")

    def test_missing_repo_fails_gracefully(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "does-not-exist"
            payload = fleet.audit_fleet([{"path": missing, "name": "ghost"}])
            self.assertEqual(payload["exit_code"], 1)
            self.assertFalse(payload["repos"][0]["exists"])

    def test_cli_json_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _make_sample_repo(Path(tmp), "cli-demo")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = fleet.main(["audit", str(repo), "--json"])
            self.assertEqual(rc, 0)
            parsed = json.loads(buf.getvalue())
            self.assertEqual(parsed["totals"]["repos"], 1)


if __name__ == "__main__":
    unittest.main()
