"""Repository health checker ("doctor") for the github-project-blueprint skill.

Audits an existing repository against the blueprint conventions (hygiene files,
collaboration pack, CI, integrity test, README structure, links, secrets) and can
optionally scaffold the missing files from ``templates/`` without ever
overwriting existing content.

Usable as a library (``run_checks``, ``apply_fixes``) or as a CLI::

    python tools/doctor.py /path/to/repo [--fix] [--dry-run] [--strict] [--json]

It is also exposed through the installer: ``python tools/install.py --doctor PATH``.
Python 3.10+ standard library only.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"

PASS = "pass"
WARN = "warn"
FAIL = "fail"
_STATUS_ORDER = {PASS: 0, WARN: 1, FAIL: 2}

#: Repository-relative path -> template-relative path used by ``--fix``.
TEMPLATE_MAP: dict[str, str] = {
    "README.md": "README.md",
    "README.fr.md": "README.fr.md",
    "CHANGELOG.md": "CHANGELOG.md",
    "CONTRIBUTING.md": "CONTRIBUTING.md",
    "SECURITY.md": "SECURITY.md",
    "LICENSE": "LICENSE",
    ".gitignore": "gitignore",
    ".github/workflows/test.yml": ".github/workflows/test.yml",
    "tests/test_repo_integrity.py": "test_repo_integrity.py",
    ".github/PULL_REQUEST_TEMPLATE.md": ".github/PULL_REQUEST_TEMPLATE.md",
    ".github/ISSUE_TEMPLATE/bug_report.yml": ".github/ISSUE_TEMPLATE/bug_report.yml",
    ".github/ISSUE_TEMPLATE/feature_request.yml": ".github/ISSUE_TEMPLATE/feature_request.yml",
    ".github/ISSUE_TEMPLATE/config.yml": ".github/ISSUE_TEMPLATE/config.yml",
    ".github/CODEOWNERS": ".github/CODEOWNERS",
    ".github/dependabot.yml": ".github/dependabot.yml",
}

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

# Split literals so this file never trips its own release-marker scan.
UNVERIFIED_MARKERS: tuple[str, ...] = ("[to " + "confirm]", "[à " + "confirmer]")
PLACEHOLDERS: tuple[str, ...] = ("<OWNER>", "<REPO>", "<YEAR>", "<Project Name>", "<Nom du projet>")

#: Committable env samples that must not be flagged as secrets.
SAFE_ENV_NAMES: frozenset[str] = frozenset({".env.example", ".env.sample", ".env.template", ".env.dist"})

GITHUB_WARN_BYTES = 50 * 1024 * 1024
GITHUB_LIMIT_BYTES = 100 * 1024 * 1024

LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
CHANGELOG_SECTION_RE = re.compile(r"^##\s+\[?(?:v?\d+\.\d+|unreleased)", re.IGNORECASE | re.MULTILINE)
FENCE_RE = re.compile(r"^(```|~~~).*?^\1", re.MULTILINE | re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
_GITHUB_URL_RE = re.compile(
    r"^(?:https?://(?:[^@/]+@)?github\.com/|git@github\.com:|ssh://git@github\.com/)"
    r"(?P<owner>[A-Za-z0-9_.-]+)/(?P<repo>[A-Za-z0-9_.-]+?)(?:\.git)?/?$"
)
_SKIP_WALK_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", ".tox", ".mypy_cache"}


@dataclass(frozen=True)
class Check:
    """Outcome of a single doctor check."""

    id: str
    category: str
    status: str
    message: str
    hint: str = ""
    fix_paths: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class FixAction:
    """A file created (or planned) by ``apply_fixes``."""

    path: str
    template: str
    status: str
    message: str


# --------------------------------------------------------------------------- helpers


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(
            ["git", *args],
            cwd=repo,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except (OSError, ValueError):
        return None


def is_git_repo(repo: Path) -> bool:
    """Return True when ``repo`` is inside a Git work tree."""
    proc = _git(repo, "rev-parse", "--is-inside-work-tree")
    return proc is not None and proc.returncode == 0 and proc.stdout.strip() == "true"


def parse_github_url(url: str) -> tuple[str, str] | None:
    """Parse an HTTPS/SSH GitHub remote URL into ``(owner, repo)``."""
    match = _GITHUB_URL_RE.match(url.strip())
    if not match:
        return None
    return match.group("owner"), match.group("repo")


def detect_github_slug(repo: Path, remote: str = "origin") -> tuple[str, str] | None:
    """Return ``(owner, repo)`` from the Git remote, or None if unavailable."""
    proc = _git(repo, "remote", "get-url", remote)
    if proc is None or proc.returncode != 0:
        return None
    return parse_github_url(proc.stdout.strip())


def list_repo_files(repo: Path) -> tuple[list[Path], bool]:
    """Return ``(files, from_git)``: tracked files, or a filesystem walk fallback."""
    if is_git_repo(repo):
        proc = _git(repo, "ls-files", "-z")
        if proc is not None and proc.returncode == 0:
            names = [n for n in proc.stdout.split("\0") if n]
            return [repo / n for n in names if (repo / n).is_file()], True
    files: list[Path] = []
    for root, dirs, filenames in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in _SKIP_WALK_DIRS]
        files.extend(Path(root) / name for name in filenames)
    return sorted(files), False


def is_forbidden_name(name: str) -> bool:
    """True for secret/binary file names that must never be committed."""
    lower = name.lower()
    if lower in SAFE_ENV_NAMES:
        return False
    if lower == ".env" or lower.startswith(".env."):
        return True
    return any(lower.endswith(ext) for ext in FORBIDDEN_EXTENSIONS)


def _first_existing(repo: Path, candidates: tuple[str, ...]) -> Path | None:
    for rel in candidates:
        path = repo / rel
        if path.exists():
            return path
    return None


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _strip_code(text: str) -> str:
    return INLINE_CODE_RE.sub("", FENCE_RE.sub("", text))


def markdown_docs(repo: Path) -> list[Path]:
    """Root ``*.md`` files plus every ``docs/**/*.md`` file."""
    docs = sorted(p for p in repo.glob("*.md") if p.is_file())
    docs_dir = repo / "docs"
    if docs_dir.is_dir():
        docs.extend(sorted(p for p in docs_dir.rglob("*.md") if p.is_file()))
    return docs


def broken_relative_links(repo: Path) -> list[str]:
    """Return ``"doc -> target"`` entries for relative links that do not resolve."""
    broken: list[str] = []
    for doc in markdown_docs(repo):
        for raw_target in LINK_RE.findall(_strip_code(_read(doc))):
            parts = raw_target.strip().split()
            if not parts:
                continue
            target = parts[0].strip("<>")
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target_path = target.split("#", 1)[0].split("?", 1)[0]
            if not target_path:
                continue
            if not (doc.parent / target_path).exists():
                broken.append(f"{doc.relative_to(repo).as_posix()} -> {target}")
    return broken


def _rel(repo: Path, path: Path) -> str:
    try:
        return path.relative_to(repo).as_posix()
    except ValueError:
        return path.as_posix()


# --------------------------------------------------------------------------- checks


def _check_file(
    repo: Path,
    check_id: str,
    candidates: tuple[str, ...],
    missing_status: str,
    label: str,
    hint: str,
    fix: tuple[str, ...] = (),
) -> Check:
    found = _first_existing(repo, candidates)
    if found is not None:
        return Check(check_id, "hygiene", PASS, f"{label} present ({_rel(repo, found)})")
    return Check(check_id, "hygiene", missing_status, f"{label} missing", hint, fix)


def _hygiene_checks(repo: Path) -> list[Check]:
    checks = [
        _check_file(repo, "hygiene.readme", ("README.md",), FAIL, "README.md",
                    "Add an English README with badges, status table and Quick Start.", ("README.md",)),
        _check_file(repo, "hygiene.readme_fr", ("README.fr.md",), WARN, "README.fr.md",
                    "Add the French README mirror (bilingual convention).", ("README.fr.md",)),
        _check_file(repo, "hygiene.license", ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING"), FAIL,
                    "LICENSE", "Pick a license (MIT template provided).", ("LICENSE",)),
        _check_file(repo, "hygiene.gitignore", (".gitignore",), FAIL, ".gitignore",
                    "Ignore secrets, caches and local artifacts.", (".gitignore",)),
        _check_file(repo, "hygiene.changelog", ("CHANGELOG.md",), WARN, "CHANGELOG.md",
                    "Keep a Changelog with an [Unreleased] section.", ("CHANGELOG.md",)),
        _check_file(repo, "hygiene.contributing", ("CONTRIBUTING.md", ".github/CONTRIBUTING.md"), WARN,
                    "CONTRIBUTING.md", "Document the branch/PR/verification workflow.", ("CONTRIBUTING.md",)),
    ]

    gitignore = repo / ".gitignore"
    if gitignore.is_file():
        text = _read(gitignore)
        missing = [p for p in (".env", "__pycache__") if p not in text]
        if missing:
            checks.append(Check("hygiene.gitignore_patterns", "hygiene", WARN,
                                f".gitignore does not cover: {', '.join(missing)}",
                                "Add the secrets/cache patterns from templates/gitignore."))
        else:
            checks.append(Check("hygiene.gitignore_patterns", "hygiene", PASS,
                                ".gitignore covers secrets and Python caches"))

    changelog = repo / "CHANGELOG.md"
    if changelog.is_file():
        if CHANGELOG_SECTION_RE.search(_read(changelog)):
            checks.append(Check("hygiene.changelog_format", "hygiene", PASS, "CHANGELOG.md uses versioned sections"))
        else:
            checks.append(Check("hygiene.changelog_format", "hygiene", WARN,
                                "CHANGELOG.md has no version section ('## [1.2.0]', '## 1.2.0', '## [Unreleased]')",
                                "Follow https://keepachangelog.com/en/1.1.0/."))
    return checks


def _collaboration_checks(repo: Path) -> list[Check]:
    checks: list[Check] = []

    pr = _first_existing(repo, (
        ".github/PULL_REQUEST_TEMPLATE.md", ".github/pull_request_template.md",
        "PULL_REQUEST_TEMPLATE.md", "pull_request_template.md",
        "docs/PULL_REQUEST_TEMPLATE.md", "docs/pull_request_template.md",
        ".github/PULL_REQUEST_TEMPLATE",
    ))
    checks.append(
        Check("collab.pr_template", "collaboration", PASS, f"Pull request template present ({_rel(repo, pr)})")
        if pr else
        Check("collab.pr_template", "collaboration", WARN, "Pull request template missing",
              "Add .github/PULL_REQUEST_TEMPLATE.md with a verification checklist.",
              (".github/PULL_REQUEST_TEMPLATE.md",))
    )

    issue_dir = repo / ".github" / "ISSUE_TEMPLATE"
    forms = [p for p in issue_dir.glob("*") if p.suffix.lower() in {".md", ".yml", ".yaml"}
             and p.stem.lower() != "config"] if issue_dir.is_dir() else []
    issue_fix = tuple(k for k in TEMPLATE_MAP if k.startswith(".github/ISSUE_TEMPLATE/"))
    checks.append(
        Check("collab.issue_templates", "collaboration", PASS, f"{len(forms)} issue template(s) present")
        if forms else
        Check("collab.issue_templates", "collaboration", WARN, "Issue templates missing",
              "Add bug/feature issue forms under .github/ISSUE_TEMPLATE/.", issue_fix)
    )

    owners = _first_existing(repo, (".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS"))
    checks.append(
        Check("collab.codeowners", "collaboration", PASS, f"CODEOWNERS present ({_rel(repo, owners)})")
        if owners else
        Check("collab.codeowners", "collaboration", WARN, "CODEOWNERS missing",
              "Add .github/CODEOWNERS so reviewers are requested automatically.", (".github/CODEOWNERS",))
    )

    dependabot = _first_existing(repo, (".github/dependabot.yml", ".github/dependabot.yaml"))
    checks.append(
        Check("collab.dependabot", "collaboration", PASS, "Dependabot configuration present")
        if dependabot else
        Check("collab.dependabot", "collaboration", WARN, "Dependabot configuration missing",
              "Add .github/dependabot.yml (github-actions ecosystem at minimum).", (".github/dependabot.yml",))
    )

    security = _first_existing(repo, ("SECURITY.md", ".github/SECURITY.md", "docs/SECURITY.md"))
    checks.append(
        Check("collab.security_policy", "collaboration", PASS, f"Security policy present ({_rel(repo, security)})")
        if security else
        Check("collab.security_policy", "collaboration", WARN, "SECURITY.md missing",
              "Document private vulnerability reporting.", ("SECURITY.md",))
    )
    return checks


def _ci_checks(repo: Path) -> list[Check]:
    wf_dir = repo / ".github" / "workflows"
    workflows = sorted(p for p in wf_dir.glob("*") if p.suffix.lower() in {".yml", ".yaml"}) if wf_dir.is_dir() else []
    if not workflows:
        return [Check("ci.workflow", "ci", FAIL, "No GitHub Actions workflow found",
                      "Add the multi-OS test workflow and integrity test.",
                      (".github/workflows/test.yml", "tests/test_repo_integrity.py"))]
    text = "\n".join(_read(p) for p in workflows).lower()
    checks = [Check("ci.workflow", "ci", PASS, f"{len(workflows)} workflow(s) present")]
    oses = [name for name in ("ubuntu", "windows", "macos") if name in text]
    if len(oses) >= 2:
        checks.append(Check("ci.multi_os", "ci", PASS, f"CI covers: {', '.join(oses)}"))
    else:
        checks.append(Check("ci.multi_os", "ci", WARN, "CI runs on a single OS",
                            "Use a matrix with ubuntu-latest and windows-latest."))
    if any(tool in text for tool in ("unittest", "pytest", "npm test", "cargo test", "go test")):
        checks.append(Check("ci.runs_tests", "ci", PASS, "CI runs a test suite"))
    else:
        checks.append(Check("ci.runs_tests", "ci", WARN, "CI does not appear to run tests",
                            "Run `python -m unittest discover -s tests -v` in the workflow."))
    integrity = repo / "tests" / "test_repo_integrity.py"
    if integrity.is_file():
        checks.append(Check("ci.integrity_test", "ci", PASS, "tests/test_repo_integrity.py present"))
    else:
        checks.append(Check("ci.integrity_test", "ci", WARN, "Repository integrity test missing",
                            "Add the forbidden-files / links / release-marker guard.",
                            ("tests/test_repo_integrity.py",)))
    return checks


def _readme_checks(repo: Path) -> list[Check]:
    readme = repo / "README.md"
    if not readme.is_file():
        return []
    text = _read(readme)
    checks: list[Check] = []
    if "actions/workflows/" in text and "badge.svg" in text:
        checks.append(Check("readme.ci_badge", "readme", PASS, "README shows a CI badge"))
    else:
        checks.append(Check("readme.ci_badge", "readme", WARN, "README has no CI status badge",
                            "Add the CI / Release / License / Python badges."))
    if re.search(r"^#{2,3}\s+(quick ?start|getting started|usage|installation)", text, re.IGNORECASE | re.MULTILINE):
        checks.append(Check("readme.quick_start", "readme", PASS, "README has a Quick Start / Usage section"))
    else:
        checks.append(Check("readme.quick_start", "readme", WARN, "README has no Quick Start section",
                            "Add a 3-command Quick Start."))
    fr = repo / "README.fr.md"
    if fr.is_file():
        linked = "README.fr.md" in text and "README.md" in _read(fr)
        checks.append(
            Check("readme.language_switch", "readme", PASS, "README.md and README.fr.md link to each other")
            if linked else
            Check("readme.language_switch", "readme", WARN, "Bilingual READMEs do not cross-link",
                  "Add '> **Language:** English | [Francais](README.fr.md)' and the reverse.")
        )
    return checks


def _content_checks(repo: Path, files: list[Path], from_git: bool, release: bool) -> list[Check]:
    checks: list[Check] = []
    source = "tracked" if from_git else "present"

    forbidden = sorted(_rel(repo, p) for p in files if is_forbidden_name(p.name))
    if forbidden:
        checks.append(Check("content.forbidden_files", "content", FAIL,
                            f"{len(forbidden)} forbidden file(s) {source}: {', '.join(forbidden[:10])}",
                            "Remove them (git rm --cached), add to .gitignore, and purge history if secrets leaked."))
    else:
        checks.append(Check("content.forbidden_files", "content", PASS, f"No secrets/binaries {source}"))

    too_big, big = [], []
    for path in files:
        try:
            size = path.stat().st_size
        except OSError:
            continue
        if size > GITHUB_LIMIT_BYTES:
            too_big.append(_rel(repo, path))
        elif size > GITHUB_WARN_BYTES:
            big.append(_rel(repo, path))
    if too_big:
        checks.append(Check("content.large_files", "content", FAIL,
                            f"Files over 100 MB (rejected by GitHub): {', '.join(too_big)}",
                            "Remove them from history or use Git LFS / release assets."))
    elif big:
        checks.append(Check("content.large_files", "content", WARN, f"Files over 50 MB: {', '.join(big)}",
                            "Consider Git LFS or release assets."))
    else:
        checks.append(Check("content.large_files", "content", PASS, "No file exceeds 50 MB"))

    broken = broken_relative_links(repo)
    if broken:
        checks.append(Check("content.links", "content", FAIL,
                            f"{len(broken)} broken relative link(s): {'; '.join(broken[:10])}",
                            "Fix or remove the links (root *.md and docs/**/*.md are scanned)."))
    else:
        checks.append(Check("content.links", "content", PASS, "All relative Markdown links resolve"))

    scan: list[Path] = list(markdown_docs(repo))
    gh_dir = repo / ".github"
    if gh_dir.is_dir():
        scan.extend(p for p in sorted(gh_dir.rglob("*")) if p.is_file())
    license_file = repo / "LICENSE"
    if license_file.is_file():
        scan.append(license_file)
    def _placeholder_text(path: Path) -> str:
        text = _read(path)
        # Placeholders quoted as `code` in Markdown are documentation, not leftovers.
        return _strip_code(text) if path.suffix.lower() == ".md" else text

    placeholder_hits = sorted({_rel(repo, p) for p in scan
                               if any(ph in _placeholder_text(p) for ph in PLACEHOLDERS)})
    if placeholder_hits:
        checks.append(Check("content.placeholders", "content", WARN,
                            f"Template placeholders left in: {', '.join(placeholder_hits)}",
                            "Replace <OWNER>, <REPO>, <YEAR>, <Project Name> (or rerun --fix with --owner/--repo)."))
    else:
        checks.append(Check("content.placeholders", "content", PASS, "No template placeholders left"))

    marker_hits = sorted({_rel(repo, d) for d in markdown_docs(repo)
                          if d.name != "SKILL.md"
                          and any(m in _strip_code(_read(d)).lower() for m in UNVERIFIED_MARKERS)})
    if marker_hits:
        checks.append(Check("content.unverified_markers", "content", FAIL if release else WARN,
                            f"Unverified markers in: {', '.join(marker_hits)}",
                            "Verify or move the claims before releasing."))
    else:
        checks.append(Check("content.unverified_markers", "content", PASS, "No unverified markers in docs"))
    return checks


def _git_checks(repo: Path, from_git: bool) -> list[Check]:
    if not from_git:
        return [Check("git.repository", "git", WARN, "Not a Git repository (filesystem scan used)",
                      "Run `git init -b main` then commit.")]
    checks = [Check("git.repository", "git", PASS, "Git work tree detected")]
    slug = detect_github_slug(repo)
    if slug:
        checks.append(Check("git.github_remote", "git", PASS, f"GitHub remote: {slug[0]}/{slug[1]}"))
    else:
        checks.append(Check("git.github_remote", "git", WARN, "No GitHub 'origin' remote",
                            "Create it with tools/bootstrap_github.py --create (dry-run first)."))
    return checks


def run_checks(repo: Path, *, release: bool = False) -> list[Check]:
    """Run every doctor check against ``repo`` and return the results."""
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise NotADirectoryError(f"Not a directory: {repo}")
    files, from_git = list_repo_files(repo)
    return [
        *_git_checks(repo, from_git),
        *_hygiene_checks(repo),
        *_collaboration_checks(repo),
        *_ci_checks(repo),
        *_readme_checks(repo),
        *_content_checks(repo, files, from_git, release),
    ]


def summarize(checks: list[Check]) -> dict[str, int]:
    """Count checks per status."""
    counts = {PASS: 0, WARN: 0, FAIL: 0}
    for check in checks:
        counts[check.status] = counts.get(check.status, 0) + 1
    return counts


def exit_code_for(checks: list[Check], *, strict: bool = False) -> int:
    """1 when any check fails (or warns, with ``strict``), else 0."""
    worst = max((_STATUS_ORDER[c.status] for c in checks), default=0)
    return 1 if worst >= (_STATUS_ORDER[WARN] if strict else _STATUS_ORDER[FAIL]) else 0


# --------------------------------------------------------------------------- fixes


def render_template(text: str, substitutions: dict[str, str]) -> str:
    """Replace known placeholders that have a value; leave the others visible."""
    for key, value in substitutions.items():
        if value:
            text = text.replace(key, value)
    return text


def apply_fixes(
    repo: Path,
    checks: list[Check],
    *,
    owner: str | None = None,
    repo_name: str | None = None,
    project_name: str | None = None,
    dry_run: bool = False,
    templates_dir: Path = TEMPLATES_DIR,
) -> list[FixAction]:
    """Create missing files from templates. Never overwrites existing files."""
    repo = Path(repo).resolve()
    slug = detect_github_slug(repo) if is_git_repo(repo) else None
    owner = owner or (slug[0] if slug else None)
    repo_name = repo_name or (slug[1] if slug else repo.name)
    substitutions = {
        "<OWNER>": owner or "",
        "<REPO>": repo_name or "",
        "<YEAR>": str(_dt.date.today().year),
        "<Project Name>": project_name or repo_name or "",
        "<Nom du projet>": project_name or repo_name or "",
    }

    wanted: list[str] = []
    for check in checks:
        if check.status != PASS:
            wanted.extend(p for p in check.fix_paths if p not in wanted)

    actions: list[FixAction] = []
    for rel in wanted:
        template_rel = TEMPLATE_MAP.get(rel)
        if template_rel is None:
            continue
        template = templates_dir / template_rel
        dest = repo / rel
        if dest.exists():
            actions.append(FixAction(rel, template_rel, "skipped", "already exists (never overwritten)"))
            continue
        if not template.is_file():
            actions.append(FixAction(rel, template_rel, "error", f"template not found: {template}"))
            continue
        if dry_run:
            actions.append(FixAction(rel, template_rel, "planned", f"would create from templates/{template_rel}"))
            continue
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            content = render_template(template.read_text(encoding="utf-8"), substitutions)
            with open(dest, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(content)
        except OSError as exc:
            actions.append(FixAction(rel, template_rel, "error", str(exc)))
            continue
        actions.append(FixAction(rel, template_rel, "created", f"created from templates/{template_rel}"))
    return actions


# --------------------------------------------------------------------------- reporting / CLI


def format_report(repo: Path, checks: list[Check], fixes: list[FixAction] | None = None) -> str:
    """Render a plain-ASCII report suitable for any console encoding."""
    lines = [f"github-project-blueprint doctor: {repo}", ""]
    width = max((len(c.id) for c in checks), default=10)
    for check in checks:
        lines.append(f"[{check.status.upper()}] {check.id:<{width}}  {check.message}")
        if check.status != PASS and check.hint:
            lines.append(f"       {'':<{width}}  hint: {check.hint}")
        if check.status != PASS and check.fix_paths:
            lines.append(f"       {'':<{width}}  fixable: --fix creates {', '.join(check.fix_paths)}")
    if fixes:
        lines.append("")
        lines.append("Fixes:")
        for fix in fixes:
            lines.append(f"  [{fix.status.upper()}] {fix.path} ({fix.message})")
    counts = summarize(checks)
    lines.append("")
    lines.append(f"Summary: {counts[PASS]} pass, {counts[WARN]} warn, {counts[FAIL]} fail")
    return "\n".join(lines)


def run_doctor(
    repo: Path,
    *,
    fix: bool = False,
    dry_run: bool = False,
    strict: bool = False,
    release: bool = False,
    owner: str | None = None,
    repo_name: str | None = None,
    project_name: str | None = None,
) -> dict[str, object]:
    """Run checks (and optional fixes) and return a JSON-serializable payload."""
    repo = Path(repo).resolve()
    checks = run_checks(repo, release=release)
    fixes: list[FixAction] = []
    if fix:
        fixes = apply_fixes(repo, checks, owner=owner, repo_name=repo_name,
                            project_name=project_name, dry_run=dry_run)
        if not dry_run and any(f.status == "created" for f in fixes):
            checks = run_checks(repo, release=release)
    code = exit_code_for(checks, strict=strict)
    if any(f.status == "error" for f in fixes):
        code = 1
    return {
        "repo": str(repo),
        "fix": fix,
        "dry_run": dry_run,
        "strict": strict,
        "summary": summarize(checks),
        "checks": [asdict(c) for c in checks],
        "fixes": [asdict(f) for f in fixes],
        "exit_code": code,
        "_checks": checks,
        "_fixes": fixes,
    }


def emit(payload: dict[str, object], *, as_json: bool) -> int:
    """Print a ``run_doctor`` payload and return its exit code."""
    if as_json:
        public = {k: v for k, v in payload.items() if not k.startswith("_")}
        print(json.dumps(public, indent=2, ensure_ascii=False))
    else:
        print(format_report(Path(str(payload["repo"])), payload["_checks"], payload["_fixes"]))  # type: ignore[arg-type]
    return int(payload["exit_code"])  # type: ignore[call-overload]


def add_doctor_options(parser: argparse.ArgumentParser) -> None:
    """Register the options shared by ``doctor.py`` and ``install.py --doctor``."""
    parser.add_argument("--fix", action="store_true",
                        help="Create missing files from templates/ (never overwrites). Combine with --dry-run.")
    parser.add_argument("--strict", action="store_true", help="Exit 1 on warnings too.")
    parser.add_argument("--release", action="store_true", help="Treat unverified markers as failures.")
    parser.add_argument("--owner", help="GitHub owner used to fill <OWNER> (default: from git remote).")
    parser.add_argument("--repo-name", help="Repository name used to fill <REPO> (default: remote or folder name).")
    parser.add_argument("--project-name", help="Display name used to fill <Project Name>.")


def build_parser() -> argparse.ArgumentParser:
    """Create the standalone doctor CLI parser."""
    parser = argparse.ArgumentParser(
        prog="doctor.py",
        description="Audit a repository against the github-project-blueprint conventions.",
    )
    parser.add_argument("path", nargs="?", default=".", type=Path, help="Repository to check (default: .).")
    add_doctor_options(parser)
    parser.add_argument("--dry-run", action="store_true", help="With --fix: only show what would be created.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = build_parser().parse_args(argv)
    try:
        payload = run_doctor(
            args.path, fix=args.fix, dry_run=args.dry_run, strict=args.strict, release=args.release,
            owner=args.owner, repo_name=args.repo_name, project_name=args.project_name,
        )
    except NotADirectoryError as exc:
        if args.json:
            print(json.dumps({"error": str(exc)}, indent=2))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 2
    return emit(payload, as_json=args.json)


if __name__ == "__main__":
    raise SystemExit(main())
