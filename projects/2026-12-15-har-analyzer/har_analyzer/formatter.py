"""CLI formatting utilities for tables, units, and waterfall charts."""
from typing import List
from har_analyzer.models import HarEntry, SummaryReport


def format_bytes(num_bytes: int) -> str:
    """Format byte counts into human readable units (B, KB, MB, GB)."""
    val = float(num_bytes)
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if abs(val) < 1024.0 or unit == "TB":
            if unit == "B":
                return f"{int(val)} B"
            return f"{val:.2f} {unit}"
        val /= 1024.0
    return f"{num_bytes} B"


def format_ms(ms: float) -> str:
    """Format milliseconds nicely."""
    if ms >= 1000.0:
        return f"{ms / 1000.0:.2f} s"
    return f"{ms:.1f} ms"


def truncate_str(text: str, length: int) -> str:
    """Truncate string with an ellipsis if it exceeds specified length."""
    if len(text) <= length:
        return text
    return text[: max(0, length - 3)] + "..."


def format_summary(report: SummaryReport) -> str:
    """Render the overview summary block."""
    lines = []
    lines.append("=== HAR PERFORMANCE SUMMARY ===")
    lines.append(f"Total Requests:       {report.total_requests}")
    lines.append(f"Wall Clock Duration:  {format_ms(report.wall_clock_time_ms)}")
    lines.append(
        f"Data Transferred:     {format_bytes(report.total_transferred_bytes)} "
        f"(Uncompressed: {format_bytes(report.total_uncompressed_bytes)})"
    )
    lines.append("")
    lines.append("Latency Percentiles:")
    lines.append(f"  Average:            {format_ms(report.avg_time_ms)}")
    lines.append(f"  50th % (Median):    {format_ms(report.p50_time_ms)}")
    lines.append(f"  90th %:             {format_ms(report.p90_time_ms)}")
    lines.append(f"  95th %:             {format_ms(report.p95_time_ms)}")
    lines.append(f"  99th %:             {format_ms(report.p99_time_ms)}")
    lines.append("")

    # Status code summary
    lines.append("HTTP Status Codes:")
    sorted_statuses = sorted(report.status_counts.keys())
    status_strs = [f"{k}: {report.status_counts[k]}" for k in sorted_statuses]
    lines.append("  " + ", ".join(status_strs) if status_strs else "  None")
    lines.append("")

    # Content Type Distribution
    lines.append("Content Types:")
    lines.append(f"  {'Category':<10} {'Requests':<10} {'Size':<12}")
    lines.append(f"  {'-'*10} {'-'*10} {'-'*12}")
    for m in report.mime_stats:
        lines.append(f"  {m.category:<10} {m.count:<10} {format_bytes(m.bytes):<12}")
    lines.append("")
    return "\n".join(lines)


def format_domains(report: SummaryReport, limit: int = 15) -> str:
    """Render domains breakdown table."""
    lines = [f"=== TOP DOMAINS (Showing up to {limit}) ==="]
    lines.append(f"{'Domain':<36} {'Requests':<10} {'Bytes':<12} {'Avg Latency':<12}")
    lines.append(f"{'='*36} {'='*10} {'='*12} {'='*12}")
    for d in report.domain_stats[:limit]:
        dom = truncate_str(d.domain, 34)
        lines.append(f"{dom:<36} {d.count:<10} {format_bytes(d.bytes):<12} {format_ms(d.avg_time_ms):<12}")
    return "\n".join(lines)


def format_entries_table(title: str, entries: List[HarEntry]) -> str:
    """Render a list of entries (e.g. slowest or largest) in tabular format."""
    lines = [f"=== {title} ==="]
    lines.append(f"{'Method':<7} {'Status':<7} {'Time':<10} {'Size':<10} {'URL'}")
    lines.append(f"{'='*7} {'='*7} {'='*10} {'='*10} {'='*40}")
    for e in entries:
        short_url = truncate_str(e.url, 60)
        lines.append(
            f"{e.method:<7} {e.status:<7} {format_ms(e.time_ms):<10} "
            f"{format_bytes(e.transferred_bytes):<10} {short_url}"
        )
    return "\n".join(lines)


def format_waterfall(entries: List[HarEntry], limit: int = 25, width: int = 35) -> str:
    """Render an ASCII waterfall / timeline visualization."""
    if not entries:
        return "No entries available for waterfall timeline."

    subset = entries[:limit]
    earliest = min(e.started_at.timestamp() * 1000.0 for e in subset)
    latest = max(e.started_at.timestamp() * 1000.0 + e.time_ms for e in subset)
    total_span = max(1.0, latest - earliest)

    lines = [f"=== WATERFALL TIMELINE (First {len(subset)} requests, Total Span: {format_ms(total_span)}) ==="]
    lines.append(f"{'Method':<6} {'Status':<7} {'Time':<9} {'Timeline [' + '='*width + ']'}")
    lines.append(f"{'='*6} {'='*7} {'='*9} {'='*(width + 12)}")

    for e in subset:
        entry_start = e.started_at.timestamp() * 1000.0
        rel_start = max(0.0, entry_start - earliest)
        offset = int((rel_start / total_span) * width)
        offset = min(offset, width - 1)

        bar_len = max(1, int((e.time_ms / total_span) * width))
        if offset + bar_len > width:
            bar_len = width - offset

        bar = (" " * offset) + ("■" * bar_len) + (" " * (width - offset - bar_len))
        lines.append(f"{e.method:<6} {e.status:<7} {format_ms(e.time_ms):<9} [{bar}] {truncate_str(e.url, 40)}")

    return "\n".join(lines)
