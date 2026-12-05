# JSON Patch Kit

`json-patch-kit` is a lightweight, zero-dependency Python implementation of **RFC 6902 (JSON Patch)** and **RFC 6901 (JSON Pointer)**. It provides bidirectional diffing, deterministic patch application, path-based querying, and a CLI utility.

---

## Problem Solved

When synchronizing configuration files, state stores, or REST APIs, transmitting entire documents wastes bandwidth and creates merge conflicts. RFC 6902 provides an open, declarative format (`add`, `remove`, `replace`, `move`, `copy`, `test`) to describe exact document mutations. `json-patch-kit` allows developers to compute structural differences, apply patches safely, and query nested JSON structures using standard JSON Pointers without installing third-party packages.

---

## Features

- **RFC 6901 JSON Pointer**: Strict parsing, formatting, escaping (`~0`, `~1`), and document evaluation.
- **RFC 6902 JSON Patch**: Full support for all six operations (`add`, `remove`, `replace`, `move`, `copy`, `test`).
- **Structural Diff Engine**: Computes minimal RFC 6902 patches between any two JSON-compatible data structures.
- **Roundtrip Integrity**: Guaranteed `apply(A, diff(A, B)) == B` across nested objects, arrays, and primitives.
- **Safe & Non-Destructive**: Supports immutable functional application as well as in-place mutation.
- **CLI Tooling**: Query values with `get`, calculate differences with `diff`, and mutate documents with `apply`.

---

## Setup

Requires Python 3.8+.
No external dependencies are needed.

```bash
# Verify Python version
python3 --version
```

---

## CLI Usage

### 1. Compute Diff Between Two Documents

```bash
# Generate an RFC 6902 patch between original and updated JSON files
python3 run.py diff original.json updated.json

# Save patch to file
python3 run.py diff original.json updated.json -o patch.json
```

### 2. Apply a Patch to a Document

```bash
# Preview patched result to stdout
python3 run.py apply original.json patch.json

# Save to a new destination or overwrite in-place
python3 run.py apply original.json patch.json -o result.json
python3 run.py apply config.json update-patch.json --in-place
```

### 3. Query Values with JSON Pointer (RFC 6901)

```bash
# Query nested object key
python3 run.py get doc.json "/database/credentials/username"

# Query array element
python3 run.py get doc.json "/servers/0/host"
```

---

## Python Library Usage

```python
from json_patch_kit import apply_patch, make_diff, resolve_pointer

# 1. JSON Pointer
doc = {"server": {"ports": [80, 443]}, "a/b": "escaped"}
print(resolve_pointer(doc, "/server/ports/1"))  # 443
print(resolve_pointer(doc, "/a~1b"))            # 'escaped'

# 2. Structural Diff
source = {"name": "alpha", "tags": ["core"]}
target = {"name": "beta", "tags": ["core", "v2"], "enabled": True}
patch = make_diff(source, target)
# [
#   {"op": "replace", "path": "/name", "value": "beta"},
#   {"op": "add", "path": "/tags/1", "value": "v2"},
#   {"op": "add", "path": "/enabled", "value": True}
# ]

# 3. Patch Application
result = apply_patch(source, patch)
assert result == target
```

---

## Running Tests

Run the test suite using standard `unittest`:

```bash
python3 -m unittest discover tests
```
