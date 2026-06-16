"""
risk.py — Portfolio Risk Engine (B)

Computes exposure and max drawdown for each strategy genome.
Not a capital allocator — an exposure controller.
"""

from dataclasses import dataclass, field
from typing import Any
from .evolution import StrategyGenome


@dataclass
class RiskProfile:
    """One strategy's risk profile."""
    strategy_id: str
    exposure: float
    max_drawdown: float
    risk: float
    expected_return: float
    recommendation: str = "HOLD"  # HOLD / REDUCE / AVOID


class RiskEngine:
    """
    Computes risk-adjusted exposures.

    Rules:
      - Only allocate to positive-fitness genomes
      - Exposure proportional to fitness (normalized)
      - Max drawdown = genome risk (higher risk = higher drawdown cap)
      - Negative fitness genomes get REDUCE/AVOID recommendations
    """

    def compute(self, genomes: list[StrategyGenome]) -> list[RiskProfile]:
        """Compute risk profiles for all genomes."""
        if not genomes:
            return []

        # Positive fitness pool
        positive_genomes = [g for g in genomes if g.fitness > 0]
        total_fitness = sum(g.fitness for g in positive_genomes)

        profiles = []
        for g in genomes:
            # Default: zero exposure
            exposure, recommendation = 0.0, "AVOID"
            max_drawdown = g.risk

            if g.fitness > 0 and total_fitness > 0:
                exposure = round(g.fitness / total_fitness, 4)
                recommendation = "HOLD"
            elif g.fitness > 0 and total_fitness == 0:
                exposure = 0.0
                recommendation = "MONITOR"

            profiles.append(RiskProfile(
                strategy_id=g.id,
                exposure=exposure,
                max_drawdown=max_drawdown,
                risk=g.risk,
                expected_return=g.expected_return,
                recommendation=recommendation,
            ))

        # Sort by exposure descending
        profiles.sort(key=lambda p: p.exposure, reverse=True)
        return profiles
