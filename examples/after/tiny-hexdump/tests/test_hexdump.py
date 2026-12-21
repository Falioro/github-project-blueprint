"""Offline unit tests for tools/hexdump.py (synthetic fixtures only)."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools import hexdump  # noqa: E402


class TestHexdump(unittest.TestCase):
    def test_rows_split_and_ascii(self) -> None:
        rows = hexdump.dump_rows(b"Hi\x00\xff" * 5, width=8)
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0].offset, 0)
        self.assertEqual(rows[1].offset, 8)
        self.assertEqual(rows[0].hex, "48 69 00 ff 48 69 00 ff")
        self.assertEqual(rows[0].ascii, "Hi..Hi..")

    def test_lines_are_padded(self) -> None:
        lines = hexdump.dump_lines(b"abc", width=4, base=0x10)
        self.assertEqual(lines, ["00000010  61 62 63     |abc|"])

    def test_invalid_width(self) -> None:
        with self.assertRaises(ValueError):
            hexdump.dump_rows(b"x", width=0)

    def test_cli_json_with_offset_and_length(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "sample.dat"
            sample.write_bytes(bytes(range(32)))
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = hexdump.main([str(sample), "--offset", "0x10", "--length", "4", "--json"])
            self.assertEqual(code, 0)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["rows"], [{"offset": 16, "hex": "10 11 12 13", "ascii": "...."}])

    def test_cli_missing_file_returns_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(hexdump.main([str(Path(tmp) / "missing.dat")]), 2)


if __name__ == "__main__":
    unittest.main()
