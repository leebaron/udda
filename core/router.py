#!/usr/bin/env python3
"""
gsai_kernel/router.py — GSAI Memory Kernel v2

Memory Router: event → domain → page_id (strict registry lookup).
No path dependency. No folder assumption. No semantic inference.

Input:
  {
    "event_type": str,       # WATCHDOG_REPORT | MEMORY_WRITE | INCIDENT | SYSTEM_STATE
    "agent_role": str,       # "AI_CFO_16" etc.
    "payload": dict,
    "session_id": str,
    "timestamp": int
  }

Output:
  {
    "domain": str,
    "page_id": str | None,   # strict ID, never a path
    "fallback": bool,
    "error": str | None
  }
"""

import json
import os

# ── Registry (single source of truth for page_id mapping) ──────────────
# Structure: REGISTRY[agent_role][domain] = page_id
# ⚠️  Only page_id allowed. No folder names, no paths, no URLs.
# ── Registry (single source of truth for page_id mapping) ──────────────
# Structure: REGISTRY[agent_role][domain] = page_id
# ⚠️  Only page_id allowed. No folder names, no paths, no URLs.
# ⚠️  All 3 domains (persistence/audit/runtime) for each role point to its own page.
from core.role_registry import get_page_id

REGISTRY = {}
def _init_registry():
    page_generic = "36aee335-6a9e-815a-9d08-f0cb8060eb12"
    REGISTRY["GSAI_BASE"] = {
        "persistence": page_generic,
        "audit": page_generic,
        "runtime": page_generic,
    }
    _ROLE_CODES = [
        "AI_PM_1", "AI_INTEGRATION_2", "AI_ADVISOR_3", "AI_EXEC_DIRECTOR_4",
        "AI_MEDICAL_5", "AI_INSTRUCTOR_6",
        "AI_MARKETING_EXEC_7", "AI_MARKETING_ADVISOR_8",
        "AI_LEGAL_9", "AI_CULTURE_10",
        "AI_MUSIC_EDU_11", "AI_MUSIC_EVAL_12",
        "AI_TAI_CHI_13", "AI_QIGONG_14", "AI_FORTUNE_15", "AI_PHILOSOPHY_19",
        "AI_CFO_16",
        "AI_URBAN_DIRECTOR_17", "AI_URBAN_EXEC_18",
        "AI_HARDWARE_20",
    ]
    for code in _ROLE_CODES:
        pid = get_page_id(code)
        if pid:
            REGISTRY[code] = {
                "persistence": pid,
                "audit": pid,
                "runtime": pid,
            }

_init_registry()

# ── Domain mapper ──────────────────────────────────────────────────────
EVENT_DOMAIN_MAP = {
    "WATCHDOG_REPORT": "audit",
    "INCIDENT": "audit",
    "MEMORY_WRITE": "persistence",
    "SYSTEM_STATE": "runtime",
    "STATE_DELTA": "persistence",
}

DEFAULT_DOMAIN = "persistence"

# ── Router ─────────────────────────────────────────────────────────────

def classify_domain(event_type: str) -> str:
    """Map event_type to domain. Falls back to persistence."""
    return EVENT_DOMAIN_MAP.get(event_type, DEFAULT_DOMAIN)


def resolve_page_id(agent_role: str, domain: str) -> str | None:
    """
    Strict registry lookup. No fuzzy matching, no inference.
    Returns page_id hex string or None.
    """
    # Try specific agent_role first
    if agent_role in REGISTRY:
        role_entry = REGISTRY[agent_role]
        if domain in role_entry:
            return role_entry[domain]
        # Fallback within same agent: use persistence as default
        if "persistence" in role_entry:
            return role_entry["persistence"]

    # Fallback to GSAI_BASE
    if "GSAI_BASE" in REGISTRY:
        base = REGISTRY["GSAI_BASE"]
        if domain in base:
            return base[domain]

    return None


def route(event: dict) -> dict:
    """
    Main router entry point.
    Deterministic: same event always produces same routing result.
    """
    event_type = event.get("event_type", "MEMORY_WRITE")
    agent_role = event.get("agent_role", "UNKNOWN")

    domain = classify_domain(event_type)
    page_id = resolve_page_id(agent_role, domain)

    return {
        "domain": domain,
        "page_id": page_id,
        "fallback": page_id is None,
        "agent_role": agent_role,
        "event_type": event_type,
        "error": "page_id not found; no target to write" if page_id is None else None,
    }


# ── Direct interface (for testing / CLI) ──────────────────────────────

def route_from_args(event_type: str, agent_role: str, verbose: bool = False) -> dict:
    """Convenience for CLI or test harness calls."""
    event = {
        "event_type": event_type,
        "agent_role": agent_role,
        "payload": {},
        "session_id": "cli",
        "timestamp": 0,
    }
    result = route(event)
    if verbose:
        print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    import sys
    verbose = "--verbose" in sys.argv
    test_cases = [
        ("WATCHDOG_REPORT", "AI_CFO_16"),
        ("MEMORY_WRITE", "AI_CFO_16"),
        ("INCIDENT", "UNKNOWN"),
        ("SYSTEM_STATE", "GSAI_BASE"),
        ("STATE_DELTA", "AI_PM_1"),
    ]
    for event_type, agent_role in test_cases:
        r = route_from_args(event_type, agent_role, verbose=verbose)
        status = "✅" if not r["error"] else "⚠️"
        print(f"{status} {event_type:20s} {agent_role:15s} → domain={r['domain']:15s} page_id={r['page_id'] or 'N/A':15s}")
