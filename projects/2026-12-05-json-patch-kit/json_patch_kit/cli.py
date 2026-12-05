"""CLI interface for JSON Patch Kit."""

import argparse
import json
import sys
from typing import Any, Optional
from .pointer import resolve_pointer
from .patch import apply_patch
from .diff import make_diff
from .exceptions import JsonPatchKitError


def _load_json(file_path: str) -> Any:
    try:
        if file_path == "-":
            return json.load(sys.stdin)
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        sys.stderr.write(f"Error reading JSON from '{file_path}': {e}\n")
        sys.exit(1)


def _write_json(data: Any, out_path: Optional[str], indent: int = 2) -> None:
    output_str = json.dumps(data, indent=indent, ensure_ascii=False)
    if out_path:
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(output_str + "\n")
    else:
        sys.stdout.write(output_str + "\n")


def handle_diff(args: argparse.Namespace) -> int:
    doc1 = _load_json(args.source)
    doc2 = _load_json(args.target)
    patch = make_diff(doc1, doc2)
    _write_json(patch, args.output, indent=args.indent)
    return 0


def handle_apply(args: argparse.Namespace) -> int:
    doc = _load_json(args.doc)
    patch = _load_json(args.patch)
    try:
        result = apply_patch(doc, patch)
    except JsonPatchKitError as e:
        sys.stderr.write(f"Patch error: {e}\n")
        return 1
    
    out_target = args.doc if args.in_place else args.output
    _write_json(result, out_target, indent=args.indent)
    return 0


def handle_get(args: argparse.Namespace) -> int:
    doc = _load_json(args.doc)
    try:
        val = resolve_pointer(doc, args.pointer)
    except JsonPatchKitError as e:
        sys.stderr.write(f"Pointer error: {e}\n")
        return 1
    
    if isinstance(val, (dict, list)):
        _write_json(val, args.output, indent=args.indent)
    else:
        # Format scalar nicely
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(f"{val}\n")
        else:
            print(val)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="json-patch-kit",
        description="RFC 6902 JSON Patch & RFC 6901 JSON Pointer toolkit",
    )
    subparsers = parser.add_subparsers(dest="command", help="Subcommand to execute")
    
    # diff subcommand
    p_diff = subparsers.add_parser("diff", help="Generate RFC 6902 patch between two JSON files")
    p_diff.add_argument("source", help="Source JSON file (or '-' for stdin)")
    p_diff.add_argument("target", help="Target JSON file")
    p_diff.add_argument("-o", "--output", help="Output patch file (default: stdout)")
    p_diff.add_argument("--indent", type=int, default=2, help="JSON indentation (default: 2)")
    
    # apply subcommand
    p_apply = subparsers.add_parser("apply", help="Apply RFC 6902 patch to a JSON file")
    p_apply.add_argument("doc", help="Original JSON file (or '-' for stdin)")
    p_apply.add_argument("patch", help="RFC 6902 JSON patch file")
    p_apply.add_argument("-o", "--output", help="Output patched file (default: stdout)")
    p_apply.add_argument("-i", "--in-place", action="store_true", help="Overwrite original doc file")
    p_apply.add_argument("--indent", type=int, default=2, help="JSON indentation (default: 2)")
    
    # get subcommand
    p_get = subparsers.add_parser("get", help="Extract value at JSON Pointer")
    p_get.add_argument("doc", help="Source JSON file (or '-' for stdin)")
    p_get.add_argument("pointer", help="RFC 6901 pointer (e.g. /users/0/name)")
    p_get.add_argument("-o", "--output", help="Output target (default: stdout)")
    p_get.add_argument("--indent", type=int, default=2, help="JSON indentation (default: 2)")
    
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    
    if not args.command:
        parser.print_help()
        return 0
    
    if args.command == "diff":
        return handle_diff(args)
    elif args.command == "apply":
        return handle_apply(args)
    elif args.command == "get":
        return handle_get(args)
    return 0
