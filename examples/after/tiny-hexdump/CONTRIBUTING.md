# Contributing

Thank you for contributing!

## Development Workflow

1. Open or pick an issue (bug report / feature request templates are provided).
2. Branch from `main` using a short-lived topic branch: `feat/<topic>`, `fix/<topic>`, `docs/<topic>`.
3. Keep changes minimal, deterministic, and offline-testable.
4. Run the strict verification suite before pushing:
   ```bash
   python -m compileall -q tools tests
   python -W error::ResourceWarning -m unittest discover -s tests -v
   ```
5. Use [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `test:`, `ci:`, `chore:`).
6. Open a pull request — the PR template checklist must be completed, and all CI jobs must pass before merging (squash merge recommended).

## Reviews

Code owners listed in `.github/CODEOWNERS` are requested automatically.

## Security

Never report vulnerabilities in public issues — follow `SECURITY.md`.
