"""Multi-repository fleet auditor and profile dashboard generator.

Audits a set of local repositories against ``tools/doctor.py``, parses each
repository's README status table (``✅`` / ``🟡`` / ``❌``) and ``CHANGELOG.md``
version, and can render/inject a Markdown progress dashboard for a GitHub
profile README (e.g. ``Falioro/Falioro``).

Usable as a library or as a CLI::

    python tools/fleet.py audit --manifest fleet.json [--strict] [--json]
    python tools/fleet.py dashboard --manifest fleet.json --inject README.md --write

Python 3.10+ standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

_TOOLS_DIR = Path(__file__).resolve().parent
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))

import doctor  # noqa: E402

START_MARKER = "<!-- FLEET:START -->"
END_MARKER = "<!-- FLEET:END -->"

_VERSION_RE = re.compile(r"^##\s+\[?v?(\d+\.\d+(?:\.\d+)?)\]?", re.MULTILINE)
_ECOSYSTEM_RE = re.compile(r"^>\s*\*\*(?:Ecosystem|[Éé]cosyst[èe]me)[^*]*\*\*", re.MULTILINE)
_TABLE_ROW_RE = re.compile(r"^\s*\|(.+)\|\s*$")
_TABLE_SEP_RE = re.compile(r"^[\s|:-]+$")


@dataclass(frozen=True)
class RepoFleetReport:
    """Audit and progress summary for one repository in a fleet."""

    name: str
    path: str
    url: str
    domain: str
    exists: bool
    doctor_summary: dict[str, int]
    exit_code: int
    version: str | None
    has_rust: bool
    has_ecosystem_banner: bool
    status_counts: dict[str, int]
    warnings: list[str]
    failures: list[str]


def count_readme_statuses(readme_text: str) -> dict[str, int]:
    """Count ``✅``, ``🟡``, and ``❌`` markers inside Markdown table rows.

    Only rows with a single status marker in one of their cells are counted,
    ignoring legend lines and multi-marker descriptions.
    """
    counts = {"done": 0, "partial": 0, "unknown": 0}
    for line in readme_text.splitlines():
        match = _TABLE_ROW_RE.match(line)
        if not match:
            continue
        raw = match.group(1)
        if _TABLE_SEP_RE.match(raw):
            continue
        cells = [cell.strip() for cell in raw.split("|")]
        row_status: str | None = None
        for cell in cells:
            has_done = "✅" in cell
            has_partial = "🟡" in cell
            has_unknown = "❌" in cell
            if (has_done + has_partial + has_unknown) != 1:
                continue
            if has_done:
                row_status = "done"
            elif has_partial:
                row_status = "partial"
            elif has_unknown:
                row_status = "unknown"
        if row_status is not None:
            counts[row_status] += 1
    return counts


def extract_latest_version(changelog_text: str) -> str | None:
    """Return the first SemVer/version header from ``CHANGELOG.md``, or None."""
    match = _VERSION_RE.search(changelog_text)
    return f"v{match.group(1)}" if match else None


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def audit_repo_entry(
    repo_path: Path,
    *,
    name: str | None = None,
    url: str | None = None,
    domain: str = "",
    strict: bool = False,
    release: bool = False,
) -> RepoFleetReport:
    """Audit a single repository path and extract its metadata/status counts."""
    resolved = Path(repo_path).resolve()
    display_name = name or resolved.name
    if not resolved.is_dir():
        return RepoFleetReport(
            name=display_name,
            path=str(resolved),
            url=url or "",
            domain=domain,
            exists=False,
            doctor_summary={doctor.PASS: 0, doctor.WARN: 0, doctor.FAIL: 1},
            exit_code=1,
            version=None,
            has_rust=False,
            has_ecosystem_banner=False,
            status_counts={"done": 0, "partial": 0, "unknown": 0},
            warnings=[],
            failures=[f"Repository directory not found: {resolved}"],
        )

    slug = doctor.detect_github_slug(resolved) if doctor.is_git_repo(resolved) else None
    repo_url = url or (f"https://github.com/{slug[0]}/{slug[1]}" if slug else "")
    if not name and slug:
        display_name = slug[1]

    checks = doctor.run_checks(resolved, release=release)
    summary = doctor.summarize(checks)
    code = doctor.exit_code_for(checks, strict=strict)

    readme_text = _read_text(resolved / "README.md")
    changelog_text = _read_text(resolved / "CHANGELOG.md")

    return RepoFleetReport(
        name=display_name,
        path=str(resolved),
        url=repo_url,
        domain=domain,
        exists=True,
        doctor_summary=summary,
        exit_code=code,
        version=extract_latest_version(changelog_text),
        has_rust=(resolved / "rust" / "Cargo.toml").is_file() or (resolved / "Cargo.toml").is_file(),
        has_ecosystem_banner=bool(_ECOSYSTEM_RE.search(readme_text)),
        status_counts=count_readme_statuses(readme_text),
        warnings=[c.id for c in checks if c.status == doctor.WARN],
        failures=[c.id for c in checks if c.status == doctor.FAIL],
    )


def load_manifest(manifest_path: Path) -> list[dict[str, Any]]:
    """Load a ``fleet.json`` manifest and resolve relative repo paths."""
    manifest_path = Path(manifest_path).resolve()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    raw_repos = data.get("repos") if isinstance(data, dict) else data
    if not isinstance(raw_repos, list):
        raise ValueError("Manifest must be a JSON list or an object containing a 'repos' list.")
    entries: list[dict[str, Any]] = []
    base = manifest_path.parent
    for item in raw_repos:
        if isinstance(item, str):
            p = Path(item)
            resolved = p if p.is_absolute() else (base / p)
            entries.append({"path": resolved})
        elif isinstance(item, dict) and "path" in item:
            p = Path(str(item["path"]))
            resolved = p if p.is_absolute() else (base / p)
            entries.append({
                "path": resolved,
                "name": item.get("name"),
                "url": item.get("url"),
                "domain": str(item.get("domain", "")),
            })
        else:
            raise ValueError(f"Invalid manifest entry: {item!r}")
    return entries


def audit_fleet(
    entries: list[dict[str, Any]],
    *,
    strict: bool = False,
    release: bool = False,
) -> dict[str, Any]:
    """Audit every repository entry and return a JSON-serializable fleet payload."""
    reports = [
        audit_repo_entry(
            Path(entry["path"]),
            name=entry.get("name"),
            url=entry.get("url"),
            domain=str(entry.get("domain", "")),
            strict=strict,
            release=release,
        )
        for entry in entries
    ]
    totals = {
        "repos": len(reports),
        "passing_repos": sum(1 for r in reports if r.exit_code == 0),
        "pass": sum(r.doctor_summary.get(doctor.PASS, 0) for r in reports),
        "warn": sum(r.doctor_summary.get(doctor.WARN, 0) for r in reports),
        "fail": sum(r.doctor_summary.get(doctor.FAIL, 0) for r in reports),
        "status_done": sum(r.status_counts["done"] for r in reports),
        "status_partial": sum(r.status_counts["partial"] for r in reports),
        "status_unknown": sum(r.status_counts["unknown"] for r in reports),
    }
    exit_code = 1 if any(r.exit_code != 0 for r in reports) else 0
    return {
        "totals": totals,
        "exit_code": exit_code,
        "repos": [asdict(r) for r in reports],
    }


def render_progress_bar(done: int, total: int, *, width: int = 10) -> str:
    """Render a compact Unicode progress bar (e.g. ``██████████ 100%``)."""
    if total <= 0:
        return "—"
    ratio = max(0.0, min(1.0, done / total))
    filled = round(ratio * width)
    pct = round(ratio * 100)
    return f"`{'█' * filled}{'░' * (width - filled)}` {pct}% ({done}/{total})"


def render_dashboard_markdown(fleet_payload: dict[str, Any], *, lang: str = "en") -> str:
    """Render a Markdown table summarizing fleet progress, versions, and health."""
    is_fr = lang.lower().startswith("fr")
    header = (
        "| Dépôt | Domaine | Version | Progression | Blueprint | Stack |"
        if is_fr
        else "| Repository | Domain | Version | Progress | Blueprint | Stack |"
    )
    lines = [header, "| :--- | :--- | :---: | :--- | :---: | :---: |"]
    for repo in fleet_payload.get("repos", []):
        name = str(repo["name"])
        url = str(repo.get("url") or "")
        link = f"[**{name}**]({url})" if url else f"**{name}**"
        domain = str(repo.get("domain") or "—")
        version = f"`{repo['version']}`" if repo.get("version") else "—"
        sc = repo.get("status_counts", {})
        done = int(sc.get("done", 0))
        total = done + int(sc.get("partial", 0)) + int(sc.get("unknown", 0))
        progress = render_progress_bar(done, total)
        ds = repo.get("doctor_summary", {})
        p_cnt, w_cnt, f_cnt = int(ds.get("pass", 0)), int(ds.get("warn", 0)), int(ds.get("fail", 0))
        badge = "✅" if f_cnt == 0 and w_cnt == 0 else ("🟡" if f_cnt == 0 else "❌")
        health = f"{badge} `{p_cnt}/{w_cnt}/{f_cnt}`"
        stack = "Python + Rust" if repo.get("has_rust") else "Python"
        lines.append(f"| {link} | {domain} | {version} | {progress} | {health} | {stack} |")
    return "\n".join(lines)


def inject_dashboard(
    readme_path: Path,
    block: str,
    *,
    start_marker: str = START_MARKER,
    end_marker: str = END_MARKER,
    dry_run: bool = True,
) -> dict[str, Any]:
    """Replace content between ``start_marker`` and ``end_marker`` in ``readme_path``."""
    readme_path = Path(readme_path).resolve()
    text = readme_path.read_text(encoding="utf-8")
    start_idx = text.find(start_marker)
    end_idx = text.find(end_marker)
    if start_idx == -1 or end_idx == -1 or end_idx < start_idx:
        raise ValueError(
            f"Markers {start_marker!r} ... {end_marker!r} not found in {readme_path}"
        )
    replacement = f"{start_marker}\n{block}\n{end_marker}"
    updated = text[:start_idx] + replacement + text[end_idx + len(end_marker):]
    changed = updated != text
    if changed and not dry_run:
        with open(readme_path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(updated)
    return {
        "path": str(readme_path),
        "changed": changed,
        "dry_run": dry_run,
        "status": "updated" if (changed and not dry_run) else ("planned" if changed else "unchanged"),
    }


def format_audit_report(payload: dict[str, Any]) -> str:
    """Format a plain-ASCII fleet audit report for terminal output."""
    lines = ["github-project-blueprint fleet audit", ""]
    for repo in payload.get("repos", []):
        ds = repo["doctor_summary"]
        sc = repo["status_counts"]
        total = sc["done"] + sc["partial"] + sc["unknown"]
        state = "PASS" if repo["exit_code"] == 0 else "FAIL"
        ver = repo["version"] or "unversioned"
        rust_tag = " [rust]" if repo["has_rust"] else ""
        lines.append(
            f"[{state}] {repo['name']}{rust_tag} ({ver})  "
            f"doctor={ds['pass']}p/{ds['warn']}w/{ds['fail']}f  "
            f"map={sc['done']}/{total}"
        )
        if repo["failures"]:
            lines.append(f"       failures: {', '.join(repo['failures'])}")
        if repo["warnings"]:
            lines.append(f"       warnings: {', '.join(repo['warnings'])}")
    t = payload["totals"]
    lines.append("")
    lines.append(
        f"Fleet summary: {t['passing_repos']}/{t['repos']} repos passing | "
        f"{t['pass']} pass, {t['warn']} warn, {t['fail']} fail | "
        f"status rows: {t['status_done']} done, {t['status_partial']} partial, {t['status_unknown']} unknown"
    )
    return "\n".join(lines)


def _resolve_entries(args: argparse.Namespace) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    if args.manifest is not None:
        entries.extend(load_manifest(args.manifest))
    for path in args.repos:
        entries.append({"path": Path(path)})
    if not entries:
        raise ValueError("Provide --manifest <fleet.json> or at least one repository path.")
    return entries


def build_parser() -> argparse.ArgumentParser:
    """Create the standalone ``fleet.py`` CLI parser."""
    parser = argparse.ArgumentParser(
        prog="fleet.py",
        description="Audit a fleet of repositories and render/inject a profile dashboard.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    for cmd_name, help_text in (
        ("audit", "Audit all repositories in a fleet against github-project-blueprint."),
        ("dashboard", "Render (and optionally inject) a Markdown progress dashboard."),
    ):
        sp = sub.add_parser(cmd_name, help=help_text)
        sp.add_argument("--manifest", type=Path, help="Path to a fleet.json manifest.")
        sp.add_argument("repos", nargs="*", type=Path, help="Additional local repository paths.")
        sp.add_argument("--strict", action="store_true", help="Fail if any repo has doctor warnings.")
        sp.add_argument("--release", action="store_true", help="Treat unverified doc markers as failures.")
        sp.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
        if cmd_name == "dashboard":
            sp.add_argument("--lang", choices=("en", "fr"), default="en", help="Table language (default: en).")
            sp.add_argument("--inject", type=Path, help="Target Markdown file containing FLEET markers.")
            sp.add_argument("--start-marker", default=START_MARKER, help="Start marker for --inject.")
            sp.add_argument("--end-marker", default=END_MARKER, help="End marker for --inject.")
            sp.add_argument("--write", action="store_true", help="Write changes to --inject (default: dry-run).")
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = build_parser().parse_args(argv)
    try:
        entries = _resolve_entries(args)
        payload = audit_fleet(entries, strict=args.strict, release=args.release)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        if getattr(args, "json", False):
            print(json.dumps({"error": str(exc)}, indent=2))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.command == "audit":
        if args.json:
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            print(format_audit_report(payload))
        return int(payload["exit_code"])

    markdown = render_dashboard_markdown(payload, lang=args.lang)
    result: dict[str, Any] = {"markdown": markdown, "fleet": payload}
    if args.inject is not None:
        try:
            result["inject"] = inject_dashboard(
                args.inject,
                markdown,
                start_marker=args.start_marker,
                end_marker=args.end_marker,
                dry_run=not args.write,
            )
        except (OSError, ValueError) as exc:
            if args.json:
                print(json.dumps({"error": str(exc)}, indent=2))
            else:
                print(f"error: {exc}", file=sys.stderr)
            return 2

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    elif args.inject is not None:
        inj = result["inject"]
        print(f"[{inj['status'].upper()}] {inj['path']}")
    else:
        print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
