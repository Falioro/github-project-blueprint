# tools

## Overview
Python 3.10+ standard-library-only CLI and library package powering `github-project-blueprint`. It provides repository auditing and template remediation (`doctor.py`), multi-repository fleet auditing and Markdown dashboard injection (`fleet.py`), cross-IDE skill installation (`install.py`), and dry-run-first GitHub repository provisioning via `gh` (`bootstrap_github.py`).

## Interface

### `bootstrap_github.py` — GitHub repository provisioning (`gh` CLI wrapper)
- Constants: `[bootstrap_github.py:DEFAULT_LABELS]` (7 default labels), `[bootstrap_github.py:DEFAULT_OSES]` (`'ubuntu-latest'`, `'windows-latest'`), `[bootstrap_github.py:DEFAULT_PYTHONS]` (`'3.10'`–`'3.13'`).
- Types: `[bootstrap_github.py:Runner]`, `[bootstrap_github.py:Step]` (frozen dataclass), `[bootstrap_github.py:StepResult]` (frozen dataclass).
- Planning & execution: `[bootstrap_github.py:default_status_checks]`, `[bootstrap_github.py:display_command]`, `[bootstrap_github.py:protection_payload]`, `[bootstrap_github.py:build_plan]`, `[bootstrap_github.py:preflight_steps]`, `[bootstrap_github.py:subprocess_runner]`, `[bootstrap_github.py:dry_run_results]`, `[bootstrap_github.py:execute_plan]`, `[bootstrap_github.py:run_bootstrap]`.
- CLI: `[bootstrap_github.py:build_parser]` (`--path`, `--repo`, `--create`, `--public`, `--private`, `--push`, `--description`, `--topic`, `--no-settings`, `--no-labels`, `--no-security`, `--protect`, `--branch`, `--check`, `--required-reviews`, `--no-linear-history`, `--apply`, `--keep-going`, `--json`), `[bootstrap_github.py:main]`.

### `doctor.py` — Repository integrity auditor & template fixer
- Constants: `[doctor.py:TEMPLATES_DIR]`, `[doctor.py:PASS]`, `[doctor.py:WARN]`, `[doctor.py:FAIL]`, `[doctor.py:TEMPLATE_MAP]` (15 mappings), `[doctor.py:FORBIDDEN_EXTENSIONS]` (13 extensions), `[doctor.py:UNVERIFIED_MARKERS]`, `[doctor.py:PLACEHOLDERS]`, `[doctor.py:SAFE_ENV_NAMES]`, `[doctor.py:GITHUB_WARN_BYTES]` (50 MiB), `[doctor.py:GITHUB_LIMIT_BYTES]` (100 MiB).
- Regexes: `[doctor.py:LINK_RE]`, `[doctor.py:CHANGELOG_SECTION_RE]`, `[doctor.py:FENCE_RE]`, `[doctor.py:INLINE_CODE_RE]`.
- Types: `[doctor.py:Check]` (frozen dataclass), `[doctor.py:FixAction]` (frozen dataclass).
- Inspection & checks: `[doctor.py:is_git_repo]`, `[doctor.py:parse_github_url]`, `[doctor.py:detect_github_slug]`, `[doctor.py:list_repo_files]`, `[doctor.py:is_forbidden_name]`, `[doctor.py:markdown_docs]`, `[doctor.py:broken_relative_links]`, `[doctor.py:run_checks]`, `[doctor.py:summarize]`, `[doctor.py:exit_code_for]`.
- Remediation & CLI: `[doctor.py:render_template]`, `[doctor.py:apply_fixes]`, `[doctor.py:format_report]`, `[doctor.py:run_doctor]`, `[doctor.py:emit]`, `[doctor.py:add_doctor_options]` (`--fix`, `--strict`, `--release`, `--owner`, `--repo-name`, `--project-name`), `[doctor.py:build_parser]`, `[doctor.py:main]`.

### `fleet.py` — Multi-repository auditor & profile dashboard generator
- Constants: `[fleet.py:START_MARKER]` (`<!-- FLEET:START -->`), `[fleet.py:END_MARKER]` (`<!-- FLEET:END -->`).
- Types: `[fleet.py:RepoFleetReport]` (frozen dataclass).
- Parsing & auditing: `[fleet.py:count_readme_statuses]`, `[fleet.py:extract_latest_version]`, `[fleet.py:audit_repo_entry]`, `[fleet.py:load_manifest]`, `[fleet.py:audit_fleet]`.
- Rendering & injection: `[fleet.py:render_progress_bar]`, `[fleet.py:render_dashboard_markdown]`, `[fleet.py:inject_dashboard]`, `[fleet.py:format_audit_report]`.
- CLI: `[fleet.py:build_parser]` (subcommands `audit`, `dashboard`; flags `--manifest`, `--strict`, `--release`, `--json`, `--lang`, `--inject`, `--start-marker`, `--end-marker`, `--write`), `[fleet.py:main]`.

### `install.py` — Cross-IDE skill installer
- Constants: `[install.py:SKILL_NAME]` (`'github-project-blueprint'`), `[install.py:REPO_ROOT]`, `[install.py:DEFAULT_FILES]` (`'SKILL.md'`, `'templates'`, `'tools'`, `'docs'`).
- Types: `[install.py:TargetResult]` (frozen dataclass).
- Installer API: `[install.py:default_ide_paths]` (`antigravity`, `claude`, `codex`, `agents`, `hermes`), `[install.py:detect_available_ides]`, `[install.py:install_to_target]`, `[install.py:resolve_targets]`.
- CLI: `[install.py:build_parser]` (`--ide`, `--detected`, `--target`, `--copy`, `--link`, `--no-templates`, `--dry-run`, `--list`, `--json`, `--doctor`, plus shared options from `doctor.add_doctor_options`), `[install.py:main]`.

## Invariants
- `[bootstrap_github.py:build_plan]` requires `visibility` in `{'private', 'public', 'internal'}` and `required_reviews >= 0` (else raises `ValueError`); `repo.settings` is only appended when `len(argv) > 4` and passes description only when `create` is `False`; security API steps and `preflight.repo` are `optional=True`.
- `[bootstrap_github.py:_resolve_slug]` requires `--repo` to split into two non-empty parts on `/` or relies on `doctor.detect_github_slug` returning non-`None` (else raises `ValueError`).
- `[bootstrap_github.py:run_bootstrap]` never invokes `runner` when `apply=False` (exit code `0`); when `apply=True`, skips plan steps and returns `1` if any non-optional preflight fails or if the repo does not exist and `create=False`.
- `[bootstrap_github.py:execute_plan]` halts on the first failing non-optional step (marking remaining steps `'skipped'`) unless `keep_going=True`; skips `repo.create` when `repo_exists` is truthy.
- `[bootstrap_github.py:protection_payload]` fixes `enforce_admins=False`, `allow_force_pushes=False`, `allow_deletions=False`, `required_conversation_resolution=True`, and `required_status_checks.strict=True`; sets `required_pull_request_reviews` to `None` unless `required_reviews > 0`.
- `[bootstrap_github.py:main]` returns `2` on `ValueError`, `1` on required step/preflight failure, and `0` otherwise.
- `[doctor.py:run_checks]` raises `NotADirectoryError` for non-directories (`main` returns `2`).
- `[doctor.py:exit_code_for]` returns `1` when worst status is `>= WARN` (`strict=True`) or `>= FAIL` (`strict=False`), else `0`; `[doctor.py:run_doctor]` sets `exit_code=1` if any `FixAction` has `status == 'error'`.
- `[doctor.py:apply_fixes]` never overwrites existing files (`status='skipped'`); `[doctor.py:render_template]` substitutes only placeholders whose value is truthy.
- `[doctor.py:is_forbidden_name]` always allows `SAFE_ENV_NAMES`, blocks `.env` / other `.env.*`, and matches `FORBIDDEN_EXTENSIONS` case-insensitively.
- `[doctor.py:_content_checks]` strips fenced/inline code blocks before checking links, placeholders, and unverified markers; marks unverified markers `FAIL` only when `release=True` (`WARN` otherwise) and excludes `SKILL.md`.
- `[doctor.py:list_repo_files]` skips `_SKIP_WALK_DIRS` (`.git`, `__pycache__`, `.venv`, `venv`, `node_modules`, `.tox`, `.mypy_cache`) when falling back to `os.walk`.
- `[fleet.py:count_readme_statuses]` skips separator rows and ignores cells where `(has_done + has_partial + has_unknown) != 1`; `[fleet.py:extract_latest_version]` returns `'v<version>'` or `None`.
- `[fleet.py:audit_repo_entry]` returns `exists=False`, `exit_code=1` when the resolved path is not a directory; `[fleet.py:audit_fleet]` returns `exit_code=1` if any repo report has `exit_code != 0`.
- `[fleet.py:load_manifest]` accepts only a JSON list or dict with a `'repos'` list where each entry is a `str` or dict with `'path'` (else `ValueError`); `[fleet.py:_resolve_entries]` raises `ValueError` if no entries are resolved.
- `[fleet.py:render_progress_bar]` returns `'—'` when `total <= 0` and clamps ratio to `[0.0, 1.0]`.
- `[fleet.py:inject_dashboard]` requires both markers with `end_idx >= start_idx` (else `ValueError`), defaults to `dry_run=True`, and writes only when changed and not `dry_run`.
- `[fleet.py:main]` returns `2` on `OSError`, `ValueError`, or `json.JSONDecodeError`.
- `[install.py:install_to_target]` requires `mode` in `{'copy', 'link'}` (`ValueError`) and `source_root / 'SKILL.md'` to exist (`FileNotFoundError`); catches `OSError` and returns `status='error'`; copies/links `DEFAULT_FILES` when `include_templates=True`, else `('SKILL.md',)`.
- `[install.py:resolve_targets]` accepts only preset keys from `default_ide_paths` or `'all'` (case-insensitive), appends `SKILL_NAME` to custom targets when needed, and deduplicates by resolved path; `[install.py:main]` rejects `--fix`/`--strict`/`--release` without `--doctor` and returns `2` on invalid/empty targets or `NotADirectoryError`, `1` on install error, `0` otherwise.

## Side Effects
- `[bootstrap_github.py:subprocess_runner]` resolves executables with `shutil.which` and runs subprocesses capturing stdout/stderr (returns `127` if missing, `126` on `OSError`); `[bootstrap_github.py:run_bootstrap]` with `apply=True` executes `gh` CLI and `gh api PUT` mutations; `[bootstrap_github.py:_resolve_slug]` calls `doctor.detect_github_slug` (`git remote get-url origin`).
- `[doctor.py:_git]` executes `git` subprocesses (`rev-parse`, `remote get-url`, `ls-files -z`); `[doctor.py:list_repo_files]` / `broken_relative_links` / `_content_checks` read disk files and sizes; `[doctor.py:apply_fixes]` creates parent directories and writes UTF-8 LF files when `dry_run=False`; `[doctor.py:run_doctor]` re-runs `run_checks` if any file was created.
- `[fleet.py:_TOOLS_DIR]` inserts the `tools/` directory into `sys.path` at import time if absent; `[fleet.py:audit_repo_entry]` checks filesystem paths and delegates to `doctor`; `[fleet.py:load_manifest]` / `_read_text` read JSON/Markdown files; `[fleet.py:inject_dashboard]` overwrites `readme_path` (UTF-8, `\n`) when `--write` is passed and content changed.
- `[install.py:_remove_existing]` unlinks existing files/symlinks or removes directories (`shutil.rmtree`); `[install.py:_install_copy]` copies trees/files ignoring `__pycache__` and `*.pyc`; `[install.py:_install_link]` creates symlinks via `os.symlink`; `[install.py:build_parser]` mutates the argparse group via `doctor.add_doctor_options`.
- All four CLI `main()` entry points write formatted output or JSON to `stdout` and error messages (when not `--json`) to `stderr`.

## Verification
- Run: `python -m compileall -q tools tests`
- Run: `python -W error::ResourceWarning -m unittest discover -s tests -v` (CI sets `BLUEPRINT_RELEASE_CHECK="1"`)
