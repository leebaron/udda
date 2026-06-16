"""
optimizer.py — Strategy Optimizer

Extracts winning/losing decision patterns from PnL attribution history.
Answers: "Which decision patterns drive profit?"
"""

from dataclasses import dataclass, field
from typing import Any
from analysis.pnl import PnLReport


@dataclass
class StrategySignal:
    """One extractable strategy signal from history."""
    pattern_id: str
    layer: str
    event_type: str
    expected_pnl: float
    confidence: float
    sample_count: int
    feature_signature: dict

    @property
    def recommendation(self) -> str:
        if self.expected_pnl > 0 and self.confidence > 0.5:
            return "PREFER"
        elif self.expected_pnl < -0.5:
            return "AVOID"
        return "MONITOR"


class StrategyOptimizer:
    """
    Analyzes PnL contributions to identify profitable patterns.

    Pure computation: no state mutation, no control output.
    """

    def extract(self, pnl_reports: list[PnLReport]) -> list[StrategySignal]:
        """
        Aggregate PnL contributions by (layer, event_type) pattern.

        Args:
            pnl_reports: output of PnLAnalyzer.analyze()

        Returns:
            list of StrategySignal sorted by expected_pnl descending
        """
        patterns: dict[str, dict] = {}

        for report in pnl_reports:
            for c in report.contributions:
                key = f"{c.layer}/{c.event_type}"
                if key not in patterns:
                    patterns[key] = {
                        "pnl": 0.0,
                        "count": 0,
                        "layer": c.layer,
                        "event_type": c.event_type,
                    }
                patterns[key]["pnl"] += c.pnl
                patterns[key]["count"] += 1

        signals = []
        for key, data in patterns.items():
            total_pnl = data["pnl"]
            count = data["count"]
            expected = total_pnl / max(count, 1)
            confidence = min(count / 5.0, 1.0)  # saturating at 5 samples
            signals.append(StrategySignal(
                pattern_id=key,
                layer=data["layer"],
                event_type=data["event_type"],
                expected_pnl=round(expected, 4),
                confidence=round(confidence, 3),
                sample_count=count,
                feature_signature={"layer": data["layer"], "type": data["event_type"]},
            ))

        signals.sort(key=lambda s: s.expected_pnl, reverse=True)
        return signals
