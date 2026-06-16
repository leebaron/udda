"""
research.py — Auto Research Agent

Generates strategy hypotheses from anomalies and trace patterns.
"""

from dataclasses import dataclass, field
from typing import Any, Optional
from analysis.anomaly import Anomaly
from analysis.pnl import PnLReport


@dataclass
class Hypothesis:
    """One research hypothesis generated from system data."""
    hypothesis: str
    based_on: str
    risk_level: str  # low / medium / high
    validation_method: str
    confidence: float = 0.0
    related_trace: str = ""


class AutoResearchAgent:
    """
    Proposes new strategy hypotheses by combining:
    - Anomaly patterns
    - PnL attribution trends
    - Missing pattern detection
    """

    def propose(self,
                anomalies: list[Anomaly],
                pnl_reports: list[PnLReport]) -> list[Hypothesis]:
        """Generate hypotheses from system data."""
        hypotheses = []

        # From anomalies: find patterns worth investigating
        for a in anomalies:
            h = Hypothesis(
                hypothesis=f"Anomaly at {a.layer}/{a.event_type} may indicate strategy edge or flaw",
                based_on=f"{a.reason} (trace: {a.trace_id})",
                risk_level=a.risk,
                validation_method="replay simulation",
                confidence=0.3,
                related_trace=a.trace_id,
            )
            hypotheses.append(h)

        # From PnL: find layers worth optimizing
        layer_pnl: dict[str, float] = {}
        for report in pnl_reports:
            for c in report.contributions:
                layer_pnl.setdefault(c.layer, 0.0)
                layer_pnl[c.layer] += c.pnl

        if layer_pnl:
            best_layer = max(layer_pnl, key=layer_pnl.get)
            worst_layer = min(layer_pnl, key=layer_pnl.get)
            if layer_pnl[best_layer] > 0:
                hypotheses.append(Hypothesis(
                    hypothesis=f"Increase investment in {best_layer} layer decisions (PnL contribution: {layer_pnl[best_layer]:+.2f})",
                    based_on="PnL attribution across all traces",
                    risk_level="low",
                    validation_method="historical replay comparison",
                    confidence=0.6,
                ))
            if layer_pnl[worst_layer] < 0:
                hypotheses.append(Hypothesis(
                    hypothesis=f"Review or reduce {worst_layer} layer decisions (PnL contribution: {layer_pnl[worst_layer]:+.2f})",
                    based_on="PnL attribution across all traces",
                    risk_level="medium",
                    validation_method="A/B test with reduced exposure",
                    confidence=0.5,
                ))

        # Check for missing patterns
        if len(pnl_reports) < 3:
            hypotheses.append(Hypothesis(
                hypothesis="Insufficient data for reliable strategy inference",
                based_on=f"only {len(pnl_reports)} traces with execution data",
                risk_level="low",
                validation_method="collect more data",
                confidence=0.0,
            ))

        if len(hypotheses) == 0:
            hypotheses.append(Hypothesis(
                hypothesis="No anomalies or significant patterns detected — system appears stable",
                based_on="zero anomaly + zero PnL pattern signals",
                risk_level="low",
                validation_method="periodic recheck",
                confidence=0.9,
            ))

        return hypotheses
