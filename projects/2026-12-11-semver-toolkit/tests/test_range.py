"""Unit tests for SemVer Range parser and matching."""
import unittest
from semver_toolkit.range import Range
from semver_toolkit.version import Version


class TestRange(unittest.TestCase):
    def test_wildcard_range(self):
        r = Range.parse("*")
        self.assertTrue(r.test("0.0.1"))
        self.assertTrue(r.test("1.2.3"))
        self.assertTrue(r.test("99.0.0"))

    def test_caret_ranges(self):
        # ^1.2.3 := >=1.2.3 <2.0.0
        r1 = Range.parse("^1.2.3")
        self.assertTrue(r1.test("1.2.3"))
        self.assertTrue(r1.test("1.2.4"))
        self.assertTrue(r1.test("1.9.0"))
        self.assertFalse(r1.test("1.2.2"))
        self.assertFalse(r1.test("2.0.0"))
        self.assertFalse(r1.test("0.9.9"))

        # ^0.2.3 := >=0.2.3 <0.3.0
        r2 = Range.parse("^0.2.3")
        self.assertTrue(r2.test("0.2.3"))
        self.assertTrue(r2.test("0.2.4"))
        self.assertFalse(r2.test("0.3.0"))
        self.assertFalse(r2.test("0.2.2"))

        # ^0.0.3 := >=0.0.3 <0.0.4
        r3 = Range.parse("^0.0.3")
        self.assertTrue(r3.test("0.0.3"))
        self.assertFalse(r3.test("0.0.4"))

    def test_tilde_ranges(self):
        # ~1.2.3 := >=1.2.3 <1.3.0
        r1 = Range.parse("~1.2.3")
        self.assertTrue(r1.test("1.2.3"))
        self.assertTrue(r1.test("1.2.9"))
        self.assertFalse(r1.test("1.3.0"))
        self.assertFalse(r1.test("1.2.2"))

        # ~1.2 := >=1.2.0 <1.3.0
        r2 = Range.parse("~1.2")
        self.assertTrue(r2.test("1.2.0"))
        self.assertTrue(r2.test("1.2.8"))
        self.assertFalse(r2.test("1.3.0"))

    def test_hyphen_ranges(self):
        r = Range.parse("1.2.3 - 2.3.4")
        self.assertTrue(r.test("1.2.3"))
        self.assertTrue(r.test("1.5.0"))
        self.assertTrue(r.test("2.3.4"))
        self.assertFalse(r.test("1.2.2"))
        self.assertFalse(r.test("2.3.5"))

    def test_or_unions(self):
        r = Range.parse("^1.0.0 || ^3.0.0")
        self.assertTrue(r.test("1.4.0"))
        self.assertFalse(r.test("2.1.0"))
        self.assertTrue(r.test("3.0.1"))
        self.assertFalse(r.test("4.0.0"))

    def test_filter(self):
        r = Range.parse(">=1.2.0 <2.0.0")
        versions = ["1.1.0", "1.2.0", "1.5.0", "2.0.0", "2.1.0"]
        matched = [str(v) for v in r.filter(versions)]
        self.assertEqual(matched, ["1.2.0", "1.5.0"])


if __name__ == "__main__":
    unittest.main()
