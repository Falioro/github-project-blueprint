"""Optional GitHub bootstrap via the GitHub CLI (``gh``) — dry-run by default.

Builds an explicit, reviewable plan of ``gh`` commands that configure a
repository the blueprint way (repo creation, settings, topics, labels, security
features, branch protection). Nothing is executed unless ``--apply`` is passed.

Library use::

    plan = build_plan("owner", "repo", topics=["python"], protect=True)
    results = execute_plan(plan, runner=my_runner)   # or dry_run_results(plan)

CLI use::

    python tools/bootstrap_github.py --repo owner/repo --topic python          # dry-run
    python tools/bootstrap_github.py --repo owner/repo --topic python --apply  # execute

Python 3.10+ standard library only. Requires ``gh`` (authenticated) for ``--apply``.
"""

from __future__ import annotations

import argparse
import json
import shlex
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Optional, Sequence, Tuple

try:  # Imported as ``tools.bootstrap_github``.
    from . import doctor
except ImportError:  # Executed as ``python tools/bootstrap_github.py``.
    import doctor  # type: ignore[no-redef]

#: ``(name, color, description)`` — matches the issue forms and dependabot.yml templates.
DEFAULT_LABELS: tuple[tuple[str, str, str], ...] = (
    ("bug", "d73a4a", "Something is not working"),
    ("enhancement", "a2eeef", "New feature or request"),
    ("documentation", "0075ca", "Improvements or additions to documentation"),
    ("dependencies", "0366d6", "Dependency updates (Dependabot)"),
    ("security", "b60205", "Security-related change"),
    ("breaking", "e11d21", "Introduces a breaking change"),
    ("good first issue", "7057ff", "Good for newcomers"),
)

DEFAULT_OSES: tuple[str, ...] = ("ubuntu-latest", "windows-latest")
DEFAULT_PYTHONS: tuple[str, ...] = ("3.10", "3.11", "3.12", "3.13")

Runner = Callable[[Sequence[str], Optional[str]], Tuple[int, str]]


def default_status_checks(
    oses: Sequence[str] = DEFAULT_OSES, pythons: Sequence[str] = DEFAULT_PYTHONS
) -> list[str]:
    """Check-run names produced by the template workflow (``<os> / Python <ver>``)."""
    return [f"{os_name} / Python {version}" for os_name in oses for version in pythons]


@dataclass(frozen=True)
class Step:
    """One ``gh`` invocation in the bootstrap plan."""

    id: str
    description: str
    argv: tuple[str, ...]
    stdin: str | None = None
    optional: bool = False


@dataclass(frozen=True)
class StepResult:
    """Outcome of a planned or executed step."""

    id: str
    description: str
    command: str
    status: str
    returncode: int | None
    output: str
    optional: bool


def display_command(step: Step) -> str:
    """Human-readable, copy-pastable (POSIX shell) rendering of a step."""
    cmd = shlex.join(step.argv)
    if step.stdin is not None:
        cmd += " <<'JSON'\n" + step.stdin + "\nJSON"
    return cmd


def protection_payload(
    checks: Sequence[str], *, required_reviews: int = 0, linear_history: bool = True
) -> dict[str, object]:
    """Branch-protection body for ``PUT /repos/{o}/{r}/branches/{b}/protection``."""
    reviews: dict[str, object] | None = None
    if required_reviews > 0:
        reviews = {
            "required_approving_review_count": required_reviews,
            "dismiss_stale_reviews": True,
            "require_code_owner_reviews": True,
        }
    return {
        "required_status_checks": {"strict": True, "contexts": list(checks)},
        "enforce_admins": False,
        "required_pull_request_reviews": reviews,
        "restrictions": None,
        "required_linear_history": linear_history,
        "allow_force_pushes": False,
        "allow_deletions": False,
        "required_conversation_resolution": True,
    }


def build_plan(
    owner: str,
    repo: str,
    *,
    create: bool = False,
    visibility: str = "private",
    source: str = ".",
    push: bool = False,
    description: str | None = None,
    topics: Sequence[str] = (),
    settings: bool = True,
    labels: bool = True,
    security: bool = True,
    protect: bool = False,
    branch: str = "main",
    checks: Sequence[str] | None = None,
    required_reviews: int = 0,
    linear_history: bool = True,
) -> list[Step]:
    """Return the ordered list of ``gh`` steps (nothing is executed here)."""
    if visibility not in {"private", "public", "internal"}:
        raise ValueError(f"Unsupported visibility: {visibility!r}")
    if required_reviews < 0:
        raise ValueError("required_reviews must be >= 0")
    slug = f"{owner}/{repo}"
    steps: list[Step] = []

    if create:
        argv = ["gh", "repo", "create", slug, f"--{visibility}", "--source", source, "--remote", "origin"]
        if description:
            argv += ["--description", description]
        if push:
            argv.append("--push")
        steps.append(Step("repo.create", f"Create {visibility} repository {slug} from {source}", tuple(argv)))

    if settings or topics or description:
        argv = ["gh", "repo", "edit", slug]
        if settings:
            argv += ["--enable-issues", "--enable-squash-merge", "--delete-branch-on-merge"]
        if description and not create:
            argv += ["--description", description]
        for topic in topics:
            argv += ["--add-topic", topic]
        if len(argv) > 4:
            steps.append(Step("repo.settings", "Apply repository settings and topics", tuple(argv)))

    if labels:
        for name, color, text in DEFAULT_LABELS:
            steps.append(Step(
                f"label.{name.replace(' ', '-')}",
                f"Create/update label '{name}'",
                ("gh", "label", "create", name, "--repo", slug, "--color", color,
                 "--description", text, "--force"),
            ))

    if security:
        for endpoint, text in (
            ("vulnerability-alerts", "Enable Dependabot vulnerability alerts"),
            ("automated-security-fixes", "Enable Dependabot security updates"),
            ("private-vulnerability-reporting", "Enable private vulnerability reporting (SECURITY.md)"),
        ):
            steps.append(Step(
                f"security.{endpoint}",
                text,
                ("gh", "api", "--method", "PUT", f"repos/{slug}/{endpoint}"),
                optional=True,
            ))

    if protect:
        body = protection_payload(
            checks if checks is not None else default_status_checks(),
            required_reviews=required_reviews,
            linear_history=linear_history,
        )
        steps.append(Step(
            "branch.protect",
            f"Protect '{branch}' (required CI checks, no force-push)",
            ("gh", "api", "--method", "PUT", f"repos/{slug}/branches/{branch}/protection",
             "-H", "Accept: application/vnd.github+json", "--input", "-"),
            stdin=json.dumps(body, indent=2),
        ))
    return steps


def preflight_steps(owner: str, repo: str) -> list[Step]:
    """Read-only checks run before ``--apply`` (gh present, authenticated, repo state)."""
    return [
        Step("preflight.gh", "GitHub CLI is installed", ("gh", "--version")),
        Step("preflight.auth", "GitHub CLI is authenticated", ("gh", "auth", "status")),
        Step("preflight.repo", f"Repository {owner}/{repo} exists", ("gh", "repo", "view", f"{owner}/{repo}",
                                                                    "--json", "nameWithOwner"), optional=True),
    ]


def subprocess_runner(argv: Sequence[str], stdin: str | None) -> tuple[int, str]:
    """Default runner: execute with ``subprocess`` (resolving ``gh`` on PATH)."""
    exe = shutil.which(argv[0])
    if exe is None:
        return 127, f"{argv[0]}: command not found (install https://cli.github.com/)"
    try:
        proc = subprocess.run(
            [exe, *argv[1:]],
            input=stdin,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError as exc:
        return 126, str(exc)
    return proc.returncode, (proc.stdout + proc.stderr).strip()


def dry_run_results(steps: Sequence[Step]) -> list[StepResult]:
    """Represent a plan without executing anything."""
    return [StepResult(s.id, s.description, display_command(s), "planned", None, "", s.optional) for s in steps]


def execute_plan(
    steps: Sequence[Step],
    *,
    runner: Runner = subprocess_runner,
    keep_going: bool = False,
    repo_exists: bool | None = None,
) -> list[StepResult]:
    """Execute steps in order. A failing non-optional step stops the run unless ``keep_going``."""
    results: list[StepResult] = []
    stopped = False
    for step in steps:
        cmd = display_command(step)
        if stopped:
            results.append(StepResult(step.id, step.description, cmd, "skipped", None,
                                      "not run: an earlier required step failed", step.optional))
            continue
        if step.id == "repo.create" and repo_exists:
            results.append(StepResult(step.id, step.description, cmd, "skipped", None,
                                      "repository already exists", step.optional))
            continue
        code, output = runner(step.argv, step.stdin)
        status = "ok" if code == 0 else "failed"
        results.append(StepResult(step.id, step.description, cmd, status, code, output, step.optional))
        if code != 0 and not step.optional and not keep_going:
            stopped = True
    return results


def run_bootstrap(
    plan: Sequence[Step],
    owner: str,
    repo: str,
    *,
    apply: bool = False,
    create: bool = False,
    keep_going: bool = False,
    runner: Runner = subprocess_runner,
) -> tuple[list[StepResult], list[StepResult], int]:
    """Return ``(preflight_results, step_results, exit_code)``."""
    preflight = preflight_steps(owner, repo)
    if not apply:
        return dry_run_results(preflight), dry_run_results(plan), 0

    pre_results = execute_plan(preflight, runner=runner)
    required_failed = any(r.status != "ok" and not r.optional for r in pre_results)
    repo_check = next(r for r in pre_results if r.id == "preflight.repo")
    repo_exists = repo_check.status == "ok"
    if required_failed:
        return pre_results, [
            StepResult(s.id, s.description, display_command(s), "skipped", None, "preflight failed", s.optional)
            for s in plan
        ], 1
    if not repo_exists and not create:
        return pre_results, [
            StepResult(s.id, s.description, display_command(s), "skipped", None,
                       "repository not found: pass --create or fix --repo", s.optional)
            for s in plan
        ], 1

    results = execute_plan(plan, runner=runner, keep_going=keep_going, repo_exists=repo_exists)
    code = 1 if any(r.status == "failed" and not r.optional for r in results) else 0
    return pre_results, results, code


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="bootstrap_github.py",
        description=(
            "Plan (default) or apply (--apply) the GitHub-side setup of a blueprint repository "
            "using the gh CLI: repo creation, settings, topics, labels, security, branch protection."
        ),
    )
    parser.add_argument("--path", type=Path, default=Path("."), help="Local repository (default: .).")
    parser.add_argument("--repo", metavar="OWNER/NAME", help="Target repository (default: from git remote origin).")
    parser.add_argument("--create", action="store_true", help="Create the GitHub repository from --path.")
    vis = parser.add_mutually_exclusive_group()
    vis.add_argument("--public", action="store_const", const="public", dest="visibility")
    vis.add_argument("--private", action="store_const", const="private", dest="visibility",
                     help="Visibility for --create (default: private).")
    parser.set_defaults(visibility="private")
    parser.add_argument("--push", action="store_true", help="With --create: push the current branch.")
    parser.add_argument("--description", help="Repository description.")
    parser.add_argument("--topic", action="append", dest="topics", default=[], metavar="TOPIC",
                        help="GitHub topic to add (repeatable).")
    parser.add_argument("--no-settings", action="store_true", help="Skip issues/squash/delete-branch settings.")
    parser.add_argument("--no-labels", action="store_true", help="Skip the standard label set.")
    parser.add_argument("--no-security", action="store_true", help="Skip Dependabot alerts/updates and PVR.")
    parser.add_argument("--protect", action="store_true", help="Add branch protection with required CI checks.")
    parser.add_argument("--branch", default="main", help="Branch to protect (default: main).")
    parser.add_argument("--check", action="append", dest="checks", metavar="NAME",
                        help="Required status check name (repeatable). Default: template matrix job names.")
    parser.add_argument("--required-reviews", type=int, default=0,
                        help="Required approving reviews (default 0 so solo maintainers can merge).")
    parser.add_argument("--no-linear-history", action="store_true", help="Allow merge commits on the branch.")
    parser.add_argument("--apply", action="store_true", help="Execute the plan (default: dry-run only).")
    parser.add_argument("--keep-going", action="store_true", help="Continue after a failed required step.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    return parser


def _resolve_slug(args: argparse.Namespace) -> tuple[str, str]:
    if args.repo:
        parts = args.repo.strip().split("/")
        if len(parts) != 2 or not all(parts):
            raise ValueError(f"--repo must look like OWNER/NAME, got {args.repo!r}")
        return parts[0], parts[1]
    slug = doctor.detect_github_slug(args.path.resolve())
    if slug is None:
        raise ValueError("Cannot detect OWNER/NAME from git remote 'origin'; pass --repo OWNER/NAME.")
    return slug


def main(argv: list[str] | None = None, *, runner: Runner = subprocess_runner) -> int:
    """CLI entry point."""
    args = build_parser().parse_args(argv)
    try:
        owner, repo = _resolve_slug(args)
        plan = build_plan(
            owner, repo,
            create=args.create, visibility=args.visibility, source=str(args.path), push=args.push,
            description=args.description, topics=args.topics, settings=not args.no_settings,
            labels=not args.no_labels, security=not args.no_security, protect=args.protect,
            branch=args.branch, checks=args.checks, required_reviews=args.required_reviews,
            linear_history=not args.no_linear_history,
        )
    except ValueError as exc:
        if args.json:
            print(json.dumps({"error": str(exc)}, indent=2))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 2

    pre, results, code = run_bootstrap(
        plan, owner, repo, apply=args.apply, create=args.create, keep_going=args.keep_going, runner=runner
    )

    if args.json:
        print(json.dumps({
            "repo": f"{owner}/{repo}",
            "dry_run": not args.apply,
            "preflight": [asdict(r) for r in pre],
            "steps": [asdict(r) for r in results],
            "exit_code": code,
        }, indent=2, ensure_ascii=False))
        return code

    mode = "APPLY" if args.apply else "DRY-RUN (nothing executed; re-run with --apply)"
    print(f"GitHub bootstrap for {owner}/{repo} - {mode}")
    for title, group in (("Preflight", pre), ("Plan", results)):
        print(f"\n{title}:")
        for res in group:
            flag = " (optional)" if res.optional else ""
            print(f"  [{res.status.upper()}] {res.id}{flag}: {res.description}")
            lines = res.command.splitlines()
            print(f"      $ {lines[0]}")
            for line in lines[1:]:
                print(f"        {line}")
            if res.output and res.status != "ok":
                print(f"      -> {res.output.splitlines()[0][:200]}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
