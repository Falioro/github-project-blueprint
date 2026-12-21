# tiny-hexdump

[![CI](https://github.com/Falioro/tiny-hexdump/actions/workflows/test.yml/badge.svg)](https://github.com/Falioro/tiny-hexdump/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/Falioro/tiny-hexdump)](https://github.com/Falioro/tiny-hexdump/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)

> **Language:** English | [Français](README.fr.md)

Minimal, dependency-free hexdump library and CLI — example output of applying `github-project-blueprint` to [`examples/before/tiny-hexdump`](../../before/tiny-hexdump).

## Summary

| Field | Value |
| :--- | :--- |
| Target | Arbitrary binary files (read-only slices) |
| Runtime | Python 3.10+ (stdlib only) |
| License | MIT |

## Status

| Component | Status | Notes |
| :--- | :---: | :--- |
| Core module (`tools/hexdump.py`) | ✅ | Deterministic, closes file handles cleanly |
| CLI (`--width`, `--offset`, `--length`, `--json`) | ✅ | Exit code 2 on invalid input |
| Offline unit tests | ✅ | `tests/test_hexdump.py` (synthetic fixtures) |
| Repo integrity & CI | ✅ | `tests/test_repo_integrity.py`, multi-OS matrix |

## Tools

| Tool | Purpose |
| :--- | :--- |
| `tools/hexdump.py` | Dump a file slice as classic hex + ASCII or JSON |

## Quick Start

```bash
python tools/hexdump.py path/to/file --offset 0x10 --length 32
python tools/hexdump.py path/to/file --json
python -W error::ResourceWarning -m unittest discover -s tests -v
```

## Contributing & Security

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).

## License

Released under the [MIT License](LICENSE).
