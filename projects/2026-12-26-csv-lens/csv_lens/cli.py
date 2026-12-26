"""CLI interface for CSV Lens."""

import argparse
import sys
from csv_lens.core import profile_csv


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="csv-lens",
        description="Lightweight tabular CSV dataset profiler.",
    )
    parser.add_argument(
        "file",
        nargs="?",
        type=str,
        default=None,
        help="Path to CSV file (reads from stdin if omitted)",
    )
    parser.add_argument(
        "-d",
        "--delimiter",
        default=",",
        help="Delimiter character (default: ',')",
    )
    parser.add_argument(
        "-f",
        "--format",
        choices=["text", "markdown", "json"],
        default="text",
        help="Output display format (default: 'text')",
    )
    parser.add_argument(
        "-s",
        "--sample",
        type=int,
        default=None,
        help="Limit profiling to first N rows",
    )
    parser.add_argument(
        "-c",
        "--columns",
        type=str,
        default=None,
        help="Comma-separated list of column names to profile",
    )
    parser.add_argument(
        "--no-header",
        action="store_true",
        help="Treat first row as data instead of headers",
    )

    args = parser.parse_args()

    selected_cols = None
    if args.columns:
        selected_cols = [c.strip() for c in args.columns.split(",") if c.strip()]

    # Resolve delimiter escape sequences (e.g. \t)
    delim = args.delimiter
    if delim == "\\t" or delim == "\t":
        delim = "\t"

    try:
        if args.file:
            with open(args.file, "r", encoding="utf-8", errors="replace") as fp:
                profile = profile_csv(
                    fp,
                    delimiter=delim,
                    has_header=not args.no_header,
                    sample_size=args.sample,
                    selected_columns=selected_cols,
                )
        else:
            if sys.stdin.isatty():
                parser.print_help()
                return 1
            profile = profile_csv(
                sys.stdin,
                delimiter=delim,
                has_header=not args.no_header,
                sample_size=args.sample,
                selected_columns=selected_cols,
            )
    except Exception as e:
        sys.stderr.write(f"Error reading CSV: {e}\n")
        return 2

    if args.format == "json":
        sys.stdout.write(profile.to_json() + "\n")
    elif args.format == "markdown":
        sys.stdout.write(profile.to_markdown() + "\n")
    else:
        sys.stdout.write(profile.to_text())

    return 0
