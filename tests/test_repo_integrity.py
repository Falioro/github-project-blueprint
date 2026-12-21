"""Offline repository integrity tests for github-project-blueprint."""

from __future__ import annotations

import os
import re
import subprocess
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
RELEASE_CHECK_ENV = "BLUEPRINT_RELEASE_CHECK"

FORBIDDEN_EXTENSIONS: tuple[str, ...] = (
    ".env",
    ".key",
    ".pem",
    ".pfx",
    ".p12",
    ".bin",
    ".rom",
    ".3ds",
    ".cia",
    ".exe",
    ".dll",
    ".zip",
    ".7z",
)

# Split literals avoid triggering self-scans in non-doc files; docs are checked strictly.
UNVERIFIED_MARKERS: tuple[str, ...] = (
    "[to " + "confirm]",
    "[à " + "confirmer]",
)

LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
# Markers quoted as `code` (or in fenced blocks) document the syntax itself and are ignored.
FENCE_RE = re.compile(r"^(```|~~~).*?^\1", re.MULTILINE | re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")


def strip_code(text: str) -> str:
    """Remove fenced code blocks and inline code spans from Markdown text."""
    return INLINE_CODE_RE.sub("", FENCE_RE.sub("", text))


def tracked_files() -> list[Path]:
    """Return files tracked by Git in this repository."""
    proc = subprocess.run(
        ["git", "ls-files"],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return [REPO_ROOT / line for line in proc.stdout.splitlines() if line.strip()]


def markdown_docs() -> list[Path]:
    """Return root Markdown files and docs/**/*.md (SKILL.md is skipped by the marker check)."""
    docs = sorted(REPO_ROOT.glob("*.md"))
    docs_dir = REPO_ROOT / "docs"
    if docs_dir.is_dir():
        docs.extend(sorted(docs_dir.rglob("*.md")))
    examples_dir = REPO_ROOT / "examples"
    if examples_dir.is_dir():
        # Only the walkthrough; examples/before is intentionally non-compliant.
        docs.extend(sorted(examples_dir.glob("*.md")))
    return docs


class TestRepositoryIntegrity(unittest.TestCase):
    def test_no_forbidden_tracked_extensions(self) -> None:
        offenders: list[str] = []
        for path in tracked_files():
            name = path.name.lower()
            if name == ".env" or any(name.endswith(ext) for ext in FORBIDDEN_EXTENSIONS):
                offenders.append(str(path.relative_to(REPO_ROOT)))
        self.assertEqual(offenders, [], f"Forbidden tracked files: {offenders}")

    def test_skill_frontmatter_valid(self) -> None:
        skill_path = REPO_ROOT / "SKILL.md"
        self.assertTrue(skill_path.is_file(), "SKILL.md must exist at repository root")
        text = skill_path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"), "SKILL.md must start with YAML frontmatter")
        parts = text.split("---\n", 2)
        self.assertEqual(len(parts), 3, "SKILL.md frontmatter must be closed with ---")
        frontmatter = parts[1]
        self.assertIn("name: github-project-blueprint", frontmatter)
        self.assertIn("description:", frontmatter)

    def test_relative_markdown_links_exist(self) -> None:
        broken: list[str] = []
        for doc in markdown_docs():
            text = strip_code(doc.read_text(encoding="utf-8"))
            for raw_target in LINK_RE.findall(text):
                target = raw_target.strip().split()[0]
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                target_path = target.split("#", 1)[0]
                if not target_path:
                    continue
                resolved = (doc.parent / target_path).resolve()
                if not resolved.exists():
                    broken.append(f"{doc.relative_to(REPO_ROOT)} -> {target}")
        self.assertEqual(broken, [], f"Broken relative Markdown links: {broken}")

    @unittest.skipUnless(
        os.environ.get(RELEASE_CHECK_ENV) == "1",
        f"Set {RELEASE_CHECK_ENV}=1 to enforce release marker check.",
    )
    def test_no_unverified_markers_in_docs(self) -> None:
        offenders: list[str] = []
        for doc in markdown_docs():
            if doc.name == "SKILL.md":
                # SKILL.md documents the marker syntax itself as part of the rule.
                continue
            text = strip_code(doc.read_text(encoding="utf-8")).lower()
            for marker in UNVERIFIED_MARKERS:
                if marker in text:
                    offenders.append(f"{doc.relative_to(REPO_ROOT)}: {marker}")
        self.assertEqual(offenders, [], f"Unverified markers remain: {offenders}")


if __name__ == "__main__":
    unittest.main()
