# HAR Analyzer

A lightweight, zero-dependency command-line utility for inspecting and profiling HTTP Archive (`.har`) files exported from modern browser developer tools, proxies, and API clients.

## Problem

When diagnosing web performance bottlenecks, slow API calls, or asset bloat, developers frequently capture HAR files from Chrome, Firefox, Safari, or Postman. However, inspecting HAR files typically requires uploading potentially sensitive traces to third-party web visualizers or manually sifting through megabytes of raw JSON. `har-analyzer` provides instant terminal-based audits, domain and MIME breakdowns, slow/large asset ranking, and an ASCII waterfall visualization directly in your terminal.

## Features

- **Comprehensive Summary**: Total requests, transfer volume (compressed vs uncompressed), status code breakdown, wall-clock duration, and latency percentiles (P50, P90, P95, P99).
- **MIME & Asset Categorization**: Automatic grouping into HTML, JS, CSS, Images, Fonts, API/JSON, Media, and Other.
- **Domain Breakdown**: Requests, data transferred, and average response times grouped by target host.
- **Bottleneck Spotting**: Instantly identify top N slowest and top N heaviest network requests.
- **Terminal Waterfall Timeline**: Visual ASCII Gantt-style timeline showing relative request timing and concurrency.
- **Flexible Filtering**: Filter analysis by domain substring or HTTP status code classes (e.g. `404`, `5xx`, `2xx`).
- **JSON Output**: Machine-readable `--json` export for CI/CD performance budgets and automated profiling.

## Setup

Requires Python 3.8+ using only standard library modules.

```bash
# Make run script executable
chmod +x run.py

# Run CLI directly
./run.py --help
```

## Usage

### 1. Basic Summary
```bash
./run.py sample.har
```

### 2. Identify Slowest and Largest Requests
```bash
./run.py sample.har --slow 10
./run.py sample.har --large 10
```

### 3. Display Domain Breakdown
```bash
./run.py sample.har --domains
```

### 4. Terminal Waterfall Visualization
```bash
./run.py sample.har --waterfall 25
```

### 5. Filter by Status or Domain
```bash
# Show only failing requests (4xx / 5xx)
./run.py sample.har --filter-status 4xx

# Inspect requests to a specific third-party domain
./run.py sample.har --filter-domain cdn.example.com --waterfall
```

### 6. Read from STDIN or Export to JSON
```bash
cat trace.har | ./run.py - --json > report.json
```

## Running Tests

Run the test suite using Python's standard `unittest` discovery:

```bash
python3 -m unittest discover tests
```
