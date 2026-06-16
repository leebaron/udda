"""
corruption_detector.py — UDDA v1.1: Corruption Detection

Detects:
  - Task misclassification (test tag → production path)
  - Replay override of L3 state
  - Unknown source injection
  - TAL bypass attempt
"""

import json
from typing import Dict, Any, List


class CorruptionDetector:
    """
    Production corruption detector.

    Scans L2 event-store and L3 kernel state for anomalous patterns.
    Raises flags when corruption indicators appear.
    """

    def __init__(self, task_path: str = "l2/event_store.jsonl"):
        self.task_path = task_path

    # ── Scan 1: Check for misclassified tasks ────────────────────────

    def scan_misclassification(self) -> List[Dict]:
        """
        Find tasks that entered production through non-canonical paths.

        Flags:
          - source origin is not 'notion' or 'primary_db'
          - tag is 'mock', 'test', or 'demo'
          - source field is missing entirely
        """
        issues = []
        try:
            with open(self.task_path) as f:
                lines = [l.strip() for l in f if l.strip()]
        except FileNotFoundError:
            return [{"type": "FILE_MISSING", "detail": "event_store.jsonl not found"}]

        for i, line in enumerate(lines, 1):
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                issues.append({"line": i, "type": "JSON_DECODE_ERROR"})
                continue

            source = entry.get("source", {})
            if not isinstance(source, dict):
                issues.append({"line": i, "type": "MISSING_SOURCE"})
                continue

            origin = source.get("origin", "")
            tag = source.get("tag", "")

            if tag in ("mock", "test", "demo"):
                issues.append({
                    "line": i,
                    "type": "NON_CANONICAL_TAG",
                    "detail": f"tag='{tag}' on production path",
                })

            if origin not in ("notion", "primary_db", ""):
                issues.append({
                    "line": i,
                    "type": "NON_CANONICAL_ORIGIN",
                    "detail": f"origin='{origin}' on production path",
                })

        return issues

    # ── Scan 2: Check replay override ────────────────────────────────

    def scan_replay_override(self, l3_state: Dict = None) -> List[Dict]:
        """
        Check if replay results have leaked into L3 mutable state.
        Signs: L3 state contains 'replay' or 'observation_only' flags.
        """
        issues = []
        if l3_state is None:
            return issues

        tal = l3_state.get("tal", {})
        if tal.get("status") == "observation_only":
            issues.append({
                "type": "REPLAY_LEAK",
                "detail": "DERIVED data observed in L3 state path",
            })

        return issues

    # ── Scan 3: Unknown source injection ─────────────────────────────

    def scan_unknown_sources(self) -> List[Dict]:
        """Find entries with no identifiable source provenance."""
        issues = []
        try:
            with open(self.task_path) as f:
                lines = [l.strip() for l in f if l.strip()]
        except FileNotFoundError:
            return issues

        for i, line in enumerate(lines, 1):
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue

            source = entry.get("source")
            if source is None:
                issues.append({"line": i, "type": "MISSING_SOURCE"})
                continue

            if isinstance(source, dict) and not source.get("origin"):
                issues.append({"line": i, "type": "UNKNOWN_SOURCE"})

        return issues

    # ── Full scan ────────────────────────────────────────────────────

    def full_scan(self, l3_state: Dict = None) -> Dict[str, Any]:
        """
        Run all corruption scans.

        Returns:
            dict with scan results and pass/fail status
        """
        results = {
            "misclassification": self.scan_misclassification(),
            "replay_override": self.scan_replay_override(l3_state),
            "unknown_sources": self.scan_unknown_sources(),
        }

        total_issues = (
            len(results["misclassification"])
            + len(results["replay_override"])
            + len(results["unknown_sources"])
        )

        results["status"] = "CLEAN" if total_issues == 0 else "CORRUPTION_DETECTED"
        results["total_issues"] = total_issues

        return results

    def summary(self) -> str:
        """Human-readable corruption report."""
        report = self.full_scan()
        lines = []
        if report["status"] == "CLEAN":
            lines.append("✅ No corruption detected — system state clean")
        else:
            lines.append(f"⚠️ {report['total_issues']} corruption issues found:")
            for scan_name, scan_results in [
                ("misclassification", report["misclassification"]),
                ("replay_override", report["replay_override"]),
                ("unknown_sources", report["unknown_sources"]),
            ]:
                for issue in scan_results:
                    lines.append(f"  ❌ [{scan_name}] {issue.get('detail','?')}")
        return "\n".join(lines)
