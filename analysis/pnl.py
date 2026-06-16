"""
pnl.py — PnL Causal Attribution Engine

Answers: "Which decision caused this profit or loss?"
Walks the trace graph backward from each trade to attribute PnL.
"""

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class PnLContribution:
    """One node's contribution to PnL."""
    trace_id: str
    node_id: str
    layer: str
    event_type: str
    pnl: float
    weight: float
    contribution_type: str = "causal"  # direct / indirect / noise


@dataclass
class PnLReport:
    """Full attribution report for one trace."""
    trace_id: str
    total_pnl: float
    contributions: list[PnLContribution] = field(default_factory=list)


class PnLAnalyzer:
    """
    Attributions for execution results.
    Not yet linked to live Binance data—computes structural PnL.
    """

    def analyze(self, trace_map: dict[str, list]) -> list[PnLReport]:
        """
        Compute attribution for every trace with L3 execute events.

        Args:
            trace_map: {trace_id: [TraceEvent, ...]}

        Returns:
            list of PnLReport across all traces
        """
        reports = []

        for trace_id, events in trace_map.items():
            # Find the L3 execute event (if any)
            execute_event = None
            # Also get the L1 input event for original payload
            l1_input_payload = None
            for e in events:
                if e.layer == "L1" and e.event_type == "input":
                    l1_input_payload = e.payload
                if e.layer == "L3" and e.event_type == "execute":
                    execute_event = e

            if not execute_event:
                continue

            # Extract PnL: prefer original L1 input payload
            pnl_extracted = 0.0
            if isinstance(l1_input_payload, dict):
                pnl_extracted = float(l1_input_payload.get("pnl", 0.0))
            elif isinstance(l1_input_payload, (int, float)):
                pnl_extracted = float(l1_input_payload)

            total_pnl = float(pnl_extracted)

            # Distribute PnL across the trace chain with weights
            total_events = len(events)
            contributions = []
            layer_weights = {"L1": 0.10, "L2": 0.20, "L3": 0.70}

            for idx, e in enumerate(events):
                base_weight = layer_weights.get(e.layer, 0.10)
                # Input events get smaller weight, execution gets most
                position_factor = 1.0 - (0.5 * (idx / max(total_events - 1, 1)))
                weight = base_weight * position_factor

                if total_events > 0:
                    # Normalize so weights sum to 1.0
                    sum_weights = sum(
                        layer_weights.get(ev.layer, 0.10) *
                        (1.0 - 0.5 * (i / max(total_events - 1, 1)))
                        for i, ev in enumerate(events)
                    )
                    if sum_weights > 0:
                        weight = weight / sum_weights

                node_id = f"{trace_id}_{e.layer}_{e.event_type}_{idx}"
                contributions.append(PnLContribution(
                    trace_id=trace_id,
                    node_id=node_id,
                    layer=e.layer,
                    event_type=e.event_type,
                    pnl=round(total_pnl * weight, 4),
                    weight=round(weight, 4),
                    contribution_type="direct" if e.layer == "L3" else "indirect",
                ))

            reports.append(PnLReport(
                trace_id=trace_id,
                total_pnl=total_pnl,
                contributions=contributions,
            ))

        return reports
