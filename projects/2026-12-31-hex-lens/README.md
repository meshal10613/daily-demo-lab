# HexLens

HexLens is a lightweight, zero-dependency binary file inspection and analysis toolkit built with the Python 3 standard library.

It provides fast, readable canonical hexdumps, Shannon entropy measurement for identifying encrypted or compressed segments, magic byte signature identification, string extraction (similar to Unix `strings`), hex pattern searching, and binary diffing.

## Features

- **Canonical Hex Dump**: Clean visual representation with customizable line width, byte grouping, and byte-range slicing (`--offset` and `--length`).
- **Shannon Entropy & Byte Distribution**: Calculate entropy (0 to 8 bits/byte) to spot packed, encrypted, or sparse structures, along with printable and null-byte ratios.
- **File Signature (Magic Bytes) Detection**: Instant identification of common formats (PNG, JPEG, GIF, PDF, ZIP, GZIP, SQLite, ELF, Mach-O, Windows PE, Java Class, WebP, etc.).
- **Printable String Extraction**: Extract ASCII/UTF-8 strings with custom minimum length filters and file offset positions.
- **Byte & ASCII Search**: Find hex patterns (e.g. `"48 65 6c 6c 6f"`) or text sequences with contextual offset results.
- **Binary Diffing**: Compare two binary payloads byte-by-byte with offset tracking.
- **Dual Output**: Human-readable terminal output and structured `--json` mode for scripting.

## Setup

HexLens uses only standard Python libraries.

```bash
# Verify Python 3 installation
python3 --version

# Make executable
chmod +x run.py
```

## Usage

```bash
# Hexdump a file (or from stdin)
./run.py dump sample.bin --offset 0 --length 64

# Analyze entropy, statistics, and detected signatures
./run.py stat sample.bin

# Detect file type from magic headers
./run.py detect sample.bin

# Extract printable strings with min length of 6
./run.py strings sample.bin -n 6

# Search for byte pattern in hex or text
./run.py search sample.bin --hex "89 50 4e 47"
./run.py search sample.bin --text "SQLite"

# Binary comparison
./run.py diff file_v1.bin file_v2.bin
```

### CLI Quick Reference

```bash
./run.py dump <file> [-o OFFSET] [-l LENGTH] [-w WIDTH] [--group GROUP] [--json]
./run.py stat <file> [--json]
./run.py detect <file> [--json]
./run.py strings <file> [-n MIN_LEN] [--json]
./run.py search <file> (--hex HEX | --text TEXT) [--max COUNT] [--json]
./run.py diff <file1> <file2> [--max COUNT] [--json]
```

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```
