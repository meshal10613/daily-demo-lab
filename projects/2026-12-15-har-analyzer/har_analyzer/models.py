"""Data models for HAR entries and analysis results."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional


@dataclass
class HarTimings:
    blocked: float = 0.0
    dns: float = 0.0
    connect: float = 0.0
    ssl: float = 0.0
    send: float = 0.0
    wait: float = 0.0
    receive: float = 0.0


@dataclass
class HarEntry:
    started_at: datetime
    time_ms: float
    method: str
    url: str
    domain: str
    status: int
    status_text: str
    mime_type: str
    category: str
    transferred_bytes: int
    uncompressed_bytes: int
    timings: HarTimings


@dataclass
class MimeStat:
    category: str
    count: int = 0
    bytes: int = 0


@dataclass
class DomainStat:
    domain: str
    count: int = 0
    bytes: int = 0
    total_time_ms: float = 0.0

    @property
    def avg_time_ms(self) -> float:
        return (self.total_time_ms / self.count) if self.count > 0 else 0.0


@dataclass
class SummaryReport:
    total_requests: int = 0
    status_counts: Dict[str, int] = field(default_factory=dict)
    total_transferred_bytes: int = 0
    total_uncompressed_bytes: int = 0
    wall_clock_time_ms: float = 0.0
    avg_time_ms: float = 0.0
    p50_time_ms: float = 0.0
    p90_time_ms: float = 0.0
    p95_time_ms: float = 0.0
    p99_time_ms: float = 0.0
    mime_stats: List[MimeStat] = field(default_factory=list)
    domain_stats: List[DomainStat] = field(default_factory=list)
    slowest_entries: List[HarEntry] = field(default_factory=list)
    largest_entries: List[HarEntry] = field(default_factory=list)
