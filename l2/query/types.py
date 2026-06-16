"""
types.py — Ledger Event Schema

Uniform event format for L2 query system.
Read-only model — never writes to ledger.
"""

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class LedgerEvent:
    """Single ledger event, parsed from JSONL."""
    event_id: str
    timestamp: int
    input_hash: str
    decision: str   # approved / observation_only / quarantined / ci_rejected
    gate_id: str
    layer: str = ""
    result_hash: Optional[str] = None
    env: dict = field(default_factory=dict)
    source_tag: Optional[str] = None
    raw: Optional[dict] = None  # original JSON line
