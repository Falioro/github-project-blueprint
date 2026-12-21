# tiny-hexdump

[![CI](https://github.com/Falioro/tiny-hexdump/actions/workflows/test.yml/badge.svg)](https://github.com/Falioro/tiny-hexdump/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/Falioro/tiny-hexdump)](https://github.com/Falioro/tiny-hexdump/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)

> **Langue :** [English](README.md) | Français

Bibliothèque et CLI hexdump minimalistes sans dépendance — exemple du résultat obtenu après application de `github-project-blueprint` à [`examples/before/tiny-hexdump`](../../before/tiny-hexdump).

## Résumé

| Champ | Valeur |
| :--- | :--- |
| Cible | Fichiers binaires arbitraires (lecture seule) |
| Runtime | Python 3.10+ (stdlib uniquement) |
| Licence | MIT |

## Statut

| Composant | Statut | Notes |
| :--- | :---: | :--- |
| Module principal (`tools/hexdump.py`) | ✅ | Déterministe, ferme proprement les fichiers |
| CLI (`--width`, `--offset`, `--length`, `--json`) | ✅ | Code de sortie 2 en cas d'erreur |
| Tests unitaires hors ligne | ✅ | `tests/test_hexdump.py` (fixtures synthétiques) |
| Intégrité & CI | ✅ | `tests/test_repo_integrity.py`, matrice multi-OS |

## Outils

| Outil | Rôle |
| :--- | :--- |
| `tools/hexdump.py` | Affiche une tranche de fichier en hex + ASCII ou JSON |

## Démarrage rapide

```bash
python tools/hexdump.py chemin/vers/fichier --offset 0x10 --length 32
python tools/hexdump.py chemin/vers/fichier --json
python -W error::ResourceWarning -m unittest discover -s tests -v
```

## Contribution & sécurité

Voir [CONTRIBUTING.md](CONTRIBUTING.md) et [SECURITY.md](SECURITY.md).

## Licence

Distribué sous licence [MIT](LICENSE).
