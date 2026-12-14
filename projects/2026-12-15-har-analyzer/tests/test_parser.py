"""Unit tests for HAR parser."""
import json
import unittest
from har_analyzer.parser import categorize_mime, parse_entry, parse_har


class TestHarParser(unittest.TestCase):
    def test_categorize_mime(self):
        self.assertEqual(categorize_mime("text/html; charset=utf-8"), "html")
        self.assertEqual(categorize_mime("application/javascript"), "js")
        self.assertEqual(categorize_mime("text/css"), "css")
        self.assertEqual(categorize_mime("image/png"), "image")
        self.assertEqual(categorize_mime("font/woff2"), "font")
        self.assertEqual(categorize_mime("application/json"), "json")
        self.assertEqual(categorize_mime("application/unknown-binary"), "other")
        self.assertEqual(categorize_mime(""), "other")

    def test_parse_entry_complete(self):
        raw = {
            "startedDateTime": "2026-12-15T12:00:00.000Z",
            "time": 125.4,
            "request": {
                "method": "get",
                "url": "https://api.example.com/items?page=1",
            },
            "response": {
                "status": 200,
                "statusText": "OK",
                "headersSize": 250,
                "bodySize": 1024,
                "content": {
                    "size": 4096,
                    "mimeType": "application/json",
                },
            },
            "timings": {
                "blocked": 2.0,
                "dns": 10.0,
                "connect": 15.0,
                "send": 1.0,
                "wait": 90.0,
                "receive": 7.4,
            },
        }
        entry = parse_entry(raw)
        self.assertEqual(entry.method, "GET")
        self.assertEqual(entry.status, 200)
        self.assertEqual(entry.domain, "api.example.com")
        self.assertEqual(entry.category, "json")
        self.assertEqual(entry.transferred_bytes, 1274)  # bodySize (1024) + headersSize (250)
        self.assertEqual(entry.uncompressed_bytes, 4096)
        self.assertAlmostEqual(entry.time_ms, 125.4)
        self.assertAlmostEqual(entry.timings.wait, 90.0)

    def test_parse_entry_fallback_sizes(self):
        raw = {
            "startedDateTime": "2026-12-15T12:00:00.000Z",
            "time": -5.0,  # Negative time should clamp to 0
            "request": {"method": "POST", "url": "https://example.com/upload"},
            "response": {
                "status": 201,
                "bodySize": -1,
                "headersSize": -1,
                "content": {"size": 512, "mimeType": "text/plain"},
            },
        }
        entry = parse_entry(raw)
        self.assertEqual(entry.time_ms, 0.0)
        self.assertEqual(entry.transferred_bytes, 512)
        self.assertEqual(entry.category, "other")

    def test_parse_har_json(self):
        har_payload = json.dumps({
            "log": {
                "version": "1.2",
                "entries": [
                    {
                        "startedDateTime": "2026-12-15T10:00:00Z",
                        "time": 40,
                        "request": {"method": "GET", "url": "https://foo.com/index.html"},
                        "response": {"status": 200, "content": {"size": 100, "mimeType": "text/html"}},
                    }
                ],
            }
        })
        entries = parse_har(har_payload)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].domain, "foo.com")
        self.assertEqual(entries[0].category, "html")
