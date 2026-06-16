"""
replay.py — Ledger Replay Engine

Replays ledger events deterministically.
No side effects — simulates decisions.
"""

from typing import Any
from .types import LedgerEvent


class LedgerReplayEngine:
    """
    Replays history from ledger events.

    Pure computation: does NOT re-execute side effects.
    Returns simulated decision chain for audit/analysis.
    """

    def replay_all(self, events: list[LedgerEvent]) -> list[dict]:
        """Replay all events in chronological order."""
        sorted_events = sorted(events, key=lambda e: e.timestamp)
        return [self._replay_one(e) for e in sorted_events]

    def replay_trace(self, events: list[LedgerEvent], trace_id: str) -> list[dict]:
        """Replay events matching a trace_id (input_hash prefix)."""
        filtered = [e for e in events if e.input_hash.startswith(trace_id)]
        return self.replay_all(filtered)

    def replay_decision_chain(self, events: list[LedgerEvent]) -> dict:
        """Build decision chain summary: input → gate → decision."""
        chain = []
        for e in sorted(events, key=lambda x: x.timestamp):
            chain.append({
                "event_id": e.event_id,
                "input_hash": e.input_hash,
                "layer": e.layer,
                "decision": e.decision,
                "gate_id": e.gate_id,
            })
        return {
            "total_events": len(chain),
            "chain": chain,
        }

    def _replay_one(self, event: LedgerEvent) -> dict:
        return {
            "event_id": event.event_id,
            "timestamp": event.timestamp,
            "input_hash": event.input_hash,
            "decision": event.decision,
            "gate_id": event.gate_id,
            "simulated": True,
            "replay_timestamp": event.timestamp,
        }
