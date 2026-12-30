"""cURL command parser into structured request objects."""
import re
import shlex
import json
from urllib.parse import urlsplit, parse_qs
from typing import Dict, List, Optional, Any


class ParsedRequest:
    """Represents a normalized HTTP request extracted from a cURL command."""

    def __init__(
        self,
        method: str = "GET",
        url: str = "",
        headers: Optional[Dict[str, str]] = None,
        body: Optional[str] = None,
        cookies: Optional[Dict[str, str]] = None,
        auth: Optional[tuple] = None,
        insecure: bool = False,
        follow_redirects: bool = False,
    ):
        self.method = method.upper()
        self.raw_url = url
        self.headers = headers or {}
        self.body = body
        self.cookies = cookies or {}
        self.auth = auth  # (username, password)
        self.insecure = insecure
        self.follow_redirects = follow_redirects

        # Parse URL segments
        parsed = urlsplit(url)
        self.scheme = parsed.scheme or "http"
        self.netloc = parsed.netloc
        self.path = parsed.path or "/"
        self.query_string = parsed.query
        self.query_params = {k: v if len(v) > 1 else v[0] for k, v in parse_qs(parsed.query).items()}
        self.base_url = f"{self.scheme}://{self.netloc}{self.path}" if self.netloc else self.raw_url

    @property
    def is_json_body(self) -> bool:
        """Check if body payload is valid JSON."""
        if not self.body:
            return False
        try:
            json.loads(self.body)
            return True
        except (ValueError, TypeError):
            return False

    @property
    def parsed_json(self) -> Optional[Any]:
        """Parse body payload as JSON if valid."""
        if not self.body:
            return None
        try:
            return json.loads(self.body)
        except (ValueError, TypeError):
            return None

    def to_dict(self) -> Dict[str, Any]:
        """Convert request to serializable dictionary."""
        return {
            "method": self.method,
            "url": self.raw_url,
            "base_url": self.base_url,
            "query_params": self.query_params,
            "headers": self.headers,
            "cookies": self.cookies,
            "auth": {"user": self.auth[0], "password": self.auth[1]} if self.auth else None,
            "body": self.body,
            "is_json": self.is_json_body,
            "parsed_json": self.parsed_json,
            "options": {
                "insecure": self.insecure,
                "follow_redirects": self.follow_redirects,
            },
        }


def parse_curl(curl_command: str) -> ParsedRequest:
    """Parse a cURL command string into a ParsedRequest instance."""
    clean_cmd = curl_command.strip()
    # Strip escaped newlines
    clean_cmd = re.sub(r"\\[\r\n]+", " ", clean_cmd)
    clean_cmd = re.sub(r"[\r\n]+", " ", clean_cmd)

    try:
        tokens = shlex.split(clean_cmd)
    except ValueError as err:
        raise ValueError(f"Failed to tokenize cURL command: {err}")

    if not tokens:
        raise ValueError("Empty cURL command provided")

    if tokens[0].lower() == "curl":
        tokens = tokens[1:]

    method: Optional[str] = None
    url: Optional[str] = None
    headers: Dict[str, str] = {}
    cookies: Dict[str, str] = {}
    body_parts: List[str] = []
    auth: Optional[tuple] = None
    insecure = False
    follow_redirects = False

    i = 0
    n = len(tokens)
    while i < n:
        tok = tokens[i]

        if tok in ("-X", "--request") and i + 1 < n:
            method = tokens[i + 1].upper()
            i += 2
        elif tok in ("-H", "--header") and i + 1 < n:
            header_line = tokens[i + 1]
            if ":" in header_line:
                name, value = header_line.split(":", 1)
                headers[name.strip()] = value.strip()
            i += 2
        elif tok in ("-d", "--data", "--data-raw", "--data-ascii", "--data-binary") and i + 1 < n:
            body_parts.append(tokens[i + 1])
            if method is None:
                method = "POST"
            i += 2
        elif tok == "--data-urlencode" and i + 1 < n:
            body_parts.append(tokens[i + 1])
            if method is None:
                method = "POST"
            i += 2
        elif tok in ("-u", "--user") and i + 1 < n:
            user_cred = tokens[i + 1]
            if ":" in user_cred:
                u, p = user_cred.split(":", 1)
                auth = (u, p)
            else:
                auth = (user_cred, "")
            i += 2
        elif tok in ("-b", "--cookie") and i + 1 < n:
            cookie_str = tokens[i + 1]
            for cookie_item in cookie_str.split(";"):
                if "=" in cookie_item:
                    k, v = cookie_item.split("=", 1)
                    cookies[k.strip()] = v.strip()
            i += 2
        elif tok in ("-A", "--user-agent") and i + 1 < n:
            headers["User-Agent"] = tokens[i + 1]
            i += 2
        elif tok in ("-k", "--insecure"):
            insecure = True
            i += 1
        elif tok in ("-L", "--location"):
            follow_redirects = True
            i += 1
        elif tok in ("-I", "--head"):
            method = "HEAD"
            i += 1
        elif tok in (
            "-s",
            "--silent",
            "-S",
            "--show-error",
            "-v",
            "--verbose",
            "--compressed",
        ):
            # Common informational/noise flags
            i += 1
        elif tok.startswith("http://") or tok.startswith("https://") or "://" in tok:
            url = tok
            i += 1
        elif not tok.startswith("-") and url is None:
            # Positional argument treated as URL
            url = tok
            i += 1
        else:
            # Unrecognized flag or option; move forward safely
            i += 1

    if not url:
        raise ValueError("No URL found in cURL command")

    if not method:
        method = "POST" if body_parts else "GET"

    body = "&".join(body_parts) if body_parts else None

    return ParsedRequest(
        method=method,
        url=url,
        headers=headers,
        body=body,
        cookies=cookies,
        auth=auth,
        insecure=insecure,
        follow_redirects=follow_redirects,
    )
