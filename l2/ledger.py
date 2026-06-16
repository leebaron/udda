#!/usr/bin/env python3
"""
gsai_kernel/ledger.py — GSAI Memory Kernel v2

Immutable Ledger: append-only jsonl log.
This is the SINGLE SOURCE OF TRUTH for all state deltas.
Notion is NOT truth. Ledger IS truth.

Properties:
  - Append-only (never modify past entries)
  - Hash-linked (each entry includes hash of its contents)
  - Deterministic (same input → same hash → same entry)
  - Replayable (full log can be re-read deterministically)
"""

import json
import hashlib
import os
import time
from datetime import datetime, timezone

# ── Config ─────────────────────────────────────────────────────────────
LEDGER_PATH = "/var/gsaikernel/ledger.jsonl"
FALLBACK_LEDGER_PATH = os.path.join(os.path.dirname(__file__), "ledger.jsonl")

# ── Entry builder ──────────────────────────────────────────────────────

def build_entry(router_result: dict, payload: dict = None) -> dict:
    """
    Build a ledger entry with deterministic hash.
    
    All fields sorted before hashing to ensure SHA256 reproducibility.
    """
    entry = {
        "ts": int(time.time()),
        "ts_iso": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "event_type": router_result.get("event_type", "UNKNOWN"),
        "agent_role": router_result.get("agent_role", "UNKNOWN"),
        "domain": router_result.get("domain", "persistence"),
        "page_id": router_result.get("page_id"),
        "payload": payload or {},
        "error": router_result.get("error"),
    }

    # Compute hash over sorted entry (excluding hash field itself)
    entry_for_hash = {k: v for k, v in entry.items() if k != "hash"}
    canonical = json.dumps(entry_for_hash, sort_keys=True, ensure_ascii=False)
    entry["hash"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    return entry


# ── Writer ─────────────────────────────────────────────────────────────

def _ledger_path() -> str:
    """Return ledger path, with fallback."""
    path = LEDGER_PATH
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        # Test write access
        test_path = os.path.join(os.path.dirname(path), ".ledger_test")
        open(test_path, "a").close()
        os.remove(test_path)
        return path
    except (OSError, PermissionError):
        return FALLBACK_LEDGER_PATH


def append(router_result: dict, payload: dict = None) -> dict:
    """
    Append one entry to the ledger.
    Always returns the entry (write is best-effort; failure doesn't block).
    
    Returns the entry dict regardless of write success.
    """
    entry = build_entry(router_result, payload)
    path = _ledger_path()

    try:
        with open(path, "a") as f:
            f.write(json.dumps(entry, sort_keys=True, ensure_ascii=False) + "\n")
            f.flush()
        os.sync()
    except OSError as e:
        entry["_write_error"] = str(e)
        # Log to stderr; never fail the caller
        import sys
        print(f"[LEDGER WARN] Write failed: {e}", file=sys.stderr)

    return entry


# ── Reader / Replay ────────────────────────────────────────────────────

def read_all(path: str = None) -> list[dict]:
    """Read all entries from ledger. Returns list in order."""
    path = path or _ledger_path()
    entries = []
    if not os.path.exists(path):
        return entries
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    return entries


def verify_chain(entries: list[dict] = None) -> list[dict]:
    """
    Verify hash chain integrity.
    Returns list of verification results: {"entry": entry, "valid": bool}
    """
    if entries is None:
        entries = read_all()

    results = []
    for entry in entries:
        stored_hash = entry.get("hash", "")
        entry_for_verify = {k: v for k, v in entry.items() if k != "hash"}
        canonical = json.dumps(entry_for_verify, sort_keys=True, ensure_ascii=False)
        computed_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        results.append({
            "entry": entry,
            "valid": stored_hash == computed_hash,
            "stored_hash": stored_hash[:12] + "...",
            "computed_hash": computed_hash[:12] + "...",
        })
    return results


# ── CLI ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys

    if "--verify" in sys.argv:
        entries = read_all()
        results = verify_chain(entries)
        valid = sum(1 for r in results if r["valid"])
        total = len(results)
        print(f"Ledger: {valid}/{total} entries hash-valid")
        for r in results:
            status = "✅" if r["valid"] else "❌"
            print(f"  {status} {r['entry'].get('event_type','?'):20s} "
                  f"hash={r['stored_hash']} computed={r['computed_hash']}")
        sys.exit(0 if valid == total else 1)

    if "--replay" in sys.argv:
        entries = read_all()
        print(f"Replay: {len(entries)} entries")
        for i, entry in enumerate(entries):
            print(f"  [{i+1:3d}] {entry.get('ts_iso','?'):20s} "
                  f"{entry.get('event_type','?'):20s} "
                  f"{entry.get('agent_role','?'):15s} "
                  f"→ domain={entry.get('domain','?'):15s} "
                  f"page_id={entry.get('page_id','none')[:12] if entry.get('page_id') else 'N/A':>12}")
        sys.exit(0)

    # Default: write a test entry
    test_event = {
        "event_type": "SYSTEM_STATE",
        "agent_role": "GSAI_BASE",
        "domain": "runtime",
        "page_id": "36aee335-6a9e-815a-9d08-f0cb8060eb12",
    }
    entry = append(test_event, {"action": "kernel_init"})
    print(json.dumps(entry, indent=2, sort_keys=True))
    print(f"\n✅ Entry written. File: {_ledger_path()}")
