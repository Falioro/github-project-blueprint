# github-project-blueprint Blueprint

## System Overview
`github-project-blueprint` is a portable, zero-dependency (Python 3.10+ stdlib) Agent Skill and tooling repository for initializing, auditing, hardening, and releasing GitHub repositories. The root directory holds the skill definition ([`./SKILL.md`](./SKILL.md)), human-maintained bilingual documentation ([`./README.md`](./README.md), [`./README.fr.md`](./README.fr.md)), reusable templates, and the `tools/` Python package.

## Subdirectories & System Boundaries
- **tools**: [`./tools/README.md`](./tools/README.md) - Python 3.10+ stdlib CLI/library package containing `bootstrap_github.py` (dry-run-first `gh` provisioning), `doctor.py` (repository integrity checks and non-destructive template fixes), `fleet.py` (multi-repository auditing and Markdown dashboard injection), and `install.py` (cross-IDE skill installation).
- **Skill Definition**: [`./SKILL.md`](./SKILL.md) - Portable Agent Skill entrypoint defining the repository initialization, hardening, and release procedure.
- **Non-code assets** (excluded from EGM code contract bootstrapping): `templates/`, `docs/`, `examples/`, and `tests/`.

## Global Invariants
- All executable tooling under `tools/` targets Python 3.10+ standard library only (no third-party runtime dependencies).
- Remediation and provisioning tools default to safe, non-destructive behavior: `doctor.apply_fixes` never overwrites existing files, `fleet.inject_dashboard` defaults to `dry_run=True` (writes only with `--write`), and `bootstrap_github.run_bootstrap` never invokes `runner` when `apply=False`.
- Forbidden binary/secret/env extensions (`FORBIDDEN_EXTENSIONS` and `.env*` outside `SAFE_ENV_NAMES`) are enforced across repository integrity checks.
- This `EGM.md` blueprint preserves the pre-existing human-maintained bilingual `README.md` and `README.fr.md` untouched.

## Global Side Effects
- Local filesystem reads/writes for repository scanning, template creation (`doctor.py --fix`), Markdown dashboard injection (`fleet.py dashboard --write`), and skill installation (`install.py --copy` / `--link`).
- External subprocess invocations to `git` (`doctor.py`, via `fleet.py` and `bootstrap_github.py`) and `gh` / GitHub REST API (`bootstrap_github.py --apply`).

## System Verification
- Run: `python -m compileall -q tools tests`
- Run: `python -W error::ResourceWarning -m unittest discover -s tests -v` (with `BLUEPRINT_RELEASE_CHECK="1"` to match `.github/workflows/test.yml`)
