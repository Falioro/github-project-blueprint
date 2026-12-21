# Contributing

Thank you for contributing to `github-project-blueprint`!

## Guidelines

1. Keep `tools/install.py` Python 3.10+ standard library only.
2. Keep `SKILL.md` concise and compatible with the open Agent Skills format (YAML frontmatter `name` + `description`).
3. Ensure all tests run offline with zero local assets:
   ```bash
   python -m compileall -q tools tests
   python -W error::ResourceWarning -m unittest discover -s tests -v
   ```
4. Use [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `test:`, `chore:`).
