# Contributing

Thank you for contributing!

## Development Workflow

1. Fork or branch from `main`.
2. Keep changes minimal, deterministic, and offline-testable.
3. Run the strict verification suite before pushing:
   ```bash
   python -m compileall -q tools tests
   python -W error::ResourceWarning -m unittest discover -s tests -v
   ```
4. Use [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `test:`, `chore:`).
