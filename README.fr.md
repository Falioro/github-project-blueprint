# github-project-blueprint

[![CI](https://github.com/Falioro/github-project-blueprint/actions/workflows/test.yml/badge.svg)](https://github.com/Falioro/github-project-blueprint/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/Falioro/github-project-blueprint)](https://github.com/Falioro/github-project-blueprint/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)

> **Langue :** [English](README.md) | Français

**Agent Skill** portable (`SKILL.md`) pour initialiser, structurer, sécuriser, auditer et publier des dépôts GitHub — accompagné d'un pack collaboration, d'un installateur multi-IDE (`--doctor`), d'un bootstrap `gh` en dry-run par défaut, d'un exemple avant/après et de guides opérationnels (stdlib Python 3.10+ uniquement).

## Résumé

| Champ | Valeur |
| :--- | :--- |
| Format | Open Agent Skills (`SKILL.md` avec frontmatter YAML) |
| Installateur & Doctor | `tools/install.py` & `tools/doctor.py` (stdlib uniquement, `--json` & `--help`) |
| Bootstrap GitHub | `tools/bootstrap_github.py` (wrapper `gh` optionnel, dry-run par défaut) |
| Templates | `templates/` (CI, test d'intégrité, PR/issues, `CODEOWNERS`, Dependabot, `SECURITY.md`, README bilingues, `LICENSE`, `gitignore`) |
| Guides & Exemple | `docs/branching.md`, `docs/troubleshooting.md`, `examples/` |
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
| `tools/install.py` | ✅ | Installateur multi-IDE copie/symlink + `--doctor`, `--json`, `--dry-run`, `--list` |
| `tools/doctor.py` | ✅ | Audit de dépôt existant et création sans écrasement via `--fix` |
| `tools/fleet.py` | ✅ | Audit multi-dépôts (`fleet`) et génération/injection de tableau de bord profil README (`--json`, `--inject`) |
| `tools/bootstrap_github.py` | ✅ | Configuration `gh` optionnelle (réglages, topics, labels, sécurité, protection), dry-run d'abord |
| Pack collaboration | ✅ | Template PR, formulaires d'issues, `CODEOWNERS`, `dependabot.yml`, `SECURITY.md`, `LICENSE`, `gitignore` |
| Exemple avant/après | ✅ | `examples/` (`tiny-hexdump` : `7/10/4` → `27/0/0`) |
| Guides | ✅ | `docs/branching.md` & `docs/troubleshooting.md` |
| Tests unitaires hors ligne | ✅ | `tests/test_install.py`, `tests/test_doctor.py`, `tests/test_fleet.py`, `tests/test_bootstrap_github.py`, `tests/test_repo_integrity.py` |
| CI multi-OS | ✅ | `ubuntu-latest` & `windows-latest` × Python `3.10..3.13` |

## Outils, Templates & Docs

| Chemin | Rôle |
| :--- | :--- |
| [`SKILL.md`](SKILL.md) | Instructions principales du skill |
| [`tools/install.py`](tools/install.py) | Installateur multi-IDE (expose aussi `--doctor PATH`) |
| [`tools/doctor.py`](tools/doctor.py) | Diagnostic de dépôt existant avec `--fix` non destructif |
| [`tools/fleet.py`](tools/fleet.py) | Audit multi-dépôts et générateur/injecteur de tableau de bord Markdown (`--json`) |
| [`tools/bootstrap_github.py`](tools/bootstrap_github.py) | Configuration GitHub optionnelle via `gh` (dry-run par défaut) |
| [`templates/.github/workflows/test.yml`](templates/.github/workflows/test.yml) | Template de workflow GitHub Actions multi-OS |
| [`templates/test_repo_integrity.py`](templates/test_repo_integrity.py) | Garde-fou extensions interdites, liens relatifs et marqueurs de release |
| [`templates/.github/PULL_REQUEST_TEMPLATE.md`](templates/.github/PULL_REQUEST_TEMPLATE.md) | Template PR avec checklist de vérification et hygiène |
| [`templates/.github/ISSUE_TEMPLATE/`](templates/.github/ISSUE_TEMPLATE/) | Formulaires YAML bug/feature + `config.yml` |
| [`templates/.github/CODEOWNERS`](templates/.github/CODEOWNERS) | Assignation automatique des relecteurs PR |
| [`templates/.github/dependabot.yml`](templates/.github/dependabot.yml) | Mises à jour hebdomadaires `github-actions` (bloc `pip` optionnel) |
| [`templates/SECURITY.md`](templates/SECURITY.md) | Politique de signalement privé des vulnérabilités |
| [`examples/`](examples/README.md) | Exemple complet avant/après (`tiny-hexdump`) |
| [`docs/branching.md`](docs/branching.md) | Stratégies de branches trunk-based vs release |
| [`docs/troubleshooting.md`](docs/troubleshooting.md) | Dépannage Windows, doctor, `gh` et CI |

## Démarrage rapide

```bash
git clone https://github.com/Falioro/github-project-blueprint.git
cd github-project-blueprint
python tools/install.py --detected
```

Auditer un dépôt existant (et prévisualiser les fichiers manquants) :

```bash
python tools/install.py --doctor /chemin/vers/depot
python tools/install.py --doctor /chemin/vers/depot --fix --dry-run
```

Prévisualiser la configuration GitHub optionnelle via `gh` (rien n'est exécuté sans `--apply`) :

```bash
python tools/bootstrap_github.py --repo OWNER/REPO --topic python --protect
```

## Vérification

```bash
python -m compileall -q tools tests
python -W error::ResourceWarning -m unittest discover -s tests -v
```

Définis `BLUEPRINT_RELEASE_CHECK=1` pour rejeter aussi les marqueurs non vérifiés dans la documentation Markdown.

## Contribution & sécurité

Voir [CONTRIBUTING.md](CONTRIBUTING.md) et [SECURITY.md](SECURITY.md).

## Licence

Distribué sous licence [MIT](LICENSE).
