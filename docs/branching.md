# Branching Strategies & Release Workflow

Pick the simplest branching model that fits your team size. Both strategies pair cleanly with
[Conventional Commits](https://www.conventionalcommits.org/), [Semantic Versioning](https://semver.org/),
and the `tools/bootstrap_github.py --protect` branch-protection preset.

## 1. Trunk-Based / Short-Lived Feature Branches (Recommended Default)

Best for solo maintainers and small teams (1–5 contributors) shipping continuously.

- `main` is **always releasable** and protected (required CI checks, no force-push, linear history).
- Create short-lived branches from `main` (1–3 days max):
  - `feat/<topic>` — new capability
  - `fix/<topic>` — bug fix
  - `docs/<topic>` — documentation only
  - `ci/<topic>` / `chore/<topic>` — workflows, tooling, maintenance
- Merge via Pull Request with **Squash and merge** (keeps `main` history one commit per PR and automatically deletes the branch when `--enable-squash-merge --delete-branch-on-merge` is set).
- Release by tagging `main`:

```bash
git switch main
git pull --ff-only
# Update CHANGELOG.md (move [Unreleased] -> [X.Y.Z] - YYYY-MM-DD)
git commit -am "chore(release): vX.Y.Z"
git tag -a vX.Y.Z -m "vX.Y.Z"
git push origin main --tags
gh release create vX.Y.Z --generate-notes
```

> **Solo maintainer tip:** Keep `--required-reviews 0` (the default of `bootstrap_github.py --protect`)
> so you can merge your own PRs once CI turns green.

## 2. Release Branches (Multi-Version Maintenance)

Use this **only** when you must maintain older major/minor lines in parallel (for example `v1.x` while building `v2.x`).

- Keep active development on `main`.
- When stabilizing a release line, create `release/vX.Y` from `main`.
- Apply bug fixes on `main` first, then backport with `git cherry-pick -x <sha>` into `release/vX.Y`.
- Tag patches directly on the release branch (`vX.Y.1`, `vX.Y.2`, ...).
- Configure branch protection for both `main` and `release/*`.

## Commit & Tag Conventions

| Prefix | Meaning | SemVer bump |
| :--- | :--- | :--- |
| `feat:` | New feature | Minor (`0.X.0`) |
| `fix:` | Bug fix | Patch (`0.0.X`) |
| `feat!:` / `BREAKING CHANGE:` | Incompatible change | Major (`X.0.0`) |
| `docs:`, `test:`, `ci:`, `chore:` | Non-runtime change | Usually none (or patch if released) |

## Quick Comparison

| Criterion | Trunk-Based | Release Branches |
| :--- | :--- | :--- |
| Complexity | Low | Medium |
| Supported versions | Latest release only | Multiple lines in parallel |
| Merge strategy | Squash merge to `main` | Squash to `main` + cherry-pick backports |
| Best fit | Tools, skills, libraries, data maps | Long-lived SDKs, enterprise/LTS apps |
