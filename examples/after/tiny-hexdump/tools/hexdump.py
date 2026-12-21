"""Minimal, dependency-free hexdump library and CLI.

Library::

    from tools.hexdump import dump_lines
    lines = dump_lines(b"hello", width=16)

CLI::

    python tools/hexdump.py FILE [--width 16] [--offset 0] [--length N] [--json]
"""

from __future__ import annotations

import argparse
import json
import string
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

PRINTABLE = frozenset(bytes(string.ascii_letters + string.digits + string.punctuation + " ", "ascii"))


@dataclass(frozen=True)
class Row:
    """One hexdump row."""

    offset: int
    hex: str
    ascii: str


def dump_rows(data: bytes, *, width: int = 16, base: int = 0) -> list[Row]:
    """Split ``data`` into rows of ``width`` bytes."""
    if width <= 0:
        raise ValueError("width must be > 0")
    rows: list[Row] = []
    for start in range(0, len(data), width):
        chunk = data[start:start + width]
        rows.append(Row(
            offset=base + start,
            hex=" ".join(f"{b:02x}" for b in chunk),
            ascii="".join(chr(b) if b in PRINTABLE else "." for b in chunk),
        ))
    return rows


def dump_lines(data: bytes, *, width: int = 16, base: int = 0) -> list[str]:
    """Render rows as classic ``offset  hex  |ascii|`` text lines."""
    pad = width * 3 - 1
    return [f"{r.offset:08x}  {r.hex:<{pad}}  |{r.ascii}|" for r in dump_rows(data, width=width, base=base)]


def read_slice(path: Path, offset: int = 0, length: int | None = None) -> bytes:
    """Read ``length`` bytes from ``path`` starting at ``offset`` (closes the file)."""
    if offset < 0:
        raise ValueError("offset must be >= 0")
    with open(path, "rb") as handle:
        handle.seek(offset)
        return handle.read() if length is None else handle.read(length)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hexdump.py", description="Dump a file as hex + ASCII.")
    parser.add_argument("file", type=Path)
    parser.add_argument("--width", type=int, default=16, help="Bytes per row (default: 16).")
    parser.add_argument("--offset", type=lambda s: int(s, 0), default=0, help="Start offset (e.g. 0x100).")
    parser.add_argument("--length", type=lambda s: int(s, 0), default=None, help="Number of bytes to dump.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        data = read_slice(args.file, args.offset, args.length)
        rows = dump_rows(data, width=args.width, base=args.offset)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"file": str(args.file), "rows": [asdict(r) for r in rows]}, indent=2))
    else:
        print("\n".join(dump_lines(data, width=args.width, base=args.offset)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
