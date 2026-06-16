"""
portfolio.py — Portfolio Intelligence

Allocates capital across strategy signals based on expected return and confidence.
"""

from dataclasses import dataclass, field
from typing import Any
from .optimizer import StrategySignal


@dataclass
class PortfolioAllocation:
    """Single allocation recommendation."""
    strategy_id: str
    weight: float
    expected_pnl: float
    risk: float
    rationale: str = ""


@dataclass
class Portfolio:
    """Full portfolio with metadata."""
    allocations: list[PortfolioAllocation] = field(default_factory=list)
    diversification_score: float = 0.0


class PortfolioIntelligence:
    """
    Given strategy signals, compute optimal capital allocation.

    Rules:
      - Only allocate to positive expected PnL signals
      - Weight proportional to (expected_pnl * confidence)
      - Higher confidence = lower risk
      - Diversification penalty for over-concentration
    """

    def allocate(self, signals: list[StrategySignal]) -> Portfolio:
        """
        Compute allocation across all signals.

        Args:
            signals: from StrategyOptimizer.extract()

        Returns:
            Portfolio with allocations + metadata
        """
        # Filter to positive signals with confidence
        candidates = [s for s in signals if s.expected_pnl > 0]

        if not candidates:
            return Portfolio(allocations=[], diversification_score=1.0)

        # Compute raw scores
        total_score = 0.0
        scored = []
        for s in candidates:
            score = max(s.expected_pnl, 0) * s.confidence
            scored.append((s, score))
            total_score += score

        # Normalize to weights
        allocations = []
        for s, score in scored:
            weight = score / max(total_score, 1e-9)
            risk = 1.0 - s.confidence
            rationale_parts = []
            if s.recommendation == "PREFER":
                rationale_parts.append(f"positive PnL ({s.expected_pnl:+.4f})")
            if s.confidence > 0.5:
                rationale_parts.append(f"high confidence ({s.confidence:.0%})")
            rationale = ", ".join(rationale_parts) if rationale_parts else "default"

            allocations.append(PortfolioAllocation(
                strategy_id=s.pattern_id,
                weight=round(weight, 4),
                expected_pnl=s.expected_pnl,
                risk=round(risk, 3),
                rationale=rationale,
            ))

        # Diversification: 1 - HHI (Herfindahl index)
        hhi = sum(a.weight ** 2 for a in allocations)
        diversification = round(1.0 - hhi, 4)

        return Portfolio(
            allocations=allocations,
            diversification_score=diversification,
        )
