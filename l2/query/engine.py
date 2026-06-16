"""
engine.py — Ledger Query Engine (core entry)

Pure read operations on L2 ledger files.
No writes, no mutations, no state changes.
"""

import json
import os
from typing import Optional
from .types import LedgerEvent


class LedgerQueryEngine:
    """
    L2 Query Engine
    - Reads ledger.jsonl / event_store.jsonl
    - Filters by decision / gate / layer / source
    - Returns structured LedgerEvent objects
    """

    def __init__(self, ledger_path: str):
        self.ledger_path = os.path.abspath(ledger_path)

    def scan(self) -> list[LedgerEvent]:
        """Read entire ledger into memory."""
        if not os.path.exists(self.ledger_path):
            return []
        events = []
        with open(self.ledger_path, "r") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                data = json.loads(line)
                events.append(self._parse(data))
        return events

    def filter(self,
               decision: Optional[str] = None,
               gate_id: Optional[str] = None,
               layer: Optional[str] = None,
               source_tag: Optional[str] = None,
               limit: int = 0) -> list[LedgerEvent]:
        """Filter ledger by criteria."""
        events = self.scan()
        if decision:
            events = [e for e in events if e.decision == decision]
        if gate_id:
            events = [e for e in events if e.gate_id == gate_id]
        if layer:
            events = [e for e in events if e.layer == layer]
        if source_tag:
            events = [e for e in events if e.source_tag == source_tag]
        events.sort(key=lambda e: e.timestamp, reverse=True)
        if limit > 0:
            events = events[:limit]
        return events

    def get_by_event_id(self, event_id: str) -> Optional[LedgerEvent]:
        """Find single event by ID."""
        for e in self.scan():
            if e.event_id == event_id:
                return e
        return None

    def count(self) -> dict:
        """Count events by decision type."""
        events = self.scan()
        counts = {"total": len(events)}
        for e in events:
            d = e.decision or "unknown"
            counts[d] = counts.get(d, 0) + 1
        return counts

    def latest(self, n: int = 10) -> list[LedgerEvent]:
        """Return n most recent events."""
        events = self.scan()
        events.sort(key=lambda e: e.timestamp, reverse=True)
        return events[:n]

    def _parse(self, data: dict) -> LedgerEvent:
        """Parse a JSON dict into LedgerEvent."""
        return LedgerEvent(
            event_id=data.get("event_id", "unknown"),
            timestamp=data.get("timestamp", 0),
            input_hash=data.get("input_hash", ""),
            decision=data.get("decision", "unknown"),
            gate_id=data.get("gate_id", "unknown"),
            layer=data.get("layer", ""),
            result_hash=data.get("result_hash"),
            env=data.get("env", {}),
            source_tag=data.get("source_tag"),
            raw=data,
        )
