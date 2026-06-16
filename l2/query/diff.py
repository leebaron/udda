"""
diff.py — Drift / Diff Engine

Detects inconsistencies in the ledger:
- Decision drift (same input, different decisions)
- Missing gate entries
- Layer transition anomalies
"""

from typing import Any
from .types import LedgerEvent


class DriftDetector:
    """
    Scans ledger for drift patterns.

    Pure read: no writes, no alerts — only detection.
    """

    def detect_decision_drift(self, events: list[LedgerEvent]) -> dict:
        """
        Find input hashes that received different decisions over time.

        Returns: {input_hash: [decision1, decision2, ...]}
        """
        groups: dict[str, list[str]] = {}
        for e in events:
            key = e.input_hash
            groups.setdefault(key, []).append(e.decision)

        drift = {}
        for key, decisions in groups.items():
            unique = list(set(decisions))
            if len(unique) > 1:
                drift[key] = {
                    "decisions": unique,
                    "count": len(decisions),
                    "volatile": True,
                }
        return drift

    def detect_missing_gate(self, events: list[LedgerEvent]) -> list[LedgerEvent]:
        """Find events without a proper gate_id."""
        return [e for e in events if not e.gate_id or e.gate_id in ("unknown", "none")]

    def detect_unknown_decision(self, events: list[LedgerEvent]) -> list[LedgerEvent]:
        """Find events with unrecognized decisions."""
        known = {"approved", "observation_only", "quarantined", "ci_rejected", "observed", "rejected", "unknown"}
        return [e for e in events if e.decision not in known]

    def detect_layer_skip(self, events: list[LedgerEvent]) -> list[dict]:
        """
        Find traces where a layer is skipped (e.g. L1→L3 without L2).
        Only meaningful if events share the same input_hash.
        """
        groups: dict[str, list[LedgerEvent]] = {}
        for e in events:
            if e.input_hash:
                groups.setdefault(e.input_hash, []).append(e)

        anomalies = []
        for input_hash, group in groups.items():
            layers = [e.layer for e in group if e.layer]
            if "L1" in layers and "L3" in layers and "L2" not in layers:
                anomalies.append({
                    "input_hash": input_hash,
                    "event_ids": [e.event_id for e in group],
                    "layers": layers,
                    "anomaly": "layer_skip_L1_L3_no_L2",
                })
        return anomalies
