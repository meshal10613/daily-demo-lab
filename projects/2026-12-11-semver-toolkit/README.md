# SemVer Toolkit

`semver-toolkit` is a robust, zero-dependency Python library and command-line utility implementing the full [Semantic Versioning 2.0.0](https://semver.org/) specification, along with flexible npm-style range matching (`^`, `~`, wildcards, comparisons, and `||` unions).

## Problem
Developers frequently deal with version bumps in CI/CD pipelines, release automation, manifest validations, and dependency range checks. Most tools require heavy runtimes (like Node.js for `semver`) or external third-party Python packages. `semver-toolkit` provides an embeddable, pure standard-library solution with an intuitive CLI and programmatic API.

## Features
- **Strict SemVer 2.0.0 Compliance**: Accurately parses major, minor, patch, pre-release identifiers, and build metadata.
- **Full Precedence Ordering**: Handles numeric vs. alphanumeric pre-release identifier precedence and ignores build metadata during comparison per the specification.
- **Version Bumping**: Supports `major`, `minor`, `patch`, `prerelease` (with custom tags like `rc`, `beta`), `release` (stripping pre-release tags), and build metadata attachment.
- **Diff Determination**: Computes semantic delta (`major`, `minor`, `patch`, `prerelease`, `build`, or `equal`).
- **Rich Range Evaluation**: Supports standard range queries:
  - Comparison operators: `=`, `!=`, `>`, `<`, `>=`, `<=`
  - Tilde ranges: `~1.2.3`, `~1.2`, `~1`
  - Caret ranges: `^1.2.3`, `^0.2.3`, `^0.0.3`
  - Wildcards: `1.x`, `1.2.*`, `*`
  - Hyphen ranges: `1.0.0 - 2.1.0`
  - Logical OR unions: `^1.0.0 || ^2.0.0`
- **CLI Utilities**: Parse, compare, bump, diff, test range satisfaction, filter version lists, and sort version streams.

## Setup
No dependencies required. Python 3.9+ standard library.

```bash
chmod +x run.py
./run.py --help
```

## CLI Usage

### 1. Parse a version into components
```bash
./run.py parse 1.2.3-alpha.1+build.20261211
# Output JSON:
# {
#   "raw": "1.2.3-alpha.1+build.20261211",
#   "major": 1,
#   "minor": 2,
#   "patch": 3,
#   "prerelease": "alpha.1",
#   "build": "build.20261211",
#   "is_prerelease": true
# }
```

### 2. Compare two versions
```bash
./run.py compare 1.0.0-rc.1 1.0.0
# Output: 1.0.0-rc.1 < 1.0.0
```

### 3. Determine semantic difference
```bash
./run.py diff 1.2.3 2.0.0
# Output: major
```

### 4. Bump a version
```bash
./run.py bump 1.2.3 minor
# Output: 1.3.0

./run.py bump 1.3.0 prerelease --pre-id rc
# Output: 1.3.1-rc.0

./run.py bump 1.3.1-rc.0 prerelease --pre-id rc
# Output: 1.3.1-rc.1

./run.py bump 1.3.1-rc.1 release
# Output: 1.3.1
```

### 5. Check if a version satisfies a range expression
```bash
./run.py satisfies 1.5.2 "^1.2.0"
# Output: true (exit code 0)

./run.py satisfies 2.0.0 "^1.2.0"
# Output: false (exit code 1)
```

### 6. Filter and sort versions
```bash
./run.py filter "^1.0.0" 0.9.0 1.0.4 1.2.0 2.0.0 1.1.0-alpha
# Output:
# 1.0.4
# 1.2.0

./run.py sort 2.0.0 1.0.0 1.0.0-alpha 1.0.0-beta 1.0.0-alpha.1
# Output:
# 1.0.0-alpha
# 1.0.0-alpha.1
# 1.0.0-beta
# 1.0.0
# 2.0.0
```

## Running Tests

```bash
python3 -m unittest discover tests
```
