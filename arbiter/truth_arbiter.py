"""
truth_arbiter.py — Truth Arbiter Layer (TAL) 核心

所有資料寫入 production state 前必須經過仲裁。
不滿足 CANONICAL level 的資料一律降級或拒絕。
"""

import json
from datetime import datetime
from arbiter.classifier import classify


class PolicyViolation(Exception):
    """Raised when a non-canonical source tries to write state."""
    pass


class TruthArbiter:
    """
    Truth arbitration pipeline.

    CANONICAL  → allowed to write state
    DERIVED    → observation only, cannot write state
    SIMULATION → rejected (test data cannot mutate production)
    UNTRUSTED  → quarantined (logged but not processed)
    """

    def resolve(self, source: dict, payload: dict = None) -> dict:
        """
        Classify and arbitrate a data source + payload.

        Args:
            source: dict with origin, auth_verified, tag
            payload: optional data payload

        Returns:
            dict with status, level, can_write_state, payload (modified or rejected)
        """
        classification = classify(source)
        level = classification["level"]

        result = {
            "status": "unknown",
            "level": level,
            "can_write_state": classification["can_write_state"],
            "source": classification["source"],
            "auth_verified": classification["auth_verified"],
            "timestamp": datetime.utcnow().isoformat(),
            "payload": payload,
        }

        if level == "CANONICAL":
            result["status"] = "approved"
            return result

        if level == "DERIVED":
            result["status"] = "observation_only"
            # Mark payload as non-writable
            result["payload"] = self._mark_observation(payload)
            return result

        if level == "SIMULATION":
            raise PolicyViolation(
                f"SIMULATION data cannot mutate production state. "
                f"Source: {source.get('origin')} tag: {source.get('tag')}"
            )

        # UNTRUSTED
        result["status"] = "quarantined"
        result["payload"] = self._quarantine(payload)
        return result

    def _mark_observation(self, payload: dict) -> dict:
        """Tag payload as observation-only, can never write state."""
        if payload:
            payload["__tal_level"] = "OBSERVATION_ONLY"
        return payload

    def _quarantine(self, payload: dict) -> dict:
        """Wrap quarantined data with error buffer metadata."""
        if payload:
            payload["__tal_level"] = "QUARANTINED"
            payload["__tal_quarantine_ts"] = datetime.utcnow().isoformat()
        return payload


def state_writer_gate(event: dict) -> dict:
    """
    Final gate before writing to production state.
    Must be called right before db.commit() / file write.

    Args:
        event: must have 'source' dict with origin/auth_verified

    Returns:
        event, or raises PolicyViolation

    Usage:
        gated = state_writer_gate(my_event)
        if gated["can_write_state"]:
            db.commit(gated["payload"])
    """
    source = event.get("source", {})
    arbiter = TruthArbiter()
    result = arbiter.resolve(source, event.get("payload"))
    return result


# ── CLI test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    arbiter = TruthArbiter()

    test_cases = [
        {"origin": "notion", "auth_verified": True},
        {"origin": "ledger", "auth_verified": True},
        {"origin": "test", "auth_verified": False, "tag": "mock"},
        {"origin": "cli", "auth_verified": False},
    ]

    print("=== Truth Arbiter Tests ===")
    for src in test_cases:
        try:
            r = arbiter.resolve(src, {"test": True})
            status = "✅" if r["can_write_state"] else "🟡"
            print(f"{status} {src['origin']:15s} → {r['level']:15s} {r['status']}")
        except PolicyViolation as e:
            print(f"❌ {src['origin']:15s} → REJECTED: {e}")
        except Exception as e:
            print(f"💥 {src['origin']:15s} → ERROR: {e}")
