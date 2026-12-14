"""Unit tests for CLI runner and formatter."""
import io
import json
import sys
import tempfile
import unittest
from har_analyzer.cli import main
from har_analyzer.formatter import format_bytes, format_ms, format_waterfall
from har_analyzer.parser import parse_entry


SAMPLE_HAR = {
    "log": {
        "version": "1.2",
        "creator": {"name": "DevTools", "version": "1.0"},
        "entries": [
            {
                "startedDateTime": "2026-12-15T10:00:00.000Z",
                "time": 120.0,
                "request": {"method": "GET", "url": "https://cdn.example.com/app.js"},
                "response": {
                    "status": 200,
                    "statusText": "OK",
                    "bodySize": 2048,
                    "headersSize": 100,
                    "content": {"size": 5000, "mimeType": "application/javascript"},
                },
            },
            {
                "startedDateTime": "2026-12-15T10:00:00.050Z",
                "time": 250.0,
                "request": {"method": "GET", "url": "https://api.example.com/user"},
                "response": {
                    "status": 401,
                    "statusText": "Unauthorized",
                    "bodySize": 120,
                    "headersSize": 80,
                    "content": {"size": 120, "mimeType": "application/json"},
                },
            },
        ],
    }
}


class TestCliAndFormatter(unittest.TestCase):
    def test_format_helpers(self):
        self.assertEqual(format_bytes(500), "500 B")
        self.assertEqual(format_bytes(1024), "1.00 KB")
        self.assertEqual(format_bytes(1048576 * 2), "2.00 MB")
        self.assertEqual(format_ms(45.67), "45.7 ms")
        self.assertEqual(format_ms(1500), "1.50 s")

    def test_format_waterfall(self):
        e1 = parse_entry(SAMPLE_HAR["log"]["entries"][0])
        e2 = parse_entry(SAMPLE_HAR["log"]["entries"][1])
        chart = format_waterfall([e1, e2], limit=5, width=20)
        self.assertIn("WATERFALL TIMELINE", chart)
        self.assertIn("app.js", chart)
        self.assertIn("user", chart)

    def test_cli_json_output(self):
        with tempfile.NamedTemporaryFile("w", suffix=".har", delete=False) as tf:
            json.dump(SAMPLE_HAR, tf)
            har_path = tf.name

        captured_stdout = io.StringIO()
        original_stdout = sys.stdout
        sys.stdout = captured_stdout
        try:
            exit_code = main([har_path, "--json"])
        finally:
            sys.stdout = original_stdout

        self.assertEqual(exit_code, 0)
        parsed = json.loads(captured_stdout.getvalue())
        self.assertEqual(parsed["summary"]["total_requests"], 2)
        self.assertIn("mime_stats", parsed)
        self.assertIn("top_domains", parsed)

    def test_cli_options(self):
        with tempfile.NamedTemporaryFile("w", suffix=".har", delete=False) as tf:
            json.dump(SAMPLE_HAR, tf)
            har_path = tf.name

        captured_stdout = io.StringIO()
        original_stdout = sys.stdout
        sys.stdout = captured_stdout
        try:
            code = main([har_path, "--slow", "1", "--domains", "--waterfall", "2"])
        finally:
            sys.stdout = original_stdout

        self.assertEqual(code, 0)
        out = captured_stdout.getvalue()
        self.assertIn("TOP 1 SLOWEST REQUESTS", out)
        self.assertIn("TOP DOMAINS", out)
        self.assertIn("WATERFALL TIMELINE", out)

    def test_cli_filter_status(self):
        with tempfile.NamedTemporaryFile("w", suffix=".har", delete=False) as tf:
            json.dump(SAMPLE_HAR, tf)
            har_path = tf.name

        captured_stdout = io.StringIO()
        original_stdout = sys.stdout
        sys.stdout = captured_stdout
        try:
            code = main([har_path, "--filter-status", "4xx", "--json"])
        finally:
            sys.stdout = original_stdout

        self.assertEqual(code, 0)
        data = json.loads(captured_stdout.getvalue())
        self.assertEqual(data["summary"]["total_requests"], 1)
        self.assertEqual(data["slowest_requests"][0]["status"], 401)

    def test_cli_invalid_file(self):
        captured_stderr = io.StringIO()
        original_stderr = sys.stderr
        sys.stderr = captured_stderr
        try:
            code = main(["non_existent_file_xyz.har"])
        finally:
            sys.stderr = original_stderr
        self.assertEqual(code, 1)
        self.assertIn("Error reading file", captured_stderr.getvalue())
