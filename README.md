# github-project-blueprint

[![CI](https://github.com/Falioro/github-project-blueprint/actions/workflows/test.yml/badge.svg)](https://github.com/Falioro/github-project-blueprint/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/Falioro/github-project-blueprint)](https://github.com/Falioro/github-project-blueprint/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)

> **Language:** English | [Français](README.fr.md)

Portable **Agent Skill** (`SKILL.md`) for initializing, structuring, hardening, auditing, and releasing GitHub repositories — with reusable collaboration templates, a cross-IDE installer (`--doctor`), an optional dry-run-first `gh` bootstrapper, a before/after example, and operational guides (Python 3.10+ stdlib only).

## Summary

| Field | Value |
| :--- | :--- |
| Format | Open Agent Skills (`SKILL.md` with YAML frontmatter) |
| Installer & Doctor | `tools/install.py` & `tools/doctor.py` (stdlib only, `--json` & `--help`) |
| GitHub Bootstrap | `tools/bootstrap_github.py` (optional `gh` CLI wrapper, dry-run by default) |
| Templates | `templates/` (CI, integrity test, PR/issue forms, `CODEOWNERS`, Dependabot, `SECURITY.md`, bilingual READMEs, `LICENSE`, `gitignore`) |
| Guides & Example | `docs/branching.md`, `docs/troubleshooting.md`, `examples/` |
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
| `tools/install.py` | ✅ | Multi-IDE copy/symlink installer + `--doctor`, `--json`, `--dry-run`, `--list` |
| `tools/doctor.py` | ✅ | Audits existing repos and safely scaffolds missing files with `--fix` |
| `tools/fleet.py` | ✅ | Multi-repo fleet auditor & profile README progress dashboard generator (`--json`, `--inject`) |
| `tools/bootstrap_github.py` | ✅ | Optional `gh` setup (settings, topics, labels, security, branch protection), dry-run first |
| Collaboration template pack | ✅ | PR template, issue forms, `CODEOWNERS`, `dependabot.yml`, `SECURITY.md`, `LICENSE`, `gitignore` |
| Before/after example | ✅ | `examples/` (`tiny-hexdump`: `7/10/4` → `27/0/0`) |
| Guides | ✅ | `docs/branching.md` & `docs/troubleshooting.md` |
| Offline unit tests | ✅ | `tests/test_install.py`, `tests/test_doctor.py`, `tests/test_fleet.py`, `tests/test_bootstrap_github.py`, `tests/test_repo_integrity.py` |
| Multi-OS CI | ✅ | `ubuntu-latest` & `windows-latest` × Python `3.10..3.13` |

## Tools, Templates & Docs

| Path | Purpose |
| :--- | :--- |
| [`SKILL.md`](SKILL.md) | Core Agent Skill instructions |
| [`tools/install.py`](tools/install.py) | Multi-IDE installer (also exposes `--doctor PATH`) |
| [`tools/doctor.py`](tools/doctor.py) | Repository health checker with non-destructive `--fix` |
| [`tools/fleet.py`](tools/fleet.py) | Multi-repository fleet auditor & Markdown dashboard injector (`--json`) |
| [`tools/bootstrap_github.py`](tools/bootstrap_github.py) | Optional GitHub-side setup via `gh` (dry-run by default) |
| [`templates/.github/workflows/test.yml`](templates/.github/workflows/test.yml) | Multi-OS GitHub Actions workflow template |
| [`templates/test_repo_integrity.py`](templates/test_repo_integrity.py) | Tracked-extension, relative-link, and release-marker guard |
| [`templates/.github/PULL_REQUEST_TEMPLATE.md`](templates/.github/PULL_REQUEST_TEMPLATE.md) | PR template with verification & hygiene checklist |
| [`templates/.github/ISSUE_TEMPLATE/`](templates/.github/ISSUE_TEMPLATE/) | YAML bug/feature issue forms + `config.yml` |
| [`templates/.github/CODEOWNERS`](templates/.github/CODEOWNERS) | Automatic PR reviewer assignment |
| [`templates/.github/dependabot.yml`](templates/.github/dependabot.yml) | Weekly `github-actions` updates (optional `pip` block) |
| [`templates/SECURITY.md`](templates/SECURITY.md) | Private vulnerability reporting policy |
| [`examples/`](examples/README.md) | Complete before/after walkthrough (`tiny-hexdump`) |
| [`docs/branching.md`](docs/branching.md) | Trunk-based vs release-branch workflows |
| [`docs/troubleshooting.md`](docs/troubleshooting.md) | Common Windows, doctor, `gh`, and CI fixes |

## Quick Start

```bash
git clone https://github.com/Falioro/github-project-blueprint.git
cd github-project-blueprint
python tools/install.py --detected
```

Audit an existing repository (and preview missing files before creating them):

```bash
python tools/install.py --doctor /path/to/repo
python tools/install.py --doctor /path/to/repo --fix --dry-run
```

Preview optional GitHub-side configuration with `gh` (nothing runs without `--apply`):

```bash
python tools/bootstrap_github.py --repo OWNER/REPO --topic python --protect
```

## Verification

```bash
python -m compileall -q tools tests
python -W error::ResourceWarning -m unittest discover -s tests -v
```

Set `BLUEPRINT_RELEASE_CHECK=1` to also reject unresolved release markers in Markdown documentation.

## Contributing & Security

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).

## License

Released under the [MIT License](LICENSE).
