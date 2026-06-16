#!/usr/bin/env python3
"""
gen_snapshot.py — Generate CSCO System Snapshot

Captures full system state (L1 trace + L2 ledger + L3 runtime + TAL)
into a portable, verifiable snapshot directory.

Usage:
  python gen_snapshot.py [output_dir]

Default: ./snapshot_<timestamp>/
"""

import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from trace.collector import trace_manager
from snapshot.exporter import SnapshotExporter
from snapshot.verify import SnapshotVerifier

# Detect paths relative to this script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_LEDGER_PATHS = [
    os.path.join(BASE_DIR, "l2", "query", "query_ledger.jsonl"),
    os.path.join(BASE_DIR, "l2", "event_store.jsonl"),
    os.path.join(BASE_DIR, "l2", "ledger.jsonl"),
]
DEFAULT_STRATEGY_SIGNALS = os.path.join(
    BASE_DIR, "l2", "strategy_signals.jsonl"
)


def generate(output_dir: str = "") -> str:
    """Generate full system snapshot."""
    if not output_dir:
        ts = time.strftime("%Y%m%d_%H%M%S")
        output_dir = os.path.join(BASE_DIR, f"snapshot_{ts}")

    events = trace_manager.peek()
    print(f"[Snapshot] {len(events)} trace events in buffer")

    exporter = SnapshotExporter()
    exporter.export(
        output_dir=output_dir,
        trace_events=events,
        ledger_paths=DEFAULT_LEDGER_PATHS,
        strategy_signals_path=DEFAULT_STRATEGY_SIGNALS,
    )

    # Auto-verify after export
    verifier = SnapshotVerifier()
    result = verifier.verify(output_dir)

    status = "✅ PASS" if result["pass"] else "❌ FAIL"
    print(f"[Verify] {status}")
    for name, check in result.get("checks", {}).items():
        c = "✅" if check.get("pass") else "❌"
        print(f"         {c} {name}")

    return output_dir


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else ""
    generate(path)
