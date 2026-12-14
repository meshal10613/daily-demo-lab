"""HAR 1.2 JSON parser."""
import json
from datetime import datetime
from typing import Any, Dict, List
from urllib.parse import urlparse

from har_analyzer.models import HarEntry, HarTimings


def categorize_mime(mime: str) -> str:
    """Assign a canonical category to a MIME type string."""
    m = (mime or "").lower().split(";")[0].strip()
    if not m:
        return "other"
    if "html" in m:
        return "html"
    if "javascript" in m or "ecmascript" in m or m.endswith("/js"):
        return "js"
    if "css" in m:
        return "css"
    if m.startswith("image/"):
        return "image"
    if m.startswith("font/") or "woff" in m or "ttf" in m or "eot" in m:
        return "font"
    if "json" in m:
        return "json"
    if "xml" in m:
        return "xml"
    if m.startswith("video/") or m.startswith("audio/"):
        return "media"
    return "other"


def parse_iso_datetime(dt_str: str) -> datetime:
    """Parse ISO-8601 date string handling trailing Z or timezone offsets."""
    clean_str = dt_str.strip()
    if clean_str.endswith("Z"):
        clean_str = clean_str[:-1] + "+00:00"
    return datetime.fromisoformat(clean_str)


def parse_entry(raw: Dict[str, Any]) -> HarEntry:
    """Parse a single raw HAR entry into a HarEntry model."""
    started_at_str = raw.get("startedDateTime", "1970-01-01T00:00:00+00:00")
    try:
        started_at = parse_iso_datetime(started_at_str)
    except Exception:
        started_at = datetime.fromtimestamp(0)

    time_ms = float(raw.get("time", 0.0) or 0.0)
    if time_ms < 0:
        time_ms = 0.0

    req = raw.get("request", {})
    res = raw.get("response", {})
    url = req.get("url", "")
    method = (req.get("method", "GET") or "GET").upper()
    status = int(res.get("status", 0) or 0)
    status_text = res.get("statusText", "")

    parsed_url = urlparse(url)
    domain = parsed_url.netloc or "(unknown)"

    content = res.get("content", {})
    raw_mime = content.get("mimeType", "")
    category = categorize_mime(raw_mime)

    uncompressed = int(content.get("size", 0) or 0)
    if uncompressed < 0:
        uncompressed = 0

    body_size = int(res.get("bodySize", -1) or -1)
    headers_size = int(res.get("headersSize", -1) or -1)

    if body_size >= 0:
        transferred = body_size + max(0, headers_size)
    elif uncompressed > 0:
        transferred = uncompressed
    else:
        transferred = 0

    t_dict = raw.get("timings", {})
    timings = HarTimings(
        blocked=max(0.0, float(t_dict.get("blocked", 0.0) or 0.0)),
        dns=max(0.0, float(t_dict.get("dns", 0.0) or 0.0)),
        connect=max(0.0, float(t_dict.get("connect", 0.0) or 0.0)),
        ssl=max(0.0, float(t_dict.get("ssl", 0.0) or 0.0)),
        send=max(0.0, float(t_dict.get("send", 0.0) or 0.0)),
        wait=max(0.0, float(t_dict.get("wait", 0.0) or 0.0)),
        receive=max(0.0, float(t_dict.get("receive", 0.0) or 0.0)),
    )

    return HarEntry(
        started_at=started_at,
        time_ms=time_ms,
        method=method,
        url=url,
        domain=domain,
        status=status,
        status_text=status_text,
        mime_type=raw_mime,
        category=category,
        transferred_bytes=transferred,
        uncompressed_bytes=uncompressed,
        timings=timings,
    )


def parse_har(data: str) -> List[HarEntry]:
    """Parse a full HAR JSON string and return a list of HarEntry objects."""
    payload = json.loads(data)
    log = payload.get("log", {})
    raw_entries = log.get("entries", [])
    return [parse_entry(item) for item in raw_entries]
