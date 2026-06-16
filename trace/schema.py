"""
schema.py — Trace Event Data Model

統一 trace 格式，跨 L1/L2/L3 通用。
"""

from dataclasses import dataclass, field
from typing import Any, Optional
import time


@dataclass
class TraceEvent:
    """單筆 trace 事件。"""
    trace_id: str
    layer: str          # L1 / L2 / L3
    event_type: str     # input / classify / ledger / execute
    payload: Any
    timestamp: float = field(default_factory=time.time)


@dataclass
class Trace:
    """完整 trace chain：input → classify → ledger → execute"""
    trace_id: str
    events: list[TraceEvent] = field(default_factory=list)
