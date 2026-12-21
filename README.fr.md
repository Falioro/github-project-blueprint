# github-project-blueprint

[![CI](https://github.com/Falioro/github-project-blueprint/actions/workflows/test.yml/badge.svg)](https://github.com/Falioro/github-project-blueprint/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/Falioro/github-project-blueprint)](https://github.com/Falioro/github-project-blueprint/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)

> **Langue :** [English](README.md) | Français

**Agent Skill** portable (`SKILL.md`) pour initialiser, structurer, sécuriser et publier des dépôts GitHub — accompagné de templates réutilisables et d'un installateur multi-IDE (stdlib Python uniquement).

## Résumé

| Champ | Valeur |
| :--- | :--- |
| Format | Open Agent Skills (`SKILL.md` avec frontmatter YAML) |
| Installateur | `tools/install.py` (stdlib Python 3.10+, `--json` & `--help`) |
| Templates | `templates/` (workflow CI, test d'intégrité, README bilingues, docs) |
| Licence | MIT |

## Compatibilité IDE / Agents

| IDE / Agent | Preset | Dossier par défaut | Statut |
| :--- | :--- | :--- | :---: |
| **Antigravity** | `--ide antigravity` | `~/.gemini/config/skills/github-project-blueprint` | ✅ |
| **Claude Code** | `--ide claude` | `~/.claude/skills/github-project-blueprint` | ✅ |
| **OpenAI Codex** | `--ide codex` | `~/.codex/skills/github-project-blueprint` | ✅ |
| **Partagé `.agents`** | `--ide agents` | `~/.agents/skills/github-project-blueprint` | ✅ |
| **Hermes / DeepSeek** | `--ide hermes` / `--target <dir>` | `~/.hermes/skills/github-project-blueprint` ou chemin personnalisé | ✅ |

> **Astuce :** Pour un dossier local au projet ou un dossier DeepSeek/Hermes personnalisé (par exemple `.skills/` ou un pack de plugin), utilise `--target <chemin>`.

## Statut des composants

| Composant | Statut | Notes |
| :--- | :---: | :--- |
| `SKILL.md` | ✅ | Définition originale du skill |
| `tools/install.py` | ✅ | Installateur multi-IDE copie/symlink avec `--json`, `--dry-run`, `--list` |
| `templates/` | ✅ | Workflow CI, `test_repo_integrity.py`, README bilingues, CHANGELOG, CONTRIBUTING |
| Tests unitaires hors ligne | ✅ | `tests/test_install.py` & `tests/test_repo_integrity.py` |
| CI multi-OS | ✅ | `ubuntu-latest` & `windows-latest` × Python `3.10..3.13` |

## Outils & Templates

| Chemin | Rôle |
| :--- | :--- |
| [`SKILL.md`](SKILL.md) | Instructions principales du skill |
| [`tools/install.py`](tools/install.py) | Module importable et CLI d'installation multi-IDE |
| [`templates/.github/workflows/test.yml`](templates/.github/workflows/test.yml) | Template de workflow GitHub Actions multi-OS |
| [`templates/test_repo_integrity.py`](templates/test_repo_integrity.py) | Garde-fou extensions interdites, liens relatifs et marqueurs de release |
| [`templates/README.md`](templates/README.md) / [`templates/README.fr.md`](templates/README.fr.md) | Templates de README bilingues |
| [`templates/CHANGELOG.md`](templates/CHANGELOG.md) / [`templates/CONTRIBUTING.md`](templates/CONTRIBUTING.md) | Templates de documentation standard |

## Démarrage rapide

```bash
git clone https://github.com/Falioro/github-project-blueprint.git
cd github-project-blueprint
python tools/install.py --detected
```

Options utiles :

```bash
python tools/install.py --list
python tools/install.py --ide antigravity --ide claude --ide codex --link
python tools/install.py --target /chemin/vers/skills --copy --json
```

## Vérification

```bash
python -m compileall -q tools tests
python -W error::ResourceWarning -m unittest discover -s tests -v
```

Définis `BLUEPRINT_RELEASE_CHECK=1` pour rejeter aussi les marqueurs non vérifiés dans la documentation Markdown.

## Licence

Distribué sous licence [MIT](LICENSE).
