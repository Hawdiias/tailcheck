"""Provenance tracking: every figure in a memo cites its source.

Each data fetch registers a source (label, endpoint, UTC timestamp) and gets
a short marker like ``[S1]``. Memo lines append the marker next to the
figures they present, and a sources table at the end of the memo maps each
marker back to the exact endpoint and fetch time.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class Source:
    marker: str
    label: str
    endpoint: str
    fetched_at: str


@dataclass
class SourceLog:
    sources: list[Source] = field(default_factory=list)
    _by_key: dict[str, str] = field(default_factory=dict)

    def add(self, label: str, endpoint: str) -> str:
        """Register a fetch and return its citation marker (deduplicated)."""
        key = f"{label}|{endpoint}"
        if key in self._by_key:
            return self._by_key[key]
        marker = f"S{len(self.sources) + 1}"
        self.sources.append(
            Source(marker=marker, label=label, endpoint=endpoint, fetched_at=utcnow_iso())
        )
        self._by_key[key] = marker
        return marker

    def render_table(self) -> str:
        lines = ["| ID | Source | Endpoint | Fetched (UTC) |", "|---|---|---|---|"]
        for s in self.sources:
            lines.append(f"| {s.marker} | {s.label} | `{s.endpoint}` | {s.fetched_at} |")
        return "\n".join(lines)
