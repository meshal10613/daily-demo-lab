"""CLI interface for HexLens."""

import argparse
import json
import sys
from hex_lens.core import (
    format_hexdump,
    analyze_binary,
    extract_strings,
    search_pattern,
    binary_diff
)
from hex_lens.signatures import detect_signatures


def read_input(file_arg: str) -> bytes:
    """Read bytes from file path or stdin if '-' is specified."""
    if file_arg == "-":
        return sys.stdin.buffer.read()
    try:
        with open(file_arg, "rb") as f:
            return f.read()
    except OSError as err:
        sys.stderr.write(f"Error reading '{file_arg}': {err}\n")
        sys.exit(1)


def parse_hex_string(hex_str: str) -> bytes:
    """Parse hex string with spaces, colons, or continuous hex."""
    cleaned = hex_str.replace(" ", "").replace(":", "").replace("0x", "").replace("0X", "")
    try:
        return bytes.fromhex(cleaned)
    except ValueError as err:
        sys.stderr.write(f"Invalid hex sequence '{hex_str}': {err}\n")
        sys.exit(1)


def handle_dump(args: argparse.Namespace) -> int:
    data = read_input(args.file)
    if args.json:
        start = max(0, args.offset)
        end = len(data) if args.length is None else min(len(data), start + args.length)
        sliced = data[start:end]
        payload = {
            "offset": start,
            "length": len(sliced),
            "total_size": len(data),
            "hex": sliced.hex(),
            "ascii": "".join(chr(b) if 32 <= b <= 126 else "." for b in sliced)
        }
        print(json.dumps(payload, indent=2))
    else:
        dump_output = format_hexdump(
            data,
            offset=args.offset,
            length=args.length,
            width=args.width,
            group_size=args.group
        )
        if dump_output:
            print(dump_output)
    return 0


def handle_stat(args: argparse.Namespace) -> int:
    data = read_input(args.file)
    res = analyze_binary(data)
    if args.json:
        print(json.dumps(res, indent=2))
        return 0

    print(f"File Size:        {res['size_bytes']} bytes")
    print(f"Shannon Entropy:  {res['entropy']:.4f} / 8.0000")
    print(f"Entropy Class:    {res['entropy_category']}")
    print(f"Null Bytes:       {res['null_bytes']} ({res['null_ratio']}%)")
    print(f"Printable Bytes:  {res['printable_bytes']} ({res['printable_ratio']}%)")
    
    if res["top_bytes"]:
        print("\nTop Frequent Bytes:")
        for b in res["top_bytes"]:
            print(f"  {b['byte']} ('{b['char']}'): {b['count']} occurrences ({b['frequency']}%) ")
            
    if res["signatures"]:
        print("\nDetected Signatures:")
        for s in res["signatures"]:
            print(f"  - {s['name']} (Offset: 0x{s['offset']:X})")
    else:
        print("\nDetected Signatures: None recognized")
    return 0


def handle_detect(args: argparse.Namespace) -> int:
    data = read_input(args.file)
    matches = detect_signatures(data)
    if args.json:
        print(json.dumps({"file": args.file, "matches": matches}, indent=2))
        return 0

    if matches:
        print(f"Detected {len(matches)} signature(s):")
        for m in matches:
            print(f"  - {m['name']} at offset 0x{m['offset']:X} (header: {m['hex']})")
    else:
        print("No known signatures detected.")
    return 0


def handle_strings(args: argparse.Namespace) -> int:
    data = read_input(args.file)
    strings = extract_strings(data, min_len=args.min_len)
    if args.json:
        print(json.dumps(strings, indent=2))
        return 0

    for item in strings:
        print(f"{item['offset_hex']}: {item['value']}")
    return 0


def handle_search(args: argparse.Namespace) -> int:
    data = read_input(args.file)
    if args.hex:
        pattern = parse_hex_string(args.hex)
    elif args.text:
        pattern = args.text.encode("utf-8")
    else:
        sys.stderr.write("Specify either --hex or --text to search.\n")
        return 1

    matches = search_pattern(data, pattern, max_matches=args.max)
    if args.json:
        print(json.dumps({"pattern_hex": pattern.hex().upper(), "count": len(matches), "matches": matches}, indent=2))
        return 0

    print(f"Found {len(matches)} match(es) for pattern '{pattern.hex(' ').upper()}':")
    for m in matches:
        print(f"  {m['offset_hex']} (offset {m['offset']}): {m['context_ascii']} [{m['context_hex']}]")
    return 0


def handle_diff(args: argparse.Namespace) -> int:
    d1 = read_input(args.file1)
    d2 = read_input(args.file2)
    diff_res = binary_diff(d1, d2, max_diffs=args.max)

    if args.json:
        print(json.dumps(diff_res, indent=2))
        return 0

    if diff_res["identical"]:
        print("Files are binary identical.")
        return 0

    print(f"Difference found! Total mismatch bytes: {diff_res['total_mismatches']}")
    print(f"File 1 size: {diff_res['length1']} bytes | File 2 size: {diff_res['length2']} bytes\n")
    print("Offset    | File 1        | File 2")
    print("----------+---------------+---------------")
    for d in diff_res["differences"]:
        print(f"{d['offset_hex']:<9} | {d['byte1']} ('{d['char1']}')  | {d['byte2']} ('{d['char2']}')")

    if diff_res["total_mismatches"] > len(diff_res["differences"]):
        rem = diff_res["total_mismatches"] - len(diff_res["differences"])
        print(f"... and {rem} more mismatches truncated.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="hex-lens",
        description="HexLens: Binary inspection, entropy analysis, and hexdump utility."
    )
    subparsers = parser.add_subparsers(dest="command", help="Subcommand to run")

    # dump
    p_dump = subparsers.add_parser("dump", help="Generate formatted canonical hexdump")
    p_dump.add_argument("file", help="Path to binary file or '-' for stdin")
    p_dump.add_argument("-o", "--offset", type=int, default=0, help="Start byte offset (default: 0)")
    p_dump.add_argument("-l", "--length", type=int, default=None, help="Number of bytes to dump")
    p_dump.add_argument("-w", "--width", type=int, default=16, help="Bytes per line (default: 16)")
    p_dump.add_argument("--group", type=int, default=1, help="Byte group grouping size in hex (default: 1)")
    p_dump.add_argument("--json", action="store_true", help="Output in JSON format")

    # stat
    p_stat = subparsers.add_parser("stat", help="Compute entropy and byte distribution stats")
    p_stat.add_argument("file", help="Path to binary file or '-' for stdin")
    p_stat.add_argument("--json", action="store_true", help="Output in JSON format")

    # detect
    p_detect = subparsers.add_parser("detect", help="Detect known file header signatures")
    p_detect.add_argument("file", help="Path to binary file or '-' for stdin")
    p_detect.add_argument("--json", action="store_true", help="Output in JSON format")

    # strings
    p_str = subparsers.add_parser("strings", help="Extract printable ASCII/UTF-8 strings")
    p_str.add_argument("file", help="Path to binary file or '-' for stdin")
    p_str.add_argument("-n", "--min-len", type=int, default=4, help="Minimum string length (default: 4)")
    p_str.add_argument("--json", action="store_true", help="Output in JSON format")

    # search
    p_search = subparsers.add_parser("search", help="Search for hex pattern or string")
    p_search.add_argument("file", help="Path to binary file or '-' for stdin")
    g_search = p_search.add_mutually_exclusive_group(required=True)
    g_search.add_argument("--hex", help="Hex byte pattern (e.g. '89504e47' or '89 50 4E')")
    g_search.add_argument("--text", help="Plain text pattern (UTF-8 encoded)")
    p_search.add_argument("--max", type=int, default=50, help="Maximum matches to report (default: 50)")
    p_search.add_argument("--json", action="store_true", help="Output in JSON format")

    # diff
    p_diff = subparsers.add_parser("diff", help="Compare two binary files byte-by-byte")
    p_diff.add_argument("file1", help="First file")
    p_diff.add_argument("file2", help="Second file")
    p_diff.add_argument("--max", type=int, default=100, help="Maximum differences to list")
    p_diff.add_argument("--json", action="store_true", help="Output in JSON format")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 0

    commands = {
        "dump": handle_dump,
        "stat": handle_stat,
        "detect": handle_detect,
        "strings": handle_strings,
        "search": handle_search,
        "diff": handle_diff,
    }

    return commands[args.command](args)
