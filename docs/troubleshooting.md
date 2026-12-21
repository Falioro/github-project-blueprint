# Troubleshooting

Common issues encountered when installing `github-project-blueprint`, running `--doctor`,
bootstrapping GitHub with `gh`, or running the verification suite — and how to fix them.

## Windows / PowerShell

### `python` not found or opens Microsoft Store
Use the Python launcher `py -3` (or `py -3.12`) instead of `python`, or install Python 3.10+ from
<https://www.python.org/downloads/> with **"Add Python to PATH"** checked.

### `--link` fails with `OSError: [WinError 1314]`
Creating symlinks on Windows requires either **Developer Mode** enabled in Windows Settings
(*System → For developers → Developer Mode*) or an elevated terminal.
Workaround: use `--copy` (the default).

### `UnicodeEncodeError` in console output
PowerShell 5.1 defaults to a legacy code page for redirected output. Set:

```powershell
$env:PYTHONUTF8 = "1"
```

All blueprint tools already emit plain ASCII by default unless `--json` is passed.

## `tools/doctor.py` / `tools/install.py --doctor`

### Broken link false positives
Links inside fenced code blocks (```` ```...``` ````) and inline backticks (`` `[text](missing.md)` ``)
are ignored by both `doctor.py` and `templates/test_repo_integrity.py`. If a real prose link fails,
verify the relative path matches the **exact case** (Linux CI is case-sensitive even if Windows is not).

### `hygiene.changelog_format` warning
`doctor.py` accepts standard Keep a Changelog headings (`## [Unreleased]`, `## [1.2.3] - ...`) as well
as `## 1.2.3 — ...`. Add a versioned level-2 heading to silence the warning.

### `content.unverified_markers` warning or failure
Draft markers (`[to confirm]` / `[à confirmer]`) trigger a warning in normal mode and a failure with
`--release` (or `PROJECT_RELEASE_CHECK=1` in CI). Verify the claim, remove the marker, or quote it
inside backticks if you are documenting the marker syntax itself.

### `content.placeholders` warning after `--fix`
If no GitHub remote was configured when `--fix` ran, `<OWNER>` may remain. Pass `--owner` and
`--repo-name` explicitly:

```bash
python tools/install.py --doctor . --fix --owner <YOUR_USER> --repo-name <YOUR_REPO>
```

Note that `--fix` **never overwrites** existing files — remove or edit the placeholder lines manually
afterwards.

### `collab.dependabot` fails on GitHub with `dependency_file_not_found`
The template `.github/dependabot.yml` enables only `github-actions` by default. Only uncomment the
`pip` block if your repository actually has a `requirements.txt` or `pyproject.toml`.

## `tools/bootstrap_github.py`

### `gh: command not found`
Install GitHub CLI from <https://cli.github.com/> (on Windows: `winget install GitHub.cli`) and verify
with `gh --version`.

### `preflight.auth` fails
Authenticate once with:

```bash
gh auth login
gh auth status
```

### `security.private-vulnerability-reporting` or `branch.protect` returns HTTP 403 / 404
- **Private repositories on the Free plan** do not support all security/branch-protection APIs.
  Those endpoints are marked `optional` in the bootstrap plan for security features; for branch
  protection, omit `--protect` or make the repository public / upgrade the plan.
- **Wrong status check names:** `branch.protect` defaults to `ubuntu-latest / Python 3.10` ..
  `windows-latest / Python 3.13`. If you changed your workflow matrix, pass `--check "<job name>"`
  for each exact check-run name shown in GitHub Actions.

### `repository not found: pass --create or fix --repo`
`--apply` refuses to guess whether you wanted to create a new repository. Pass `--create` (with
`--public` or `--private`) to create it, or fix your `--repo OWNER/NAME` / `git remote origin`.

## CI / GitHub Actions

### Tests pass locally but fail on `ubuntu-latest`
Most common causes:
1. Case mismatch in a filename or Markdown link (Windows is case-insensitive, Linux is not).
2. Unclosed file handle flagged by `-W error::ResourceWarning`. Always use `with open(...)`.
3. Test accidentally depends on a local untracked file or environment variable.

### `git ls-files` finds a forbidden file after you added it to `.gitignore`
`.gitignore` only ignores *untracked* files. Remove it from the index (keeping it on disk):

```bash
git rm --cached path/to/file
git commit -m "chore: untrack local file"
```

If it was a **secret or credential**, rotate/revoke the secret immediately and purge it from Git
history (e.g. with `git filter-repo`).
