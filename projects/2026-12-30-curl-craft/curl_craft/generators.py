"""Code generators converting ParsedRequest into various languages and specs."""
import json
from typing import Dict, Any
from .parser import ParsedRequest


def to_python_requests(req: ParsedRequest) -> str:
    """Generate idiomatic Python code using the `requests` library."""
    lines = ["import requests", ""]

    # Prepare URL and params
    if req.query_params:
        lines.append(f'url = "{req.base_url}"')
        lines.append(f"params = {json.dumps(req.query_params, indent=4)}")
    else:
        lines.append(f'url = "{req.raw_url}"')

    # Headers
    if req.headers:
        lines.append(f"headers = {json.dumps(req.headers, indent=4)}")

    # Cookies
    if req.cookies:
        lines.append(f"cookies = {json.dumps(req.cookies, indent=4)}")

    # Auth
    if req.auth:
        lines.append(f"auth = ({repr(req.auth[0])}, {repr(req.auth[1])})")

    # Body data
    if req.body is not None:
        if req.is_json_body:
            lines.append(f"json_data = {json.dumps(req.parsed_json, indent=4)}")
        else:
            lines.append(f"data = {repr(req.body)}")

    # Call invocation
    args = ["url"]
    if req.query_params:
        args.append("params=params")
    if req.headers:
        args.append("headers=headers")
    if req.cookies:
        args.append("cookies=cookies")
    if req.auth:
        args.append("auth=auth")
    if req.body is not None:
        if req.is_json_body:
            args.append("json=json_data")
        else:
            args.append("data=data")
    if req.insecure:
        args.append("verify=False")
    if not req.follow_redirects and req.method != "HEAD":
        args.append("allow_redirects=False")

    method_call = req.method.lower()
    if method_call not in ("get", "post", "put", "patch", "delete", "head", "options"):
        lines.append(f'response = requests.request("{req.method}", { ", ".join(args) })')
    else:
        lines.append(f"response = requests.{method_call}({', '.join(args)})")

    lines.extend([
        "",
        "print(f'Status Code: {response.status_code}')",
        "try:",
        "    print(response.json())",
        "except Exception:",
        "    print(response.text)",
    ])
    return "\n".join(lines) + "\n"


def to_python_urllib(req: ParsedRequest) -> str:
    """Generate pure standard-library Python code using `urllib.request`."""
    lines = ["import urllib.request"]
    if req.query_params:
        lines.append("import urllib.parse")
    if req.auth:
        lines.append("import base64")
    if req.is_json_body:
        lines.append("import json")
    if req.insecure:
        lines.append("import ssl")

    lines.append("")

    if req.query_params:
        lines.append(f'base_url = "{req.base_url}"')
        lines.append(f"params = {json.dumps(req.query_params, indent=4)}")
        lines.append('url = f"{base_url}?{urllib.parse.urlencode(params)}"')
    else:
        lines.append(f'url = "{req.raw_url}"')

    headers_dict = dict(req.headers)
    if req.cookies:
        cookie_str = "; ".join([f"{k}={v}" for k, v in req.cookies.items()])
        headers_dict["Cookie"] = cookie_str
    if req.auth:
        token = f"{req.auth[0]}:{req.auth[1]}".encode("utf-8")
        headers_dict["Authorization"] = f"Basic {base64_encode(token)}"

    if headers_dict:
        lines.append(f"headers = {json.dumps(headers_dict, indent=4)}")
    else:
        lines.append("headers = {}")

    if req.body is not None:
        if req.is_json_body:
            lines.append(f"payload = {json.dumps(req.parsed_json, indent=4)}")
            lines.append('data = json.dumps(payload).encode("utf-8")')
        else:
            lines.append(f'data = {repr(req.body)}.encode("utf-8")')
    else:
        lines.append("data = None")

    lines.append("")
    lines.append(f'req = urllib.request.Request(url, data=data, headers=headers, method="{req.method}")')

    if req.insecure:
        lines.append("ctx = ssl.create_default_context()")
        lines.append("ctx.check_hostname = False")
        lines.append("ctx.verify_mode = ssl.CERT_NONE")
        lines.append("with urllib.request.urlopen(req, context=ctx) as resp:")
    else:
        lines.append("with urllib.request.urlopen(req) as resp:")

    lines.extend([
        "    status_code = resp.status",
        "    body_bytes = resp.read()",
        '    print(f"Status: {status_code}")',
        '    print(body_bytes.decode("utf-8"))',
    ])
    return "\n".join(lines) + "\n"


def to_javascript_fetch(req: ParsedRequest) -> str:
    """Generate modern JavaScript `fetch()` code."""
    headers = dict(req.headers)
    if req.cookies:
        headers["Cookie"] = "; ".join([f"{k}={v}" for k, v in req.cookies.items()])
    if req.auth:
        token = f"{req.auth[0]}:{req.auth[1]}".encode("utf-8")
        headers["Authorization"] = f"Basic {base64_encode(token)}"

    options: Dict[str, Any] = {"method": req.method}
    if headers:
        options["headers"] = headers

    if req.body is not None:
        if req.is_json_body:
            options["body"] = req.parsed_json
        else:
            options["body"] = req.body

    js_body = json.dumps(options.get("body"), indent=2) if "body" in options else None
    options_no_body = {k: v for k, v in options.items() if k != "body"}

    lines = [
        f'const url = "{req.raw_url}";',
        "const options = " + json.dumps(options_no_body, indent=2) + ";",
    ]

    if js_body is not None:
        if req.is_json_body:
            lines.append(f"options.body = JSON.stringify({js_body});")
        else:
            lines.append(f"options.body = {json.dumps(req.body)};")

    lines.extend([
        "",
        "fetch(url, options)",
        "  .then(async (response) => {",
        "    console.log(`Status: ${response.status}`);",
        "    const contentType = response.headers.get('content-type') || '';",
        "    if (contentType.includes('application/json')) {",
        "      return response.json();",
        "    }",
        "    return response.text();",
        "  })",
        "  .then((data) => console.log(data))",
        "  .catch((err) => console.error('Fetch Error:', err));",
    ])
    return "\n".join(lines) + "\n"


def to_dict(req: ParsedRequest) -> Dict[str, Any]:
    """Convert request to dict inspection structure."""
    return req.to_dict()


def base64_encode(data: bytes) -> str:
    """Helper to base64 encode bytes."""
    import base64
    return base64.b64encode(data).decode("ascii")
