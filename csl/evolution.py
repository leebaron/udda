"""
evolution.py — Strategy Evolution Engine (A + C merged)

Combines Strategy Signals (from PnL attribution) with Anomaly data
to produce a genome population: each genome = one strategy candidate.
"""

from dataclasses import dataclass, field
from typing import Any
from sil.optimizer import StrategySignal
from analysis.anomaly import Anomaly


@dataclass
class StrategyGenome:
    """One evolved strategy candidate."""
    id: str
    signal_pattern: dict
    expected_return: float
    risk: float
    fitness: float
    source: str  # "historical" | "mutation"
    sample_count: int = 0


class StrategyEvolutionEngine:
    """
    Evolves strategy candidates from:
    - Historical PnL patterns (positive/negative signals)
    - Anomaly mutations (problems to investigate)

    Pure computation: no state mutation, no execution control.
    """

    def evolve(self,
               signals: list[StrategySignal],
               anomalies: list[Anomaly]) -> list[StrategyGenome]:
        """Produce genome population from signals + anomalies."""
        genomes = []

        # From signals: historical patterns
        for s in signals:
            fitness = round(s.expected_pnl * s.confidence, 4)
            if fitness != 0:
                genomes.append(StrategyGenome(
                    id=s.pattern_id,
                    signal_pattern=s.feature_signature,
                    expected_return=s.expected_pnl,
                    risk=round(1.0 - s.confidence, 3),
                    fitness=fitness,
                    source="historical",
                    sample_count=s.sample_count,
                ))

        # From anomalies: mutation candidates (negatives to avoid)
        for a in anomalies:
            mutation_id = f"mutation_{a.layer}_{a.event_type}"
            risk = {"high": 1.0, "medium": 0.6, "low": 0.3}.get(a.risk, 0.5)
            genomes.append(StrategyGenome(
                id=mutation_id,
                signal_pattern={"layer": a.layer, "event_type": a.event_type, "anomaly": True},
                expected_return=-0.5,  # penalized
                risk=risk,
                fitness=-0.5 * risk,
                source="mutation",
            ))

        # Sort by fitness descending
        genomes.sort(key=lambda g: g.fitness, reverse=True)
        return genomes
