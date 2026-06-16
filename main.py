#!/usr/bin/env python3
"""
main.py — UDDA v1.1 System Entry Point

Boots the full UDDA stack: L1 Truth → L2 Ledger → L3 Runtime
All data passes through TAL (Truth Arbiter Layer).

Hardening active:
  - CI Guard: blocks mock/test data at entry
  - Drift Monitor: compares L1 vs L2 vs L3
  - Corruption Detector: scans for state contamination
"""

import sys
import os

# Ensure udda/ is on the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def entry(event: dict) -> dict:
    """
    Universal entry point for all events entering the UDDA system.

    Pipeline:
      0. CI Guard — reject test/mock data before anything
      1. Classify source (L1/L2/L3/UNKNOWN)
      2. Arbitrate through TAL
      3. Route to correct layer
      4. Block non-canonical writes
      5. Trace — emit observability events
    """
    from core.ci_guard import CIGuard
    from arbiter.classifier import classify
    from arbiter.truth_arbiter import TruthArbiter
    from trace.collector import trace_manager

    # Generate a trace_id for this event
    import uuid
    trace_id = uuid.uuid4().hex[:12]

    # ── Trace: L1 input ──
    trace_manager.emit("L1", "input", event.get("payload", {}), trace_id)

    # Step 0: CI Guard
    source_info = {
        "origin": event.get("source", "notion"),
        "auth_verified": True,
        "tag": event.get("source_tag"),
    }
    guard = CIGuard()
    guard_result = guard.reject_test_data(source_info)
    if not guard_result.get("ok"):
        return {
            "ok": False,
            "error": guard_result["reason"],
            "quarantined": True,
            "tal": {"status": "ci_rejected"},
        }

    arbiter = TruthArbiter()

    # 1. Classify
    classification = classify(source_info)
    # ── Trace: L2 classify ──
    trace_manager.emit("L2", "classify", classification, trace_id)

    # 2. Arbitrate
    event["level"] = classification["level"]
    try:
        result = arbiter.resolve(source_info, event.get("payload"))
    except Exception as e:
        trace_manager.emit("L2", "classify", {"error": str(e)}, trace_id)
        return {"ok": False, "error": str(e), "tal": {"status": "rejected"}}

    # 3. Route
    status = result.get("status")

    if status == "quarantined":
        trace_manager.emit("L2", "classify", {"status": "quarantined"}, trace_id)
        return {"ok": False, "tal": {"status": "quarantined"}, "event": result}

    if status == "observation_only":
        trace_manager.emit("L2", "classify", {"status": "observed", "level": "DERIVED"}, trace_id)
        return {"ok": True, "tal": {"status": "observed"}, "note": "DERIVED data: observation only, no state write"}

    if status == "approved":
        from core.bootstrap import to_l1
        # ── Trace: L3 execute ──
        trace_manager.emit("L2", "classify", {"status": "approved", "level": "CANONICAL"}, trace_id)
        result = to_l1(event)
        trace_manager.emit("L3", "execute", result, trace_id)
        return {"ok": True, "tal": {"status": "approved"}, "event": result}

    trace_manager.emit("L2", "classify", {"status": "unknown"}, trace_id)
    return {"ok": False, "tal": {"status": "unknown"}}


if __name__ == "__main__":
    from core.bootstrap import bootstrap_system

    success = bootstrap_system()
    sys.exit(0 if success else 1)
