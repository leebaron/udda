"""
bootstrap.py — UDDA System Bootstrap

Single entry point for UDDA startup.
Performs L1→L2→L3 bootstrap sequence with TAL verification.
"""

import sys
import os


def bootstrap_system():
    """
    Full system bootstrap:

    1. CI Guard — block mock/test data from production
    2. Verify Truth Arbiter Layer is functional
    3. Load L1 role registry
    4. Initialize L2 ledger
    5. Corruption scan — check for existing contamination
    6. Drift check — compare L1 vs L2
    7. Start L3 kernel
    8. Log to boot event
    """
    print("╔══════════════════════════════════════╗")
    print("║   UDDA v1.1 — System Bootstrap      ║")
    print("╚══════════════════════════════════════╝")

    # ── 0. CI Guard ──
    try:
        from core.ci_guard import CIGuard
        guard = CIGuard()
        result = guard.verify_tasks()
        status = "PASS" if result["ok"] else "FAIL"
        print(f"[boot] CI Guard: {status}")
        if result.get("issues"):
            for issue in result["issues"]:
                print(f"         ❌ {issue}")
            return False
    except Exception as e:
        print(f"[boot] CI Guard ERROR: {e}")
        return False

    # ── 1. L1: Role Registry ──
    try:
        from core.role_registry import ROLE_REGISTRY
        roles = [k for k in ROLE_REGISTRY if k.startswith("AI_")]
        print(f"[boot] L1: {len(roles)} roles loaded")
    except Exception as e:
        print(f"[boot] L1 ERROR: {e}")
        return False

    # ── 2. TAL: Truth Arbiter ──
    try:
        from arbiter.truth_arbiter import TruthArbiter
        from arbiter.classifier import classify
        a = TruthArbiter()

        # Test gates
        r1 = a.resolve({"origin": "notion", "auth_verified": True}, {})
        print(f"[boot] TAL: Notion → {r1['status']:20s} can_write={r1['can_write_state']}")

        r2 = a.resolve({"origin": "ledger", "auth_verified": True}, {})
        print(f"[boot] TAL: Ledger → {r2['status']:20s} can_write={r2['can_write_state']}")
    except Exception as e:
        print(f"[boot] TAL ERROR: {e}")
        return False

    # ── 3. L2: Ledger ──
    try:
        from l2.ledger import append as ledger_append
        entry = ledger_append({
            "domain": "runtime",
            "page_id": "bootstrap",
            "agent_role": "GSAI_BASE",
            "event_type": "SYSTEM_STATE",
        }, {"action": "boot", "version": "2.2"})
        print(f"[boot] L2: ledger_hash={entry.get('hash','?')[:16]}")
    except Exception as e:
        print(f"[boot] L2 ERROR: {e}")
        return False

    # ── 4. L3: Kernel ──
    try:
        from l3.kernel import get_kernel
        k = get_kernel()
        r = k.process_event({
            "event_type": "SYSTEM_STATE",
            "agent_role": "GSAI_BASE",
            "payload": {"action": "boot", "version": "2.2"}
        })
        print(f"[boot] L3: kernel ready | tal={r['tal']['status']}")
    except Exception as e:
        print(f"[boot] L3 ERROR: {e}")
        return False

    # ── 5. Corruption Scan ──
    try:
        from core.corruption_detector import CorruptionDetector
        cd = CorruptionDetector()
        scan = cd.full_scan()
        status = "CLEAN" if scan["status"] == "CLEAN" else "⚠️ ISSUES FOUND"
        print(f"[boot] Corruption scan: {status}")
        if scan["total_issues"] > 0:
            print(f"         {scan['total_issues']} issues — see corruption report")
    except Exception as e:
        print(f"[boot] Corruption scan ERROR: {e}")

    # ── 6. Drift Check ──
    try:
        from core.drift_monitor import DriftMonitor
        dm = DriftMonitor()
        drift = dm.compare()
        print(f"[boot] Drift check: {drift['status']}")
        if drift["drift_count"] > 0:
            for a in drift["alerts"]:
                print(f"         ❌ {a}")
    except Exception as e:
        print(f"[boot] Drift check ERROR: {e}")

    # ── 7. Tasks ──
    try:
        from l3.task_engine import TaskEngine
        te = TaskEngine()
        tasks = te.load_tasks()
        pending = te.list_pending()
        print(f"[boot] Tasks: {len(pending)} pending, {len(tasks) - len(pending)} completed")
    except Exception as e:
        print(f"[boot] Tasks: {e}")

    print("╔══════════════════════════════════════╗")
    print("║   ✅ UDDA v1.1 — Ready               ║")
    print("║   TAL + CI Guard + Drift + Corrupt  ║")
    print("╚══════════════════════════════════════╝")
    return True


def to_l1(event: dict) -> dict:
    """Route CANONICAL event to L1."""
    from l1.notion_client import NotionAdapter
    event["level"] = "L1"
    return event


def to_l2(event: dict) -> dict:
    """Route DERIVED event to L2."""
    from l2.ledger import append as ledger_append
    event["level"] = "L2"
    return ledger_append(event.get("route", {}), event.get("payload"))


def to_l3(event: dict) -> dict:
    """Route EXECUTION event to L3."""
    event["level"] = "L3"
    return event
