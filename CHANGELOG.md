# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-21

### Added
- `SKILL.md`: portable Agent Skill definition for `github-project-blueprint`.
- `tools/install.py`: cross-IDE Python stdlib installer supporting Antigravity, Claude Code, OpenAI Codex, `.agents/skills`, Hermes/DeepSeek, and custom `--target` directories with `--copy`, `--link`, `--dry-run`, `--list`, and `--json`.
- `templates/`: reusable templates for `.github/workflows/test.yml`, `test_repo_integrity.py`, bilingual READMEs, `CHANGELOG.md`, and `CONTRIBUTING.md`.
- `tests/`: offline unit tests for the installer and repository integrity checks (tracked extensions, relative Markdown links, `SKILL.md` frontmatter, and optional `BLUEPRINT_RELEASE_CHECK=1` guard).
- `.github/workflows/test.yml`: multi-OS CI matrix (`ubuntu-latest`, `windows-latest` × Python `3.10..3.13`).
- Bilingual documentation (`README.md`, `README.fr.md`), `CONTRIBUTING.md`, `LICENSE` (MIT), and `.gitignore`.
