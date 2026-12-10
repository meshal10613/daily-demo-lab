"""Command line interface for semver-toolkit."""
from __future__ import annotations
import argparse
import json
import sys
from typing import List, Optional
from .version import Version
from .range import Range


def cmd_parse(args: argparse.Namespace) -> int:
    try:
        v = Version.parse(args.version)
        if args.json:
            print(json.dumps(v.to_dict(), indent=2))
        else:
            print(f"Version:    {v}")
            print(f"Major:      {v.major}")
            print(f"Minor:      {v.minor}")
            print(f"Patch:      {v.patch}")
            print(f"PreRelease: {v.prerelease or '<none>'}")
            print(f"Build:      {v.build or '<none>'}")
        return 0
    except ValueError as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1


def cmd_compare(args: argparse.Namespace) -> int:
    try:
        v1 = Version.parse(args.v1)
        v2 = Version.parse(args.v2)
        if v1 < v2:
            op = "<"
            code = -1
        elif v1 > v2:
            op = ">"
            code = 1
        else:
            op = "=="
            code = 0

        if args.quiet:
            print(code)
        else:
            print(f"{v1} {op} {v2}")
        return 0
    except ValueError as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1


def cmd_diff(args: argparse.Namespace) -> int:
    try:
        v1 = Version.parse(args.v1)
        v2 = Version.parse(args.v2)
        delta = v1.diff(v2)
        print(delta.value)
        return 0
    except ValueError as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1


def cmd_bump(args: argparse.Namespace) -> int:
    try:
        v = Version.parse(args.version)
        bumped = v.bump(args.action, pre_id=args.pre_id, build=args.build)
        print(str(bumped))
        return 0
    except ValueError as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1


def cmd_satisfies(args: argparse.Namespace) -> int:
    try:
        v = Version.parse(args.version)
        rng = Range.parse(args.range)
        matched = rng.test(v)
        if args.quiet:
            return 0 if matched else 1
        print("true" if matched else "false")
        return 0 if matched else 1
    except ValueError as err:
        print(f"Error: {err}", file=sys.stderr)
        return 2


def cmd_filter(args: argparse.Namespace) -> int:
    try:
        rng = Range.parse(args.range)
        versions = [Version.parse(item) for item in args.versions]
        matched = rng.filter(versions)
        if args.sort:
            matched = sorted(matched)
        for m in matched:
            print(str(m))
        return 0
    except ValueError as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1


def cmd_sort(args: argparse.Namespace) -> int:
    try:
        inputs = args.versions
        if not inputs and not sys.stdin.isatty():
            inputs = [line.strip() for line in sys.stdin if line.strip()]
        versions = [Version.parse(v) for v in inputs]
        versions.sort(reverse=args.reverse)
        for v in versions:
            print(str(v))
        return 0
    except ValueError as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="semver-toolkit",
        description="Semantic Versioning 2.0.0 parser, bump calculator, and range evaluator.",
    )
    subparsers = parser.add_subparsers(dest="command", help="Subcommand to execute")

    # parse
    p_parse = subparsers.add_parser("parse", help="Parse a semantic version string")
    p_parse.add_argument("version", help="Version string e.g. 1.2.3-rc.1+build")
    p_parse.add_argument("--json", action="store_true", help="Output parsed version as JSON")

    # compare
    p_cmp = subparsers.add_parser("compare", help="Compare two semantic versions")
    p_cmp.add_argument("v1", help="First version")
    p_cmp.add_argument("v2", help="Second version")
    p_cmp.add_argument("-q", "--quiet", action="store_true", help="Print only -1, 0, or 1")

    # diff
    p_diff = subparsers.add_parser("diff", help="Determine the difference type between two versions")
    p_diff.add_argument("v1", help="Base version")
    p_diff.add_argument("v2", help="Target version")

    # bump
    p_bump = subparsers.add_parser("bump", help="Bump version part")
    p_bump.add_argument("version", help="Current version")
    p_bump.add_argument("action", choices=["major", "minor", "patch", "prerelease", "release"], help="Action to perform")
    p_bump.add_argument("--pre-id", default="alpha", help="Pre-release identifier prefix (default: alpha)")
    p_bump.add_argument("--build", default=None, help="Optional build metadata to attach")

    # satisfies
    p_sat = subparsers.add_parser("satisfies", help="Test if version satisfies range")
    p_sat.add_argument("version", help="Version string")
    p_sat.add_argument("range", help="Range expression (e.g. '^1.2.0', '~2.0', '>=1.0.0 <2.0.0')")
    p_sat.add_argument("-q", "--quiet", action="store_true", help="Exit code only (0 match, 1 no match)")

    # filter
    p_filt = subparsers.add_parser("filter", help="Filter version list matching a range")
    p_filt.add_argument("range", help="Range expression")
    p_filt.add_argument("versions", nargs="+", help="List of versions")
    p_filt.add_argument("--sort", action="store_true", help="Sort matching output")

    # sort
    p_sort = subparsers.add_parser("sort", help="Sort a list of semantic versions according to SemVer precedence")
    p_sort.add_argument("versions", nargs="*", help="Versions to sort (or read from stdin)")
    p_sort.add_argument("-r", "--reverse", action="store_true", help="Sort in descending order")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 1

    commands = {
        "parse": cmd_parse,
        "compare": cmd_compare,
        "diff": cmd_diff,
        "bump": cmd_bump,
        "satisfies": cmd_satisfies,
        "filter": cmd_filter,
        "sort": cmd_sort,
    }
    return commands[args.command](args)
