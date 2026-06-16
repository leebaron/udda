#!/usr/bin/env python3
"""
gen_query_ledger.py — Populate query-compatible ledger from trace buffer

Bridge between trace_manager events and LedgerQueryEngine.
Pure read-then-write: does not modify any existing files.
"""

import sys
import os
import json
import hashlib
import time
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from trace.collector import trace_manager
from trace.builder import TraceBuilder


def generate(output_path: str = ""):
    """Read trace buffer, convert to LedgerEvent format, write JSONL."""
    if not output_path:
        output_path = os.path.join(
            os.path.dirname(__file__), "l2", "query", "query_ledger.jsonl"
        )

    events = trace_manager.peek()
    if not events:
        print("No trace events in buffer. Run some entries first.")
        return 0

    trace_map = TraceBuilder().build(events)

    ledger_lines = []
    for trace_id, trace_events in trace_map.items():
        for e in trace_events:
            payload_str = json.dumps(e.payload, ensure_ascii=False) if not isinstance(e.payload, str) else e.payload
            decision = "unknown"
            if isinstance(e.payload, dict):
                decision = e.payload.get("status", e.payload.get("decision", "unknown"))

            entry = {
                "event_id": str(uuid.uuid4()),
                "timestamp": int(e.timestamp * 1_000_000),  # microseconds
                "input_hash": hashlib.sha256(payload_str.encode()).hexdigest()[:16],
                "decision": decision if decision != "unknown" else "processed",
                "gate_id": "tal_gate",
                "layer": e.layer,
                "result_hash": hashlib.sha256(payload_str.encode()).hexdigest()[:16],
                "env": {"trace_id": trace_id, "event_type": e.event_type},
                "source_tag": "trace_manager",
            }
            ledger_lines.append(entry)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w") as f:
        for line in ledger_lines:
            f.write(json.dumps(line) + "\n")

    print(f"✅ {output_path} — {len(ledger_lines)} events written")
    return len(ledger_lines)


if __name__ == "__main__":
    count = generate()
    sys.exit(0 if count > 0 else 1)
