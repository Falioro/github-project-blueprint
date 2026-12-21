# github-project-blueprint

[![CI](https://github.com/Falioro/github-project-blueprint/actions/workflows/test.yml/badge.svg)](https://github.com/Falioro/github-project-blueprint/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/Falioro/github-project-blueprint)](https://github.com/Falioro/github-project-blueprint/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)

> **Language:** English | [Français](README.fr.md)

Portable **Agent Skill** (`SKILL.md`) for initializing, structuring, hardening, and releasing GitHub repositories — with reusable templates and a cross-IDE installer (Python stdlib only).

## Summary

| Field | Value |
| :--- | :--- |
| Format | Open Agent Skills (`SKILL.md` with YAML frontmatter) |
| Installer | `tools/install.py` (Python 3.10+ stdlib only, `--json` & `--help`) |
| Templates | `templates/` (CI workflow, integrity test, bilingual READMEs, docs) |
| License | MIT |

## IDE / Agent Compatibility

| IDE / Agent | Preset | Default Skills Directory | Status |
| :--- | :--- | :--- | :---: |
| **Antigravity** | `--ide antigravity` | `~/.gemini/config/skills/github-project-blueprint` | ✅ |
| **Claude Code** | `--ide claude` | `~/.claude/skills/github-project-blueprint` | ✅ |
| **OpenAI Codex** | `--ide codex` | `~/.codex/skills/github-project-blueprint` | ✅ |
| **Shared `.agents`** | `--ide agents` | `~/.agents/skills/github-project-blueprint` | ✅ |
| **Hermes / DeepSeek** | `--ide hermes` / `--target <dir>` | `~/.hermes/skills/github-project-blueprint` or custom path | ✅ |

> **Tip:** For project-local or DeepSeek/Hermes custom skill folders (such as a `.skills/` folder or a plugin skill pack), pass `--target <path>`.

## Components Status

| Component | Status | Notes |
| :--- | :---: | :--- |
| `SKILL.md` | ✅ | Verbatim Agent Skill definition |
| `tools/install.py` | ✅ | Multi-IDE copy/symlink installer with `--json`, `--dry-run`, `--list` |
| `templates/` | ✅ | Reusable CI workflow, `test_repo_integrity.py`, bilingual README, CHANGELOG, CONTRIBUTING |
| Offline unit tests | ✅ | `tests/test_install.py` & `tests/test_repo_integrity.py` |
| Multi-OS CI | ✅ | `ubuntu-latest` & `windows-latest` × Python `3.10..3.13` |

## Tools & Templates

| Path | Purpose |
| :--- | :--- |
| [`SKILL.md`](SKILL.md) | Core Agent Skill instructions |
| [`tools/install.py`](tools/install.py) | Importable library & CLI installer for multiple IDEs |
| [`templates/.github/workflows/test.yml`](templates/.github/workflows/test.yml) | Multi-OS GitHub Actions workflow template |
| [`templates/test_repo_integrity.py`](templates/test_repo_integrity.py) | Tracked-extension, relative-link, and release-marker guard |
| [`templates/README.md`](templates/README.md) / [`templates/README.fr.md`](templates/README.fr.md) | Bilingual README templates |
| [`templates/CHANGELOG.md`](templates/CHANGELOG.md) / [`templates/CONTRIBUTING.md`](templates/CONTRIBUTING.md) | Standard project documentation templates |

## Quick Start

```bash
git clone https://github.com/Falioro/github-project-blueprint.git
cd github-project-blueprint
python tools/install.py --detected
```

Useful installer options:

```bash
python tools/install.py --list
python tools/install.py --ide antigravity --ide claude --ide codex --link
python tools/install.py --target /path/to/custom/skills --copy --json
```

## Verification

```bash
python -m compileall -q tools tests
python -W error::ResourceWarning -m unittest discover -s tests -v
```

Set `BLUEPRINT_RELEASE_CHECK=1` to also reject unresolved release markers in Markdown documentation.

## License

Released under the [MIT License](LICENSE).
