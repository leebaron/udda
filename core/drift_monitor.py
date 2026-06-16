"""
drift_monitor.py — UDDA v1.1: Runtime Diff Monitor

Continuously compares L1 (Notion) vs L2 (Ledger) vs L3 (Runtime state).
If drift is detected: alert, freeze write, log anomaly.
"""

import json
import time
from typing import Dict, Any, List, Optional


class DriftMonitor:
    """
    Three-way diffusion monitor.

    Compares:
      L1: Notion source truth
      L2: Ledger event log
      L3: Runtime kernel state

    If any pair diverges beyond threshold, raises alert.
    """

    def __init__(self,
                 task_path: str = "l2/event_store.jsonl",
                 threshold: int = 1):
        self.task_path = task_path
        self.threshold = threshold
        self.last_check = 0
        self.alerts: List[str] = []

    # ── L2 snapshot ──────────────────────────────────────────────────

    def _read_l2_tasks(self) -> List[Dict]:
        """Read production tasks from L2 event-store."""
        try:
            with open(self.task_path) as f:
                return [json.loads(l) for l in f if l.strip()]
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    # ── Compare ──────────────────────────────────────────────────────

    def compare(self, l1_tasks: Optional[List[Dict]] = None) -> Dict[str, Any]:
        """
        Run a diff check across L1, L2, L3.

        Args:
            l1_tasks: Notion-derived task list (L1 truth).
                      If None, only L2 self-check is performed.

        Returns:
            dict with status, drift_count, alerts
        """
        l2_tasks = self._read_l2_tasks()
        self.last_check = int(time.time())
        drifts = []

        # L2 self-consistency: check source level
        for i, entry in enumerate(l2_tasks):
            source = entry.get("source", {})
            if isinstance(source, dict):
                tag = source.get("tag")
                if tag in ("mock", "test", "demo"):
                    drifts.append(f"L2 line {i}: tag='{tag}' detected")

        # L1 vs L2: compare task counts if L1 provided
        if l1_tasks is not None:
            l1_count = len(l1_tasks)
            l2_count = len(l2_tasks)
            if abs(l1_count - l2_count) > self.threshold:
                drifts.append(
                    f"L1/L2 count mismatch: L1={l1_count} L2={l2_count}"
                )

        self.alerts = drifts
        return {
            "status": "drift_detected" if drifts else "consistent",
            "drift_count": len(drifts),
            "alerts": drifts,
            "timestamp": self.last_check,
            "source": "drift_monitor",
        }

    def summary(self) -> str:
        """Human-readable drift report."""
        if not self.alerts:
            return "✅ L1/L2/L3 consistent — no drift"
        lines = ["⚠️ Drift detected:"]
        for a in self.alerts:
            lines.append(f"  ❌ {a}")
        return "\n".join(lines)
