"""Unit tests for CLI commands."""
import io
import json
import sys
import unittest
from semver_toolkit.cli import main


class TestCli(unittest.TestCase):
    def _run_cli(self, args):
        stdout = io.StringIO()
        stderr = io.StringIO()
        old_out, old_err = sys.stdout, sys.stderr
        try:
            sys.stdout, sys.stderr = stdout, stderr
            code = main(args)
        finally:
            sys.stdout, sys.stderr = old_out, old_err
        return code, stdout.getvalue(), stderr.getvalue()

    def test_parse_json(self):
        code, out, _ = self._run_cli(["parse", "1.2.3-beta.1+exp", "--json"])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["major"], 1)
        self.assertEqual(data["minor"], 2)
        self.assertEqual(data["patch"], 3)
        self.assertEqual(data["prerelease"], "beta.1")
        self.assertEqual(data["build"], "exp")

    def test_compare(self):
        code, out, _ = self._run_cli(["compare", "1.0.0", "2.0.0"])
        self.assertEqual(code, 0)
        self.assertIn("1.0.0 < 2.0.0", out)

    def test_diff(self):
        code, out, _ = self._run_cli(["diff", "1.2.0", "2.0.0"])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "major")

    def test_bump(self):
        code, out, _ = self._run_cli(["bump", "1.2.3", "minor"])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "1.3.0")

    def test_satisfies(self):
        code_match, out1, _ = self._run_cli(["satisfies", "1.2.5", "^1.2.0"])
        self.assertEqual(code_match, 0)
        self.assertEqual(out1.strip(), "true")

        code_nomatch, out2, _ = self._run_cli(["satisfies", "2.0.0", "^1.2.0"])
        self.assertEqual(code_nomatch, 1)
        self.assertEqual(out2.strip(), "false")

    def test_sort(self):
        code, out, _ = self._run_cli(["sort", "2.0.0", "1.0.0", "1.5.0"])
        self.assertEqual(code, 0)
        lines = out.strip().splitlines()
        self.assertEqual(lines, ["1.0.0", "1.5.0", "2.0.0"])

    def test_filter(self):
        code, out, _ = self._run_cli(["filter", "^1.0.0", "0.9.0", "1.2.0", "2.0.0", "1.0.1", "--sort"])
        self.assertEqual(code, 0)
        lines = out.strip().splitlines()
        self.assertEqual(lines, ["1.0.1", "1.2.0"])


if __name__ == "__main__":
    unittest.main()
