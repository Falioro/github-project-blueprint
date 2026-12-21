---
name: github-project-blueprint
description: >-
  Use this skill when initializing, structuring, hardening, auditing, or releasing a
  GitHub repository (Python or general technical/RE project) with clean architecture,
  collaboration templates (PR, issues, CODEOWNERS, Dependabot, SECURITY.md),
  offline/online test separation, multi-OS CI, bilingual README tables, cross-repo
  ecosystem links, optional gh bootstrap, and GitHub Releases.
---

# GitHub Project Blueprint

Follow this end-to-end procedure when building or upgrading a GitHub repository.

## 1. Hygiene, Collaboration & Scaffolding (Day 1)
1. Create `README.md` (EN), `README.fr.md` (FR), `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`, `LICENSE`, `LEGAL.md` (when applicable), and `.gitignore`.
2. Add the collaboration pack from `templates/.github/`:
   - `PULL_REQUEST_TEMPLATE.md`
   - `ISSUE_TEMPLATE/{bug_report.yml,feature_request.yml,config.yml}`
   - `CODEOWNERS`
   - `dependabot.yml` (keep `pip` commented unless a Python manifest exists)
3. To audit or upgrade an **existing** repository (never overwrites existing files):
   - `python tools/install.py --doctor /path/to/repo` (or `python tools/doctor.py /path/to/repo`)
   - `python tools/install.py --doctor /path/to/repo --fix --dry-run` then remove `--dry-run` with `--owner <OWNER> --repo-name <REPO>`.
4. Enforce zero secrets, credentials, or copyrighted/proprietary binaries in Git via `tests/test_repo_integrity.py` checking:
   - `git ls-files` against forbidden extensions;
   - all relative Markdown links across root docs and `docs/**/*.md`;
   - optional release guard (`<PROJECT>_RELEASE_CHECK=1`) rejecting unresolved `[à confirmer]` / `[to confirm]` markers outside code spans.

## 2. Autonomous Code & Dual Interface
1. Prefer Python 3.10+ standard library only unless an external dependency is strictly justified.
2. Expose every tool both as an importable library module and as an `argparse` CLI supporting `--json` and `--help`.
3. Separate deterministic offline logic from local/live data dependencies.

## 3. Layered Verification
1. Offline unit tests (`unittest`) with synthetic fixtures — must pass 100% in CI with zero local assets.
2. Optional real-artifact tests guarded by `@unittest.skipUnless(os.environ.get(...))`.
3. Strict validation command before every push:
   - `python -m compileall -q tools tests`
   - `python -W error::ResourceWarning -m unittest discover -s tests -v`
   - Domain invariant validator (`tools/validate.py --strict`) when present.

## 4. CI/CD, GitHub Bootstrap, Documentation & Release
1. Configure `.github/workflows/test.yml` on `ubuntu-latest` + `windows-latest` × Python `3.10..3.13`, running `compileall` and `unittest` with `RELEASE_CHECK=1` once all docs are verified.
2. Structure `README.md` / `README.fr.md` with badges (CI, Release, License, Python), target summary table, systems status table (`✅` / `🟡` / `❌`), tools table, and 3-command Quick Start.
3. For related repositories, add a top cross-navigation banner (`> **Ecosystem:** ...`).
4. Optionally configure GitHub settings, topics, labels, security alerts, and branch protection via `tools/bootstrap_github.py` (always **dry-run first**, then `--apply`).
5. Follow `docs/branching.md` (trunk-based short-lived branches by default, release branches only for parallel LTS lines) and consult `docs/troubleshooting.md` for common Windows/CI/`gh` issues.
6. Use conventional commits (`feat(vX.Y.Z): ...`, `docs: ...`, `fix: ...`), update `CHANGELOG.md`, create an annotated tag (`git tag -a vX.Y.Z`), push with `--tags`, publish a GitHub Release (`gh release create`), and verify all CI jobs pass (`gh run watch`).
