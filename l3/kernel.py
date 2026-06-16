#!/usr/bin/env python3
"""
kernel.py — GSAI Kernel v2 Production Entry Point

Runtime closure. Single entry point. No partial execution.
Pipeline: event → Truth Arbiter → Router → Ledger → Notion Adapter → Audit

TAL (Truth Arbiter Layer) is the FIRST gate:
  - CANONICAL → passes through, can write state
  - DERIVED   → observation only, cannot write
  - SIMULATION → rejected (test data cannot mutate production)
  - UNTRUSTED → quarantined

This file IS the system boundary. Nothing outside calls router/ledger/adapter directly.
"""

import os
import sys
from typing import Any, Dict, List

sys.path.insert(0, os.path.dirname(__file__))

from core.router import route
from l2.ledger import append as ledger_append
from l1.notion_client import NotionAdapter, get_adapter
from arbiter.truth_arbiter import TruthArbiter, PolicyViolation
from arbiter.classifier import classify as classify_source, SOURCE_LEVELS


class GSAIKernel:
    """
    Single-entry runtime system (v2 production closure).

    Invariants:
      - process_event() is the ONLY public entry point
      - Ledger is ALWAYS appended before Notion
      - Notion failure NEVER blocks the pipeline
      - Return value is a complete, immutable audit snapshot
    """

    def __init__(self, notion_adapter: NotionAdapter = None):
        self.notion = notion_adapter or get_adapter()
        self.arbiter = TruthArbiter()

    def process_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """
        Deterministic pipeline entry.
        NEVER partially executed — atomic at the event level.

        Args:
            event: Must include event_type, agent_role, and optionally
                   session_id, timestamp, payload.

        Returns:
            dict: Complete audit snapshot with route, ledger, notion fields.
        """
        import time

        # Fill defaults for missing optional fields
        if "session_id" not in event:
            event["session_id"] = f"auto_{int(time.time())}"
        if "timestamp" not in event:
            event["timestamp"] = int(time.time())

        # ── 0. TRUTH ARBITER (first gate) ───────────────────────────
        raw_source = event.get("source", "notion")
        # Normalize source names to classifier keys
        if raw_source.lower() in ("notion", "notion api", "notion_api"):
            raw_source = "notion"
        source_info = {
            "origin": raw_source,
            "auth_verified": True,
            "tag": event.get("source_tag"),
        }
        try:
            arbiter_result = self.arbiter.resolve(source_info, event.get("payload"))
            tal_result = {k: v for k, v in arbiter_result.items() if k != "payload"}
        except PolicyViolation as e:
            return {
                "ok": False,
                "error": str(e),
                "tal": {"status": "rejected", "level": "SIMULATION", "can_write_state": False},
            }

        # ── 1. ROUTE (deterministic) ────────────────────────────────
        router_result = route(event)
        page_id = router_result.get("page_id")
        route_info = {
            "domain": router_result["domain"],
            "page_id": page_id,
            "agent_role": router_result["agent_role"],
            "event_type": router_result["event_type"],
        }

        # ── 2. LEDGER (always first write — source of truth) ────────
        ledger_entry = ledger_append(router_result, event.get("payload"))
        ledger_info = {
            "hash": ledger_entry.get("hash"),
            "ts": ledger_entry.get("ts"),
            "ts_iso": ledger_entry.get("ts_iso"),
            "warn": ledger_entry.get("_write_error"),
        }

        # ── 3. NOTION ADAPTER (best-effort sink) ────────────────────
        notion_result = self.notion.write_block(page_id, event, dry_run=getattr(self.notion, 'dry_run', False))

        # ── 4. AUDIT SNAPSHOT ──────────────────────────────────────
        return {
            "ok": True,
            "tal": tal_result,
            "route": route_info,
            "ledger": ledger_info,
            "notion": notion_result,
        }

    def replay(self, events: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Replay a batch of events for CI / debug.
        Deterministic: same events → same audit outputs.
        """
        results = [self.process_event(e) for e in events]
        return {
            "replayed": len(results),
            "results": results,
        }


# ── Singleton ──────────────────────────────────────────────────────────
_KERNEL: GSAIKernel = None


def get_kernel(notion_adapter: NotionAdapter = None) -> GSAIKernel:
    global _KERNEL
    if _KERNEL is None:
        _KERNEL = GSAIKernel(notion_adapter=notion_adapter)
    return _KERNEL


# ── CLI ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import json

    dry_run = "--dry-run" in sys.argv

    kernel = get_kernel()

    test_events = [
        {
            "event_type": "SYSTEM_STATE",
            "agent_role": "GSAI_BASE",
            "payload": {"action": "kernel_closure", "version": "2.2"},
        },
        {
            "event_type": "WATCHDOG_REPORT",
            "agent_role": "GSAI_BASE",
            "payload": {"level": "OK", "score": 0},
        },
    ]

    if dry_run:
        # Switch adapter to dry-run mode
        kernel.notion.dry_run = True

    for event in test_events:
        result = kernel.process_event(event)
        n = result["notion"]
        notion_status = n.get("mode", "ok") if isinstance(n, dict) else str(n)
        print(
            f"[{result['route']['event_type']:20s}] "
            f"domain={result['route']['domain']:15s} "
            f"notion={notion_status:12s} "
            f"ledger_hash={result['ledger'].get('hash','?')[:16]}"
        )

    # Determinism check
    r1 = kernel.process_event(test_events[0])
    r2 = kernel.process_event(test_events[0])
    if r1["route"] == r2["route"]:
        print("\n✅ Kernel determinism: PASS (same event → same route)")
    else:
        print("\n❌ Kernel determinism: FAIL")
