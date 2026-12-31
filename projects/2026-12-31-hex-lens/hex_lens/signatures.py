"""Known magic byte signatures for binary identification."""

from typing import List, Dict, Any

SIGNATURES: List[Dict[str, Any]] = [
    {"name": "PNG Image", "offset": 0, "bytes": b"\x89PNG\r\n\x1a\n"},
    {"name": "JPEG Image", "offset": 0, "bytes": b"\xff\xd8\xff"},
    {"name": "GIF87a Image", "offset": 0, "bytes": b"GIF87a"},
    {"name": "GIF89a Image", "offset": 0, "bytes": b"GIF89a"},
    {"name": "PDF Document", "offset": 0, "bytes": b"%PDF-"},
    {"name": "ZIP Archive / Office Open XML", "offset": 0, "bytes": b"PK\x03\x04"},
    {"name": "ZIP Empty Archive", "offset": 0, "bytes": b"PK\x05\x06"},
    {"name": "GZIP Compressed File", "offset": 0, "bytes": b"\x1f\x8b"},
    {"name": "BZIP2 Compressed File", "offset": 0, "bytes": b"BZh"},
    {"name": "XZ Compressed File", "offset": 0, "bytes": b"\xfd7zXZ\x00"},
    {"name": "SQLite 3 Database", "offset": 0, "bytes": b"SQLite format 3\x00"},
    {"name": "ELF Executable / Library", "offset": 0, "bytes": b"\x7fELF"},
    {"name": "Java Class File", "offset": 0, "bytes": b"\xca\xfe\xba\xbe"},
    {"name": "Mach-O 32-bit (Big Endian)", "offset": 0, "bytes": b"\xfe\xed\xfa\xce"},
    {"name": "Mach-O 32-bit (Little Endian)", "offset": 0, "bytes": b"\xce\xfa\xed\xfe"},
    {"name": "Mach-O 64-bit (Big Endian)", "offset": 0, "bytes": b"\xfe\xed\xfa\xcf"},
    {"name": "Mach-O 64-bit (Little Endian)", "offset": 0, "bytes": b"\xcf\xfa\xed\xfe"},
    {"name": "Windows / DOS Executable (MZ)", "offset": 0, "bytes": b"MZ"},
    {"name": "WebP Image", "offset": 8, "bytes": b"WEBP"},
    {"name": "POSIX TAR Archive", "offset": 257, "bytes": b"ustar"},
]

def detect_signatures(data: bytes) -> List[Dict[str, Any]]:
    """Return all matching signatures for the given binary payload."""
    matches = []
    for sig in SIGNATURES:
        off = sig["offset"]
        pattern = sig["bytes"]
        if len(data) >= off + len(pattern):
            if data[off:off + len(pattern)] == pattern:
                matches.append({
                    "name": sig["name"],
                    "offset": off,
                    "hex": pattern.hex(" ").upper()
                })
    return matches
