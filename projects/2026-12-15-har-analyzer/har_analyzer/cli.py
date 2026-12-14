"""CLI command entrypoint and argument routing."""
import argparse
import json
import sys
from typing import Any, Dict, List

from har_analyzer import __version__
from har_analyzer.analyzer import analyze_entries, filter_entries
from har_analyzer.formatter import (
    format_domains,
    format_entries_table,
    format_summary,
    format_waterfall,
)
from har_analyzer.models import HarEntry, SummaryReport
from har_analyzer.parser import parse_har


def report_to_dict(report: SummaryReport, entries: List[HarEntry]) -> Dict[str, Any]:
    """Convert analysis report and filtered entries into a JSON-serializable dictionary."""
    return {
        "version": __version__,
        "summary": {
            "total_requests": report.total_requests,
            "wall_clock_time_ms": report.wall_clock_time_ms,
            "total_transferred_bytes": report.total_transferred_bytes,
            "total_uncompressed_bytes": report.total_uncompressed_bytes,
            "avg_time_ms": report.avg_time_ms,
            "p50_time_ms": report.p50_time_ms,
            "p90_time_ms": report.p90_time_ms,
            "p95_time_ms": report.p95_time_ms,
            "p99_time_ms": report.p99_time_ms,
            "status_counts": report.status_counts,
        },
        "mime_stats": [
            {"category": m.category, "count": m.count, "bytes": m.bytes}
            for m in report.mime_stats
        ],
        "top_domains": [
            {
                "domain": d.domain,
                "requests": d.count,
                "bytes": d.bytes,
                "avg_time_ms": d.avg_time_ms,
            }
            for d in report.domain_stats[:20]
        ],
        "slowest_requests": [
            {
                "method": e.method,
                "status": e.status,
                "time_ms": e.time_ms,
                "bytes": e.transferred_bytes,
                "url": e.url,
            }
            for e in report.slowest_entries
        ],
        "largest_requests": [
            {
                "method": e.method,
                "status": e.status,
                "time_ms": e.time_ms,
                "bytes": e.transferred_bytes,
                "url": e.url,
            }
            for e in report.largest_entries
        ],
    }


def build_parser() -> argparse.ArgumentParser:
    """Construct command line parser."""
    parser = argparse.ArgumentParser(
        prog="har-analyzer",
        description="Fast, zero-dependency HTTP Archive (.har) analyzer and timeline profiler.",
    )
    parser.add_argument(
        "file",
        nargs="?",
        default="-",
        help="Path to the .har file (reads from STDIN if '-' or omitted).",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    parser.add_argument(
        "--slow",
        type=int,
        metavar="N",
        nargs="?",
        const=10,
        help="Display top N slowest requests (default 10).",
    )
    parser.add_argument(
        "--large",
        type=int,
        metavar="N",
        nargs="?",
        const=10,
        help="Display top N largest requests by transferred size (default 10).",
    )
    parser.add_argument(
        "--domains",
        action="store_true",
        help="Display target host / domain traffic breakdown.",
    )
    parser.add_argument(
        "--waterfall",
        type=int,
        metavar="N",
        nargs="?",
        const=20,
        help="Render terminal ASCII waterfall timeline for first N requests (default 20).",
    )
    parser.add_argument(
        "--filter-domain",
        type=str,
        metavar="DOMAIN",
        help="Filter requests matching domain substring.",
    )
    parser.add_argument(
        "--filter-status",
        type=str,
        metavar="CODE",
        help="Filter requests by HTTP status (e.g. 200, 404, 4xx, 5xx).",
    )
    parser.add_argument(
        "--json", action="store_true", help="Output comprehensive metrics as JSON."
    )
    return parser


def main(argv: List[str] = None) -> int:
    """Main CLI execution flow."""
    parser = build_parser()
    args = parser.parse_args(argv)

    # Read file content or stdin
    try:
        if args.file == "-":
            content = sys.stdin.read()
        else:
            with open(args.file, "r", encoding="utf-8") as f:
                content = f.read()
    except Exception as err:
        sys.stderr.write(f"Error reading file: {err}\n")
        return 1

    if not content.strip():
        sys.stderr.write("Error: Input is empty.\n")
        return 1

    # Parse HAR
    try:
        entries = parse_har(content)
    except Exception as err:
        sys.stderr.write(f"Error parsing HAR JSON: {err}\n")
        return 1

    # Apply filters
    filtered = filter_entries(
        entries,
        domain=args.filter_domain,
        status_pattern=args.filter_status,
    )

    top_n = max(args.slow or 10, args.large or 10)
    report = analyze_entries(filtered, top_n=top_n)

    if args.json:
        output_data = report_to_dict(report, filtered)
        print(json.dumps(output_data, indent=2))
        return 0

    # Terminal text display
    output_sections = []

    # Check if specific sub-views requested or default summary
    has_specific_view = (
        args.slow is not None
        or args.large is not None
        or args.domains
        or args.waterfall is not None
    )

    if not has_specific_view:
        output_sections.append(format_summary(report))
        if report.domain_stats:
            output_sections.append(format_domains(report, limit=5))
    else:
        # Always display brief header
        hdr = f"=== HAR Analysis ({report.total_requests} matching requests) ==="
        output_sections.append(hdr)

        if args.domains:
            output_sections.append(format_domains(report, limit=20))

        if args.slow is not None:
            slow_items = report.slowest_entries[: args.slow]
            output_sections.append(format_entries_table(f"TOP {len(slow_items)} SLOWEST REQUESTS", slow_items))

        if args.large is not None:
            large_items = report.largest_entries[: args.large]
            output_sections.append(format_entries_table(f"TOP {len(large_items)} LARGEST REQUESTS", large_items))

        if args.waterfall is not None:
            output_sections.append(format_waterfall(filtered, limit=args.waterfall))

    print("\n\n".join(output_sections))
    return 0
