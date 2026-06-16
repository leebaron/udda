"""
collector.py — Trace Event Collector

全系統埋點。收集 L1→L2→L3 所有事件。
唯一全域 collector 實例由 trace_manager 管理。
"""

import uuid
from typing import Any, Optional
from .schema import TraceEvent


class TraceCollector:
    """
    Trace 事件收集器。singleton。

    用法：
        trace_manager.emit("L1", "input", payload)
        trace_manager.emit("L2", "classify", decision)
        trace_manager.emit("L3", "execute", result)
    """

    def __init__(self):
        self.buffer: list[TraceEvent] = []

    def emit(self,
             layer: str,
             event_type: str,
             payload: Any,
             trace_id: Optional[str] = None):
        """
        Emit a trace event.

        Args:
            layer: L1 / L2 / L3
            event_type: input / classify / ledger / execute
            payload: event data
            trace_id: optional, auto-generated if None
        """
        if trace_id is None:
            trace_id = uuid.uuid4().hex[:12]

        event = TraceEvent(
            trace_id=trace_id,
            layer=layer,
            event_type=event_type,
            payload=payload,
        )
        self.buffer.append(event)

    def flush(self) -> list[TraceEvent]:
        """Return and clear buffer."""
        events = self.buffer[:]
        self.buffer.clear()
        return events

    def peek(self) -> list[TraceEvent]:
        """Return buffer without clearing."""
        return self.buffer[:]

    def count(self) -> int:
        return len(self.buffer)


# Singleton
trace_manager = TraceCollector()
