"""
ci_guard.py — UDDA v1.1: CI Guard (防污染進 production)

Enforced at CI/CD gate and runtime entry.
Blocks any attempt to write non-canonical data to production state.
"""

import json
import sys
import os
from typing import Dict, Any


class CIGuard:
    """
    CI/CD truth guard.

    Checks before commit:
      - No mock/test data in production tasks
      - No ledger injection in canonical state
      - L1-only truth writes enforced
    """

    def __init__(self, task_path: str = ""):
        self.task_path = task_path or os.path.join(
            os.path.dirname(__file__), "..", "l2", "event_store.jsonl"
        )

    # ── Pre-commit checks ────────────────────────────────────────────

    def verify_tasks(self) -> Dict[str, Any]:
        """
        Verify production task file has no mock/test data.

        Returns:
            {"ok": bool, "issues": [str], "source": str}
        """
        issues = []
        try:
            with open(self.task_path) as f:
                lines = [l.strip() for l in f if l.strip()]
        except FileNotFoundError:
            return {"ok": False, "issues": ["event_store.jsonl not found"]}

        for i, line in enumerate(lines, 1):
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                issues.append(f"Line {i}: invalid JSON")
                continue

            task = entry.get("task", {})
            source = entry.get("source", {})
            tag = source.get("tag") if isinstance(source, dict) else None
            origin = source.get("origin") if isinstance(source, dict) else ""

            # Check 1: mock/test tag
            if tag in ("mock", "test", "demo", "sandbox"):
                issues.append(f"Line {i}: tag='{tag}' on production task '{task.get('title','?')}'")

            # Check 2: non-canonical origin
            if origin not in ("notion", "primary_db"):
                issues.append(f"Line {i}: source origin='{origin}' not canonical")

        return {"ok": len(issues) == 0, "issues": issues, "source": "ci_guard"}

    def verify_no_test_leak(self) -> bool:
        """Quick check: no test files leaking into production paths."""
        test_paths = [
            os.path.join(os.path.dirname(__file__), "..", "l3", "test_*.py"),
            os.path.join(os.path.dirname(__file__), "..", "l2", "mock_*.jsonl"),
        ]
        for pattern in test_paths:
            import glob
            matches = glob.glob(pattern)
            if matches:
                return False
        return True

    # ── Runtime entry guard ──────────────────────────────────────────

    def reject_test_data(self, source_info: dict, payload: dict = None) -> Dict[str, Any]:
        """
        Block test/mock data at runtime entry.
        Called by main.py entry() before TAL arbitration.
        """
        origin = source_info.get("origin", "")
        tag = source_info.get("tag", "")

        if tag in ("mock", "test", "demo", "sandbox"):
            return {
                "ok": False,
                "reason": f"CI_GUARD: tag='{tag}' rejected at entry",
                "quarantined": True,
            }

        if origin in ("test", "mock", "sandbox"):
            return {
                "ok": False,
                "reason": f"CI_GUARD: origin='{origin}' rejected at entry",
                "quarantined": True,
            }

        return {"ok": True}


# ── CLI test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    guard = CIGuard()
    result = guard.verify_tasks()
    print(f"CI Guard: {'PASS' if result['ok'] else 'FAIL'}")
    for issue in result.get("issues", []):
        print(f"  ❌ {issue}")
    sys.exit(0 if result["ok"] else 1)
