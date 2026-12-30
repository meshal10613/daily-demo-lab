"""CLI interface for cURL Craft."""
import argparse
import sys
import json
from .parser import parse_curl
from .generators import (
    to_python_requests,
    to_python_urllib,
    to_javascript_fetch,
    to_dict,
)


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="curl-craft",
        description="Convert and inspect cURL commands into clean Python, JavaScript, and JSON representations.",
    )
    parser.add_argument(
        "command",
        nargs="?",
        help="The cURL command string to parse. If omitted, input is read from stdin.",
    )
    parser.add_argument(
        "-t",
        "--target",
        choices=["requests", "urllib", "fetch", "json"],
        default="requests",
        help="Output target format (default: requests)",
    )
    parser.add_argument(
        "-f",
        "--file",
        help="Read cURL command from a file instead of arguments or stdin.",
    )
    return parser


def main(argv=None) -> int:
    parser = create_parser()
    args = parser.parse_args(argv)

    curl_text = ""
    if args.file:
        try:
            with open(args.file, "r", encoding="utf-8") as f:
                curl_text = f.read()
        except OSError as e:
            sys.stderr.write(f"Error reading file: {e}\n")
            return 1
    elif args.command:
        curl_text = args.command
    else:
        if not sys.stdin.isatty():
            curl_text = sys.stdin.read()
        else:
            parser.print_help(sys.stderr)
            return 1

    if not curl_text.strip():
        sys.stderr.write("Error: No cURL command provided.\n")
        return 1

    try:
        parsed = parse_curl(curl_text)
    except Exception as e:
        sys.stderr.write(f"Parse Error: {e}\n")
        return 1

    if args.target == "requests":
        sys.stdout.write(to_python_requests(parsed))
    elif args.target == "urllib":
        sys.stdout.write(to_python_urllib(parsed))
    elif args.target == "fetch":
        sys.stdout.write(to_javascript_fetch(parsed))
    elif args.target == "json":
        sys.stdout.write(json.dumps(to_dict(parsed), indent=2) + "\n")

    return 0
