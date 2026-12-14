"""Unit tests for HAR statistical analyzer."""
from datetime import datetime, timezone
import unittest
from har_analyzer.analyzer import analyze_entries, compute_percentile, filter_entries
from har_analyzer.models import HarEntry, HarTimings


def make_entry(url: str, status: int, time_ms: float, bytes_val: int, mime: str = "text/html") -> HarEntry:
    from urllib.parse import urlparse
    from har_analyzer.parser import categorize_mime
    return HarEntry(
        started_at=datetime(2026, 12, 15, 10, 0, 0, tzinfo=timezone.utc),
        time_ms=time_ms,
        method="GET",
        url=url,
        domain=urlparse(url).netloc,
        status=status,
        status_text="OK",
        mime_type=mime,
        category=categorize_mime(mime),
        transferred_bytes=bytes_val,
        uncompressed_bytes=bytes_val,
        timings=HarTimings(),
    )


class TestHarAnalyzer(unittest.TestCase):
    def test_compute_percentile(self):
        vals = [10.0, 20.0, 30.0, 40.0, 50.0]
        self.assertAlmostEqual(compute_percentile(vals, 50.0), 30.0)
        self.assertAlmostEqual(compute_percentile(vals, 0.0), 10.0)
        self.assertAlmostEqual(compute_percentile(vals, 100.0), 50.0)
        self.assertEqual(compute_percentile([], 50.0), 0.0)
        self.assertEqual(compute_percentile([42.0], 50.0), 42.0)

    def test_filter_entries(self):
        e1 = make_entry("https://api.site.com/users", 200, 50, 100)
        e2 = make_entry("https://cdn.site.com/style.css", 200, 20, 500, "text/css")
        e3 = make_entry("https://api.site.com/notfound", 404, 30, 80)
        e4 = make_entry("https://api.site.com/crash", 500, 110, 80)
        entries = [e1, e2, e3, e4]

        # Filter by domain
        self.assertEqual(len(filter_entries(entries, domain="cdn")), 1)
        self.assertEqual(len(filter_entries(entries, domain="api.site.com")), 3)

        # Filter by status exact and wildcard
        self.assertEqual(len(filter_entries(entries, status_pattern="404")), 1)
        self.assertEqual(len(filter_entries(entries, status_pattern="2xx")), 2)
        self.assertEqual(len(filter_entries(entries, status_pattern="5xx")), 1)

    def test_analyze_empty_entries(self):
        report = analyze_entries([])
        self.assertEqual(report.total_requests, 0)
        self.assertEqual(report.total_transferred_bytes, 0)

    def test_analyze_metrics_and_rankings(self):
        e1 = make_entry("https://example.com/a", 200, 100.0, 1000, "application/json")
        e2 = make_entry("https://example.com/b", 200, 300.0, 5000, "image/png")
        e3 = make_entry("https://static.com/c", 404, 50.0, 200, "text/html")
        report = analyze_entries([e1, e2, e3], top_n=2)

        self.assertEqual(report.total_requests, 3)
        self.assertEqual(report.total_transferred_bytes, 6200)
        self.assertAlmostEqual(report.avg_time_ms, 150.0)

        # Status counts
        self.assertEqual(report.status_counts.get("200"), 2)
        self.assertEqual(report.status_counts.get("404"), 1)

        # Slowest entries
        self.assertEqual(len(report.slowest_entries), 2)
        self.assertEqual(report.slowest_entries[0].url, "https://example.com/b")
        self.assertEqual(report.slowest_entries[1].url, "https://example.com/a")

        # Largest entries
        self.assertEqual(len(report.largest_entries), 2)
        self.assertEqual(report.largest_entries[0].url, "https://example.com/b")
        self.assertEqual(report.largest_entries[1].url, "https://example.com/a")

        # Domains
        self.assertEqual(len(report.domain_stats), 2)
        self.assertEqual(report.domain_stats[0].domain, "example.com")
        self.assertEqual(report.domain_stats[0].count, 2)
