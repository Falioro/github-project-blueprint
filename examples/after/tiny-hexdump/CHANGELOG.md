# Changelog

All notable changes to `tiny-hexdump` will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-21

### Added
- Library and CLI module `tools/hexdump.py` with `--width`, `--offset`, `--length`, and `--json`.
- Proper file handle management (`with open(...)`) verified under `-W error::ResourceWarning`.
- Offline unit tests in `tests/test_hexdump.py` and integrity guard in `tests/test_repo_integrity.py`.
- Full `github-project-blueprint` hygiene and collaboration pack (`LICENSE`, `.gitignore`, `CONTRIBUTING.md`, `SECURITY.md`, PR/issue templates, `CODEOWNERS`, `dependabot.yml`, multi-OS CI).
