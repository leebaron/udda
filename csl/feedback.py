"""
feedback.py — Strategy Feedback Loop

The critical closing step: writes strategy update signals back to the ledger.
Not execution control — a strategy-weight suggestion recorded as a ledger event.
"""

from dataclasses import dataclass, field
from typing import Any
from .risk import RiskProfile
import json
import os


@dataclass
class StrategySignalEvent:
    """One strategy update signal, recorded to ledger."""
    strategy_id: str
    new_weight: float
    risk_cap: float
    expected_return: float
    event_type: str = "strategy_update_signal"


class StrategyFeedbackLoop:
    """
    Closes the loop: writes strategy weight suggestions to the ledger.

    The ledger is the system's truth source — writing a strategy signal
    does NOT change execution. It creates an observable audit trail
    that a downstream process (human or automated) can act on.
    """

    def __init__(self, ledger_path: str = ""):
        self.ledger_path = ledger_path or os.path.join(
            os.path.dirname(__file__), "..", "l2", "strategy_signals.jsonl"
        )

    def update_weights(self, profiles: list[RiskProfile]) -> list[StrategySignalEvent]:
        """Write strategy signals to ledger file."""
        signals = []
        for p in profiles:
            if p.exposure > 0 or p.recommendation != "HOLD":
                signal = StrategySignalEvent(
                    strategy_id=p.strategy_id,
                    new_weight=p.exposure,
                    risk_cap=p.max_drawdown,
                    expected_return=p.expected_return,
                )
                signals.append(signal)
                self._write_signal(signal)
        return signals

    def _write_signal(self, signal: StrategySignalEvent):
        """Append one signal to the ledger."""
        entry = {
            "type": signal.event_type,
            "strategy_id": signal.strategy_id,
            "new_weight": signal.new_weight,
            "risk_cap": signal.risk_cap,
            "expected_return": signal.expected_return,
        }
        os.makedirs(os.path.dirname(self.ledger_path), exist_ok=True)
        with open(self.ledger_path, "a") as f:
            f.write(json.dumps(entry) + "\n")
