"""Unit tests for CLI interface."""
import unittest
from io import StringIO
from unittest.mock import patch
from curl_craft.cli import main


class TestCLI(unittest.TestCase):

    def test_cli_requests_output(self):
        stdout = StringIO()
        with patch("sys.stdout", stdout):
            exit_code = main(["curl https://example.com/test"])
        self.assertEqual(exit_code, 0)
        self.assertIn("requests.get", stdout.getvalue())

    def test_cli_json_target(self):
        stdout = StringIO()
        with patch("sys.stdout", stdout):
            exit_code = main([
                "-t", "json",
                'curl -X DELETE https://example.com/api/v1/items/1'
            ])
        self.assertEqual(exit_code, 0)
        out = stdout.getvalue()
        self.assertIn('"method": "DELETE"', out)
        self.assertIn('"url": "https://example.com/api/v1/items/1"', out)

    def test_cli_invalid_input(self):
        stderr = StringIO()
        with patch("sys.stderr", stderr):
            exit_code = main(["curl -X GET"])
        self.assertNotEqual(exit_code, 0)
        self.assertIn("Parse Error", stderr.getvalue())
