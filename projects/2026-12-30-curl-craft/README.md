# cURL Craft

> Convert browser DevTools and terminal `curl` commands into production-ready client code and structured HTTP inspection models using only Python's standard library.

## Problem
Developers frequently copy network requests as `cURL` commands from Chrome/Firefox DevTools, Postman, or API documentation. Turning those unwieldy CLI strings—with multiline backslashes, mixed headers, cookies, basic auth, and JSON/form bodies—into working code or inspectable JSON objects is usually a tedious, error-prone manual task.

## Features
- **Robust cURL Parser**: Handles multiline commands, shell quoting, flags (`-X`, `-H`, `-d`, `--data-raw`, `-u`, `-b`, `-A`, `-k`, `-L`, `-I`), and URL query parameters.
- **Multiple Code Targets**:
  - **Python `urllib`**: Pure standard library Python with zero external dependencies.
  - **Python `requests`**: Modern, idiomatic code using `requests` (with automatic `json=` parameter detection).
  - **JavaScript `fetch`**: Standard modern `fetch()` code for browser and Node.js.
  - **Structured JSON**: Complete introspection data (method, URL components, query parameters, headers, authentication, cookies, and parsed payload).
- **CLI & Module Interface**: Pipe commands via stdin, supply them as CLI arguments, or pass files.
- **Zero External Dependencies**: Works out-of-the-box on any Python 3.8+ installation.

## Setup
No installation required beyond Python 3:
```bash
# Clone or navigate to the directory
cd curl-craft

# Make run script executable (optional)
chmod +x run.py
```

## Usage

### 1. Transpile to Python Requests (Default)
```bash
./run.py "curl -X POST https://api.example.com/v1/users -H 'Content-Type: application/json' -d '{\"name\": \"Ada\", \"role\": \"Engineer\"}'"
```

### 2. Transpile to Standard Library Python (`urllib`)
```bash
./run.py -t urllib "curl -X GET 'https://httpbin.org/get?tag=lab&limit=10' -H 'Authorization: Bearer secret_token'"
```

### 3. Transpile to Modern JavaScript Fetch
```bash
./run.py -t fetch "curl -X DELETE https://api.example.com/items/42 -H 'X-Api-Key: secret'"
```

### 4. Inspect Request as JSON
```bash
./run.py -t json "curl -u 'admin:pass123' https://api.example.com/status"
```

### 5. Stdin Piping
```bash
echo "curl -s 'https://api.github.com/zen'" | ./run.py -t requests
```

## Automated Tests
Run the test suite using Python's standard `unittest`:
```bash
python3 -m unittest discover -s tests -v
```
