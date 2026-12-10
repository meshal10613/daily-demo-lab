"""Unit tests for Version parsing, comparison, bump, and diff."""
import unittest
from semver_toolkit.version import Version, VersionDiff


class TestVersion(unittest.TestCase):
    def test_parse_valid(self):
        v = Version.parse("1.2.3")
        self.assertEqual((v.major, v.minor, v.patch), (1, 2, 3))
        self.assertIsNone(v.prerelease)
        self.assertIsNone(v.build)

        v2 = Version.parse("v2.10.4-rc.1+sha.abc1234")
        self.assertEqual((v2.major, v2.minor, v2.patch), (2, 10, 4))
        self.assertEqual(v2.prerelease, "rc.1")
        self.assertEqual(v2.build, "sha.abc1234")
        self.assertTrue(v2.is_prerelease)

    def test_parse_invalid(self):
        invalids = ["1", "1.2", "1.2.3.4", "01.2.3", "1.02.3", "1.2.03", "1.2.3-", "1.2.3+", "foo"]
        for s in invalids:
            with self.subTest(s=s):
                with self.assertRaises(ValueError):
                    Version.parse(s)

    def test_precedence_specification(self):
        # 1.0.0-alpha < 1.0.0-alpha.1 < 1.0.0-alpha.beta < 1.0.0-beta < 1.0.0-beta.2 < 1.0.0-beta.11 < 1.0.0-rc.1 < 1.0.0
        chain = [
            "1.0.0-alpha",
            "1.0.0-alpha.1",
            "1.0.0-alpha.beta",
            "1.0.0-beta",
            "1.0.0-beta.2",
            "1.0.0-beta.11",
            "1.0.0-rc.1",
            "1.0.0",
            "2.0.0",
        ]
        parsed = [Version.parse(x) for x in chain]
        for i in range(len(parsed) - 1):
            self.assertLess(parsed[i], parsed[i + 1])
            self.assertGreater(parsed[i + 1], parsed[i])
            self.assertNotEqual(parsed[i], parsed[i + 1])

    def test_build_metadata_ignored_in_comparison(self):
        v1 = Version.parse("1.2.3+build.1")
        v2 = Version.parse("1.2.3+build.2")
        self.assertEqual(v1, v2)
        self.assertFalse(v1 < v2)
        self.assertFalse(v1 > v2)

    def test_bump_major(self):
        v = Version.parse("1.2.3-alpha.1").bump("major")
        self.assertEqual(str(v), "2.0.0")

    def test_bump_minor(self):
        v = Version.parse("1.2.3").bump("minor")
        self.assertEqual(str(v), "1.3.0")

    def test_bump_patch(self):
        v = Version.parse("1.2.3").bump("patch")
        self.assertEqual(str(v), "1.2.4")

    def test_bump_prerelease(self):
        v = Version.parse("1.2.3").bump("prerelease", pre_id="beta")
        self.assertEqual(str(v), "1.2.4-beta.0")

        v2 = v.bump("prerelease", pre_id="beta")
        self.assertEqual(str(v2), "1.2.4-beta.1")

        v3 = v2.bump("release")
        self.assertEqual(str(v3), "1.2.4")

    def test_diff(self):
        v = Version.parse("1.2.3")
        self.assertEqual(v.diff(Version.parse("2.0.0")), VersionDiff.MAJOR)
        self.assertEqual(v.diff(Version.parse("1.4.0")), VersionDiff.MINOR)
        self.assertEqual(v.diff(Version.parse("1.2.5")), VersionDiff.PATCH)
        self.assertEqual(v.diff(Version.parse("1.2.3-rc.1")), VersionDiff.PRERELEASE)
        self.assertEqual(v.diff(Version.parse("1.2.3+build.99")), VersionDiff.BUILD)
        self.assertEqual(v.diff(Version.parse("1.2.3")), VersionDiff.EQUAL)


if __name__ == "__main__":
    unittest.main()
