# Before / After Example: `tiny-hexdump`

This folder illustrates upgrading a quick one-file script into a hardened, release-ready repository using `github-project-blueprint`.

| Folder | Description | `doctor.py` Result |
| :--- | :--- | :--- |
| [`before/tiny-hexdump/`](before/tiny-hexdump/) | Single script with leaked file handle, broken doc link, no tests, no CI, no license | `7 pass, 10 warn, 4 fail` (exit `1`) |
| [`after/tiny-hexdump/`](after/tiny-hexdump/) | Dual library/CLI module, offline tests, collaboration pack, multi-OS CI, bilingual READMEs | `27 pass, 0 warn, 0 fail` (exit `0`) |

## What changed

| Area | Before | After |
| :--- | :--- | :--- |
| **Structure** | `hexdump.py` at root | `tools/hexdump.py` (library + `argparse` CLI with `--json`) |
| **Resource safety** | Unclosed `open(...)` | `with open(...)` tested with `-W error::ResourceWarning` |
| **Tests** | None | `tests/test_hexdump.py` (synthetic fixtures) + `tests/test_repo_integrity.py` |
| **Hygiene** | Missing `LICENSE`, `.gitignore`, `CHANGELOG.md`, `CONTRIBUTING.md` | All present, bilingual `README.md` / `README.fr.md` cross-linked |
| **Collaboration** | None | PR template, issue forms, `CODEOWNERS`, `dependabot.yml`, `SECURITY.md` |
| **CI** | None | `.github/workflows/test.yml` (`ubuntu-latest`, `windows-latest` × Python `3.10..3.13`) |
| **Links** | Broken `docs/usage.md` link | Every relative link resolves |

## Reproduce the check

From the repository root:

```bash
python tools/install.py --doctor examples/before/tiny-hexdump
python tools/install.py --doctor examples/after/tiny-hexdump --strict
python -W error::ResourceWarning -m unittest discover -s examples/after/tiny-hexdump/tests -v
```
