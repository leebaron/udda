"""
replay.py — CSCO Replay Player

Streams the full trace history as a time-ordered sequence.
Like watching a video of system behavior.
"""

from typing import Any, Generator


class ReplayEngine:
    """
    Replays trace events in chronological order.

    Yields stream of replay steps, one event at a time,
    sorted by timestamp across all traces.
    """

    def replay(self, trace_map: dict[str, list]) -> Generator[dict, None, None]:
        """Yield replay steps in time order."""
        # Collect all events with trace_id
        all_events = []
        for trace_id, events in trace_map.items():
            for e in events:
                all_events.append((trace_id, e))

        # Sort by timestamp
        all_events.sort(key=lambda x: x[1].timestamp)

        for trace_id, e in all_events:
            payload_str = str(e.payload)[:200] if not isinstance(e.payload, str) else e.payload[:200]
            yield {
                "trace_id": trace_id,
                "timestamp": e.timestamp,
                "layer": e.layer,
                "event_type": e.event_type,
                "payload_summary": payload_str,
            }

    def replay_trace(self, trace_id: str, trace_map: dict[str, list]) -> list[dict]:
        """Replay single trace chronologically."""
        events = trace_map.get(trace_id, [])
        events_sorted = sorted(events, key=lambda x: x.timestamp)
        steps = []
        for e in events_sorted:
            steps.append({
                "trace_id": trace_id,
                "layer": e.layer,
                "event": e.event_type,
                "payload": e.payload,
            })
        return steps

    def summary(self, trace_map: dict[str, list]) -> dict:
        """Return replay metadata summary."""
        total_events = sum(len(v) for v in trace_map.values())
        return {
            "total_traces": len(trace_map),
            "total_events": total_events,
            "layers": list(set(e.layer for events in trace_map.values() for e in events)),
            "first_timestamp": min(
                e.timestamp for events in trace_map.values() for e in events
            ) if total_events > 0 else 0,
            "last_timestamp": max(
                e.timestamp for events in trace_map.values() for e in events
            ) if total_events > 0 else 0,
        }
