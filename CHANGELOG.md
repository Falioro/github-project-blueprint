# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.2.0] - 2026-12-29

### Added
- **`tools/fleet.py` (`blueprint-fleet`)**: multi-repository fleet auditor (`audit`) and profile README progress dashboard generator/injector (`dashboard --inject README.md --write`), parsing `doctor` health scores, `CHANGELOG.md` versions, Rust mirror presence, and README `✅`/`🟡`/`❌` status tables (Python 3.10+ stdlib only, `--json` & `--help`).
- Offline unit tests in `tests/test_fleet.py`.

## [1.1.0] - 2026-12-21

### Added
- **Collaboration template pack** under `templates/`: `.github/PULL_REQUEST_TEMPLATE.md`, `.github/ISSUE_TEMPLATE/{bug_report.yml,feature_request.yml,config.yml}`, `.github/CODEOWNERS`, `.github/dependabot.yml` (safe `github-actions` default), `SECURITY.md`, `LICENSE`, and `gitignore`. Also applied to this repository itself.
- **`tools/doctor.py` & `tools/install.py --doctor PATH`**: audits an existing repository across git, hygiene, collaboration, CI, README, and content checks, with `--strict`, `--release`, `--json`, and non-destructive `--fix` (combine with `--dry-run`, `--owner`, `--repo-name`, `--project-name`).
- **`tools/bootstrap_github.py`**: optional `gh` CLI wrapper (dry-run by default, `--apply` to execute) covering repository creation, settings, topics, standard labels, security features, and branch protection.
- **Complete before/after example** in `examples/` (`tiny-hexdump`: `7 pass, 10 warn, 4 fail` → `27 pass, 0 warn, 0 fail`).
- **Operational guides**: `docs/branching.md` (trunk-based vs release branches) and `docs/troubleshooting.md` (Windows, doctor, `gh`, and CI).
- Offline unit tests in `tests/test_doctor.py` and `tests/test_bootstrap_github.py`, plus doctor & new-folder assertions in `tests/test_install.py`.

### Changed
- `tools/install.py` now installs `tools/` and `docs/` alongside `SKILL.md` and `templates/` (skipping `__pycache__` and `*.pyc`).
- `templates/test_repo_integrity.py` and `tests/test_repo_integrity.py` now strip fenced/inline code spans before scanning links and release markers, and walk `docs/**/*.md`.
- Updated `SKILL.md`, `README.md`, and `README.fr.md` to document the new collaboration pack, doctor mode, `gh` bootstrapper, example, and guides.

## [1.0.0] - 2026-12-21

### Added
- `SKILL.md`: portable Agent Skill definition for `github-project-blueprint`.
- `tools/install.py`: cross-IDE Python stdlib installer supporting Antigravity, Claude Code, OpenAI Codex, `.agents/skills`, Hermes/DeepSeek, and custom `--target` directories with `--copy`, `--link`, `--dry-run`, `--list`, and `--json`.
- `templates/`: reusable templates for `.github/workflows/test.yml`, `test_repo_integrity.py`, bilingual READMEs, `CHANGELOG.md`, and `CONTRIBUTING.md`.
- `tests/`: offline unit tests for the installer and repository integrity checks (tracked extensions, relative Markdown links, `SKILL.md` frontmatter, and optional `BLUEPRINT_RELEASE_CHECK=1` guard).
- `.github/workflows/test.yml`: multi-OS CI matrix (`ubuntu-latest`, `windows-latest` × Python `3.10..3.13`).
- Bilingual documentation (`README.md`, `README.fr.md`), `CONTRIBUTING.md`, `LICENSE` (MIT), and `.gitignore`.
