"""Cross-IDE installer for the github-project-blueprint Agent Skill.

Supports Antigravity, Claude Code, OpenAI Codex, the shared ``.agents/skills``
convention, DeepSeek/Hermes (via ``hermes`` preset or ``--target``), and any
custom skills directory. Also exposes ``--doctor PATH`` to audit an existing
repository against the blueprint (see ``tools/doctor.py``). Uses only the
Python 3.10+ standard library.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

try:  # Imported as ``tools.install`` (tests / library use).
    from . import doctor
except ImportError:  # Executed as ``python tools/install.py``.
    import doctor  # type: ignore[no-redef]

SKILL_NAME = "github-project-blueprint"
REPO_ROOT = Path(__file__).resolve().parent.parent
#: Installed alongside SKILL.md so agents can run the doctor/bootstrap tools
#: and read the guides directly from the skill directory.
DEFAULT_FILES: tuple[str, ...] = ("SKILL.md", "templates", "tools", "docs")
_COPY_IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc")


@dataclass(frozen=True)
class TargetResult:
    """Result of installing (or planning to install) the skill into one path."""

    ide: str
    destination: str
    mode: str
    status: str
    message: str


def default_ide_paths(home: Path | None = None) -> dict[str, Path]:
    """Return the default skill installation directory for each supported IDE."""
    base = home if home is not None else Path.home()
    return {
        "antigravity": base / ".gemini" / "config" / "skills" / SKILL_NAME,
        "claude": base / ".claude" / "skills" / SKILL_NAME,
        "codex": base / ".codex" / "skills" / SKILL_NAME,
        "agents": base / ".agents" / "skills" / SKILL_NAME,
        "hermes": base / ".hermes" / "skills" / SKILL_NAME,
    }


def detect_available_ides(home: Path | None = None) -> list[str]:
    """Return IDE preset names whose parent skills directory already exists."""
    paths = default_ide_paths(home=home)
    return [name for name, dest in paths.items() if dest.parent.exists()]


def _remove_existing(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)


def _install_copy(source_root: Path, destination: Path, items: Iterable[str]) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    for item in items:
        src = source_root / item
        if not src.exists():
            continue
        dst = destination / item
        _remove_existing(dst)
        if src.is_dir():
            shutil.copytree(src, dst, ignore=_COPY_IGNORE)
        else:
            shutil.copy2(src, dst)


def _install_link(source_root: Path, destination: Path, items: Iterable[str]) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    for item in items:
        src = source_root / item
        if not src.exists():
            continue
        dst = destination / item
        _remove_existing(dst)
        os.symlink(src, dst, target_is_directory=src.is_dir())


def install_to_target(
    ide: str,
    destination: Path,
    *,
    source_root: Path = REPO_ROOT,
    mode: str = "copy",
    include_templates: bool = True,
    dry_run: bool = False,
) -> TargetResult:
    """Install the skill into a single destination directory."""
    if mode not in {"copy", "link"}:
        raise ValueError(f"Unsupported mode: {mode!r} (expected 'copy' or 'link')")

    items = DEFAULT_FILES if include_templates else ("SKILL.md",)
    skill_file = source_root / "SKILL.md"
    if not skill_file.is_file():
        raise FileNotFoundError(f"Missing SKILL.md at {skill_file}")

    if dry_run:
        return TargetResult(
            ide=ide,
            destination=str(destination),
            mode=mode,
            status="planned",
            message=f"Would install {', '.join(items)} via {mode}",
        )

    try:
        if mode == "link":
            _install_link(source_root, destination, items)
        else:
            _install_copy(source_root, destination, items)
    except OSError as exc:
        return TargetResult(
            ide=ide,
            destination=str(destination),
            mode=mode,
            status="error",
            message=str(exc),
        )

    return TargetResult(
        ide=ide,
        destination=str(destination),
        mode=mode,
        status="installed",
        message=f"Installed {', '.join(items)} via {mode}",
    )


def resolve_targets(
    ides: list[str] | None = None,
    *,
    custom_targets: list[Path] | None = None,
    detected_only: bool = False,
    home: Path | None = None,
) -> list[tuple[str, Path]]:
    """Resolve CLI/library target selections into ``(ide_label, path)`` pairs."""
    presets = default_ide_paths(home=home)
    resolved: list[tuple[str, Path]] = []

    if detected_only:
        for name in detect_available_ides(home=home):
            resolved.append((name, presets[name]))

    for ide in ides or []:
        key = ide.lower()
        if key == "all":
            for name, path in presets.items():
                resolved.append((name, path))
        elif key in presets:
            resolved.append((key, presets[key]))
        else:
            valid = ", ".join([*presets.keys(), "all"])
            raise ValueError(f"Unknown IDE preset {ide!r}. Valid options: {valid}")

    for target in custom_targets or []:
        target_path = Path(target).expanduser()
        if target_path.name != SKILL_NAME:
            target_path = target_path / SKILL_NAME
        resolved.append(("custom", target_path))

    # Deduplicate while preserving order.
    deduped: list[tuple[str, Path]] = []
    seen: set[Path] = set()
    for label, path in resolved:
        norm = path.resolve(strict=False)
        if norm not in seen:
            seen.add(norm)
            deduped.append((label, path))
    return deduped


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="install.py",
        description=(
            "Install the github-project-blueprint Agent Skill into Antigravity, "
            "Claude Code, Codex, .agents/skills, Hermes/DeepSeek, or a custom folder."
        ),
    )
    parser.add_argument(
        "--ide",
        action="append",
        dest="ides",
        metavar="NAME",
        help=(
            "Target IDE preset (repeatable): antigravity, claude, codex, "
            "agents, hermes, or all."
        ),
    )
    parser.add_argument(
        "--detected",
        action="store_true",
        help="Install into every IDE preset whose parent skills/ folder exists.",
    )
    parser.add_argument(
        "--target",
        action="append",
        dest="targets",
        type=Path,
        metavar="PATH",
        help=(
            "Custom skills directory (repeatable). Appends "
            f"'{SKILL_NAME}' if not already present."
        ),
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--copy",
        action="store_const",
        const="copy",
        dest="mode",
        help="Copy files into the destination (default).",
    )
    mode_group.add_argument(
        "--link",
        action="store_const",
        const="link",
        dest="mode",
        help="Create symlinks pointing to this repository.",
    )
    parser.set_defaults(mode="copy")
    parser.add_argument(
        "--no-templates",
        action="store_true",
        help="Install only SKILL.md (without templates/, tools/ and docs/).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show planned actions without modifying files.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List known IDE presets and whether their parent folder exists.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON output.",
    )
    doctor_group = parser.add_argument_group(
        "doctor mode",
        "Audit an existing repository instead of installing the skill.",
    )
    doctor_group.add_argument(
        "--doctor",
        nargs="?",
        const=Path("."),
        type=Path,
        metavar="PATH",
        help="Check PATH (default: current directory) against the blueprint.",
    )
    doctor.add_doctor_options(doctor_group)
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.doctor is not None:
        try:
            payload = doctor.run_doctor(
                args.doctor,
                fix=args.fix,
                dry_run=args.dry_run,
                strict=args.strict,
                release=args.release,
                owner=args.owner,
                repo_name=args.repo_name,
                project_name=args.project_name,
            )
        except NotADirectoryError as exc:
            if args.json:
                print(json.dumps({"error": str(exc)}, indent=2))
            else:
                print(f"error: {exc}", file=sys.stderr)
            return 2
        return doctor.emit(payload, as_json=args.json)

    if args.fix or args.strict or args.release:
        parser.error("--fix/--strict/--release require --doctor")

    if args.list:
        presets = default_ide_paths()
        payload = [
            {
                "ide": name,
                "destination": str(path),
                "parent_exists": path.parent.exists(),
                "installed": (path / "SKILL.md").is_file(),
            }
            for name, path in presets.items()
        ]
        if args.json:
            print(json.dumps({"skill": SKILL_NAME, "presets": payload}, indent=2))
        else:
            for entry in payload:
                state = "installed" if entry["installed"] else (
                    "detected" if entry["parent_exists"] else "not found"
                )
                print(f"{entry['ide']:<12} {state:<10} {entry['destination']}")
        return 0

    try:
        targets = resolve_targets(
            args.ides,
            custom_targets=args.targets,
            detected_only=args.detected,
        )
    except ValueError as exc:
        if args.json:
            print(json.dumps({"error": str(exc)}, indent=2))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 2

    if not targets:
        msg = "No targets selected. Pass --ide, --detected, --target, or --list."
        if args.json:
            print(json.dumps({"error": msg}, indent=2))
        else:
            print(msg, file=sys.stderr)
        return 2

    results = [
        install_to_target(
            ide,
            dest,
            mode=args.mode,
            include_templates=not args.no_templates,
            dry_run=args.dry_run,
        )
        for ide, dest in targets
    ]
    exit_code = 1 if any(r.status == "error" for r in results) else 0

    if args.json:
        print(
            json.dumps(
                {
                    "skill": SKILL_NAME,
                    "dry_run": args.dry_run,
                    "results": [asdict(r) for r in results],
                },
                indent=2,
            )
        )
    else:
        for res in results:
            print(f"[{res.status.upper()}] {res.ide}: {res.destination} ({res.message})")

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
