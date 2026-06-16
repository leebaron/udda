"""
builder.py — Trace Chain Builder

將 Raw TraceEvent 列表組合成以 trace_id 分組的 chain。
"""

from typing import Any
from .schema import TraceEvent


class TraceBuilder:
    """
    Groups TraceEvents by trace_id and sorts by timestamp.

    build() returns:
      {
        "trace_id_1": [TraceEvent, TraceEvent, ...],
        "trace_id_2": [TraceEvent, TraceEvent, ...],
      }
      sorted chronologically within each trace.
    """

    def build(self, events: list[TraceEvent]) -> dict[str, list[TraceEvent]]:
        """Group events by trace_id, chronologically sorted."""
        grouped: dict[str, list[TraceEvent]] = {}

        for e in events:
            grouped.setdefault(e.trace_id, []).append(e)

        # Sort each trace chronologically
        for trace_id in grouped:
            grouped[trace_id].sort(key=lambda x: x.timestamp)

        return grouped

    def build_flat(self, events: list[TraceEvent]) -> list[dict]:
        """Flatten grouped traces into a list of dicts for JSON output."""
        grouped = self.build(events)
        result = []
        for trace_id, trace_events in grouped.items():
            for e in trace_events:
                result.append({
                    "trace_id": trace_id,
                    "layer": e.layer,
                    "event_type": e.event_type,
                    "timestamp": e.timestamp,
                    "payload": e.payload,
                })
        return result
