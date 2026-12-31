"""Tests for HexLens core functions."""

import unittest
from hex_lens.core import (
    calculate_entropy,
    analyze_binary,
    format_hexdump,
    extract_strings,
    search_pattern,
    binary_diff
)
from hex_lens.signatures import detect_signatures


class TestHexLensCore(unittest.TestCase):

    def test_entropy_zero(self):
        self.assertEqual(calculate_entropy(b""), 0.0)
        self.assertEqual(calculate_entropy(b"AAAAAA"), 0.0)

    def test_entropy_uniform(self):
        # 256 unique bytes, each appearing exactly once -> 8.0 bits/byte
        full_byte_set = bytes(range(256))
        self.assertAlmostEqual(calculate_entropy(full_byte_set), 8.0, places=3)

    def test_format_hexdump(self):
        payload = b"Hello, World!\x00\x01\x02"
        dump = format_hexdump(payload, offset=0, width=16)
        self.assertIn("48 65 6C 6C 6F 2C 20 57", dump)
        self.assertIn("|Hello, World!...|", dump)
        self.assertTrue(dump.startswith("00000000"))

    def test_extract_strings(self):
        payload = b"\x00\x01\x02SecretPassword\x00\xffShort\x01Data"
        extracted = extract_strings(payload, min_len=5)
        values = [s["value"] for s in extracted]
        self.assertIn("SecretPassword", values)
        self.assertIn("Short", values)
        self.assertNotIn("Data", values)  # Data is 4 chars, min_len=5

    def test_search_pattern(self):
        payload = b"abc123XYZ123abc"
        matches = search_pattern(payload, b"123")
        self.assertEqual(len(matches), 2)
        self.assertEqual(matches[0]["offset"], 3)
        self.assertEqual(matches[1]["offset"], 9)

    def test_binary_diff(self):
        d1 = b"ABCDEF"
        d2 = b"ABXDEF"
        res = binary_diff(d1, d2)
        self.assertFalse(res["identical"])
        self.assertEqual(res["total_mismatches"], 1)
        self.assertEqual(res["differences"][0]["offset"], 2)
        self.assertEqual(res["differences"][0]["char1"], "C")
        self.assertEqual(res["differences"][0]["char2"], "X")

    def test_signatures(self):
        png_header = b"\x89PNG\r\n\x1a\nAdditionalDataHere"
        sigs = detect_signatures(png_header)
        self.assertEqual(len(sigs), 1)
        self.assertEqual(sigs[0]["name"], "PNG Image")

        sqlite_header = b"SQLite format 3\x00" + (b"\x00" * 100)
        sigs = detect_signatures(sqlite_header)
        self.assertEqual(sigs[0]["name"], "SQLite 3 Database")

    def test_analyze_binary(self):
        payload = b"%PDF-1.4\n" + (b"\x00" * 50) + b"Hello"
        stats = analyze_binary(payload)
        self.assertEqual(stats["size_bytes"], len(payload))
        self.assertGreater(stats["null_bytes"], 0)
        self.assertTrue(len(stats["signatures"]) >= 1)
        self.assertEqual(stats["signatures"][0]["name"], "PDF Document")


if __name__ == "__main__":
    unittest.main()
