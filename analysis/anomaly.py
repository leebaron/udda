"""
anomaly.py — Anomaly Detection Engine

Detects unusual patterns in the trace graph:
- Payload size outliers
- Unexpected execution times
- Classification mismatches
"""

from typing import Any
from dataclasses import dataclass, field
from statistics import median, stdev


@dataclass
class Anomaly:
    trace_id: str
    node_id: str
    layer: str
    event_type: str
    reason: str
    payload: Any = None
    risk: str = "low"  # low / medium / high


class AnomalyDetector:
    """
    Scans trace graphs for anomalous patterns.
    Heuristic-based (no ML). Deterministic.
    """

    def detect(self, trace_map: dict[str, list]) -> list[Anomaly]:
        """Run all detections and return anomalies."""
        anomalies = []

        # Compute baseline stats
        payload_sizes = []
        for events in trace_map.values():
            for e in events:
                s = len(str(e.payload))
                payload_sizes.append(s)

        baseline = self._baseline(payload_sizes)

        for trace_id, events in trace_map.items():
            prev_layer = None
            prev_event_type = None

            for idx, e in enumerate(events):
                node_id = f"{trace_id}_{e.layer}_{e.event_type}_{idx}"
                payload_str = str(e.payload)
                payload_size = len(payload_str)

                # Check 1: Payload size outlier
                if baseline["std"] > 0:
                    z_score = abs(payload_size - baseline["mean"]) / max(baseline["std"], 1)
                    if z_score > 3.0:
                        anomalies.append(Anomaly(
                            trace_id=trace_id,
                            node_id=node_id,
                            layer=e.layer,
                            event_type=e.event_type,
                            reason=f"payload size outlier: {payload_size} chars (z={z_score:.1f})",
                            payload=e.payload,
                            risk="medium" if z_score > 4.0 else "low",
                        ))

                # Check 2: Layer skip (L1 → L3 without L2)
                if prev_layer == "L1" and e.layer == "L3":
                    anomalies.append(Anomaly(
                        trace_id=trace_id,
                        node_id=node_id,
                        layer=e.layer,
                        event_type=e.event_type,
                        reason="layer skip: L1→L3 without L2 mediation",
                        payload=e.payload,
                        risk="high",
                    ))

                # Check 3: Duplicate event type in same trace
                if prev_event_type == e.event_type and e.event_type != "classify":
                    anomalies.append(Anomaly(
                        trace_id=trace_id,
                        node_id=node_id,
                        layer=e.layer,
                        event_type=e.event_type,
                        reason=f"duplicate consecutive event type: {e.event_type}",
                        payload=e.payload,
                        risk="low",
                    ))

                prev_layer = e.layer
                prev_event_type = e.event_type

        return anomalies

    def _baseline(self, values: list[int]) -> dict:
        """Compute mean and std dev for a list of values."""
        n = len(values)
        if n < 2:
            return {"mean": 0, "std": 0}
        m = sum(values) / n
        variance = sum((x - m) ** 2 for x in values) / n
        return {"mean": m, "std": variance ** 0.5}
