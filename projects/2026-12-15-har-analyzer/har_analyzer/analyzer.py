"""HAR analysis and statistical aggregation logic."""
from typing import Dict, List, Optional
from har_analyzer.models import DomainStat, HarEntry, MimeStat, SummaryReport


def compute_percentile(sorted_values: List[float], p: float) -> float:
    """Compute the p-th percentile from a pre-sorted list of floats using linear interpolation."""
    if not sorted_values:
        return 0.0
    if len(sorted_values) == 1:
        return sorted_values[0]
    idx = (len(sorted_values) - 1) * (p / 100.0)
    low = int(idx)
    high = low + 1
    if high >= len(sorted_values):
        return sorted_values[-1]
    weight = idx - low
    return sorted_values[low] + weight * (sorted_values[high] - sorted_values[low])


def filter_entries(
    entries: List[HarEntry],
    domain: Optional[str] = None,
    status_pattern: Optional[str] = None,
) -> List[HarEntry]:
    """Filter entries by domain substring and/or status pattern (e.g. '200', '4xx', '5xx')."""
    result = entries
    if domain:
        target = domain.lower()
        result = [e for e in result if target in e.domain.lower()]

    if status_pattern:
        pat = status_pattern.lower().strip()
        if pat.endswith("xx") and len(pat) == 3 and pat[0].isdigit():
            code_prefix = int(pat[0])
            result = [e for e in result if e.status // 100 == code_prefix]
        elif pat.isdigit():
            exact_code = int(pat)
            result = [e for e in result if e.status == exact_code]

    return result


def analyze_entries(entries: List[HarEntry], top_n: int = 10) -> SummaryReport:
    """Generate comprehensive performance, domain, and MIME analytics."""
    if not entries:
        return SummaryReport()

    status_counts: Dict[str, int] = {}
    total_transferred = 0
    total_uncompressed = 0
    durations: List[float] = []

    earliest_start = min(e.started_at for e in entries).timestamp() * 1000.0
    latest_end = max(e.started_at.timestamp() * 1000.0 + e.time_ms for e in entries)
    wall_clock_time = max(0.0, latest_end - earliest_start)

    mime_map: Dict[str, MimeStat] = {}
    domain_map: Dict[str, DomainStat] = {}

    for e in entries:
        total_transferred += e.transferred_bytes
        total_uncompressed += e.uncompressed_bytes
        durations.append(e.time_ms)

        # Status aggregation
        s_key = f"{e.status}" if e.status > 0 else "0 (Failed/Pending)"
        status_counts[s_key] = status_counts.get(s_key, 0) + 1

        # MIME aggregation
        if e.category not in mime_map:
            mime_map[e.category] = MimeStat(category=e.category)
        mime_map[e.category].count += 1
        mime_map[e.category].bytes += e.transferred_bytes

        # Domain aggregation
        if e.domain not in domain_map:
            domain_map[e.domain] = DomainStat(domain=e.domain)
        domain_map[e.domain].count += 1
        domain_map[e.domain].bytes += e.transferred_bytes
        domain_map[e.domain].total_time_ms += e.time_ms

    durations.sort()
    avg_time = sum(durations) / len(durations)
    p50 = compute_percentile(durations, 50.0)
    p90 = compute_percentile(durations, 90.0)
    p95 = compute_percentile(durations, 95.0)
    p99 = compute_percentile(durations, 99.0)

    # Sorted MIME stats by total bytes desc
    mime_list = sorted(mime_map.values(), key=lambda m: m.bytes, reverse=True)

    # Sorted Domain stats by total count desc
    domain_list = sorted(domain_map.values(), key=lambda d: d.count, reverse=True)

    # Slowest and Largest entries
    slowest = sorted(entries, key=lambda e: e.time_ms, reverse=True)[:top_n]
    largest = sorted(entries, key=lambda e: e.transferred_bytes, reverse=True)[:top_n]

    return SummaryReport(
        total_requests=len(entries),
        status_counts=status_counts,
        total_transferred_bytes=total_transferred,
        total_uncompressed_bytes=total_uncompressed,
        wall_clock_time_ms=wall_clock_time,
        avg_time_ms=avg_time,
        p50_time_ms=p50,
        p90_time_ms=p90,
        p95_time_ms=p95,
        p99_time_ms=p99,
        mime_stats=mime_list,
        domain_stats=domain_list,
        slowest_entries=slowest,
        largest_entries=largest,
    )
