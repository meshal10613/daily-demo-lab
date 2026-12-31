"""Core binary analysis, entropy calculation, formatting, and search logic."""

import math
from collections import Counter
from typing import List, Dict, Any, Tuple, Optional
from hex_lens.signatures import detect_signatures


def calculate_entropy(data: bytes) -> float:
    """Calculate Shannon entropy in bits per byte (0.0 to 8.0)."""
    if not data:
        return 0.0
    counts = Counter(data)
    total = len(data)
    entropy = 0.0
    for count in counts.values():
        p = count / total
        entropy -= p * math.log2(p)
    return round(entropy, 4)


def analyze_binary(data: bytes) -> Dict[str, Any]:
    """Perform comprehensive statistical analysis of a binary buffer."""
    size = len(data)
    if size == 0:
        return {
            "size_bytes": 0,
            "entropy": 0.0,
            "entropy_category": "Empty",
            "null_bytes": 0,
            "null_ratio": 0.0,
            "printable_bytes": 0,
            "printable_ratio": 0.0,
            "top_bytes": [],
            "signatures": []
        }

    counts = Counter(data)
    entropy = calculate_entropy(data)
    null_count = counts.get(0, 0)
    printable_count = sum(1 for b in data if 32 <= b <= 126 or b in (9, 10, 13))

    # Determine qualitative entropy category
    if entropy < 1.0:
        category = "Very Low (Highly uniform or sparse)"
    elif entropy < 4.5:
        category = "Low (Structured plaintext or simple code)"
    elif entropy < 7.2:
        category = "Moderate (Structured binary / compiled executable)"
    elif entropy < 7.9:
        category = "High (Compressed / Encrypted payload candidate)"
    else:
        category = "Very High (Strongly encrypted or uniformly random)"

    top_bytes = [
        {
            "byte": f"0x{b:02X}",
            "char": chr(b) if (32 <= b <= 126) else ".",
            "count": count,
            "frequency": round((count / size) * 100, 2)
        }
        for b, count in counts.most_common(5)
    ]

    return {
        "size_bytes": size,
        "entropy": entropy,
        "entropy_category": category,
        "null_bytes": null_count,
        "null_ratio": round((null_count / size) * 100, 2),
        "printable_bytes": printable_count,
        "printable_ratio": round((printable_count / size) * 100, 2),
        "top_bytes": top_bytes,
        "signatures": detect_signatures(data)
    }


def format_hexdump(
    data: bytes,
    offset: int = 0,
    length: Optional[int] = None,
    width: int = 16,
    group_size: int = 1
) -> str:
    """Render canonical hex and ASCII dump."""
    if width <= 0:
        width = 16
    if group_size <= 0:
        group_size = 1

    start = max(0, offset)
    end = len(data) if length is None else min(len(data), start + length)
    sliced = data[start:end]

    lines = []
    for line_idx in range(0, len(sliced), width):
        chunk = sliced[line_idx:line_idx + width]
        current_addr = start + line_idx
        
        # Hex part with grouping
        hex_parts = []
        for g_idx in range(0, len(chunk), group_size):
            group = chunk[g_idx:g_idx + group_size]
            hex_parts.append(group.hex().upper())
        
        # Calculate expected total hex characters and spaces for alignment
        hex_str = " ".join(hex_parts)
        expected_hex_len = (width * 2) + ((width + group_size - 1) // group_size - 1)
        hex_aligned = hex_str.ljust(expected_hex_len)

        # ASCII representation
        ascii_str = "".join(chr(b) if 32 <= b <= 126 else "." for b in chunk)

        lines.append(f"{current_addr:08X}  {hex_aligned}  |{ascii_str}|")

    return "\n".join(lines)


def extract_strings(data: bytes, min_len: int = 4) -> List[Dict[str, Any]]:
    """Extract printable sequences of bytes of length >= min_len."""
    if min_len <= 0:
        min_len = 4
    results = []
    current_start = None
    current_chars = []

    for idx, b in enumerate(data):
        # ASCII printable + tab
        if 32 <= b <= 126 or b == 9:
            if current_start is None:
                current_start = idx
            current_chars.append(chr(b))
        else:
            if current_start is not None and len(current_chars) >= min_len:
                results.append({
                    "offset": current_start,
                    "offset_hex": f"0x{current_start:X}",
                    "length": len(current_chars),
                    "value": "".join(current_chars)
                })
            current_start = None
            current_chars = []

    if current_start is not None and len(current_chars) >= min_len:
        results.append({
            "offset": current_start,
            "offset_hex": f"0x{current_start:X}",
            "length": len(current_chars),
            "value": "".join(current_chars)
        })

    return results


def search_pattern(data: bytes, pattern: bytes, max_matches: int = 50) -> List[Dict[str, Any]]:
    """Search for byte sequence occurrences."""
    if not pattern or not data:
        return []

    matches = []
    idx = 0
    p_len = len(pattern)

    while idx <= len(data) - p_len and len(matches) < max_matches:
        found = data.find(pattern, idx)
        if found == -1:
            break
        # Context: up to 8 bytes before and after
        ctx_start = max(0, found - 8)
        ctx_end = min(len(data), found + p_len + 8)
        context_bytes = data[ctx_start:ctx_end]
        matches.append({
            "offset": found,
            "offset_hex": f"0x{found:X}",
            "context_hex": context_bytes.hex(" ").upper(),
            "context_ascii": "".join(chr(b) if 32 <= b <= 126 else "." for b in context_bytes)
        })
        idx = found + 1

    return matches


def binary_diff(data1: bytes, data2: bytes, max_diffs: int = 100) -> Dict[str, Any]:
    """Compare two byte buffers and record position differences."""
    len1, len2 = len(data1), len(data2)
    max_len = max(len1, len2)
    diffs = []
    mismatch_count = 0

    for i in range(max_len):
        b1 = data1[i] if i < len1 else None
        b2 = data2[i] if i < len2 else None
        if b1 != b2:
            mismatch_count += 1
            if len(diffs) < max_diffs:
                diffs.append({
                    "offset": i,
                    "offset_hex": f"0x{i:X}",
                    "byte1": f"0x{b1:02X}" if b1 is not None else "<EOF>",
                    "byte2": f"0x{b2:02X}" if b2 is not None else "<EOF>",
                    "char1": (chr(b1) if (b1 is not None and 32 <= b1 <= 126) else "."),
                    "char2": (chr(b2) if (b2 is not None and 32 <= b2 <= 126) else ".")
                })

    return {
        "length1": len1,
        "length2": len2,
        "identical": (data1 == data2),
        "total_mismatches": mismatch_count,
        "differences": diffs
    }
