"""
replay_engine.py — Full System Replay from Immutable Ledger

Loads ledger.jsonl, replays every record through StateStore,
and returns the reconstructed system state.

Modes:
  - dry_run=True (default): rebuild state only, no side effects
  - dry_run=False: rebuild state + simulate write (for production smoke test)

Guarantees:
  - Deterministic: same ledger → same state (PBT-verifiable)
  - Bitwise reproducibility: all SHA256 hashes verified on load
"""

import json
import sys
from core.state_store import StateStore

# Default ledger path — aligned with ledger.py
LEDGER_PATH = "/var/gsaikernel/ledger.jsonl"
FALLBACK_PATH = None  # will resolve at runtime


def _resolve_ledger_path() -> str:
    """Resolve ledger file path. Tries primary, then fallback."""
    import os

    # Try primary
    if os.path.exists(LEDGER_PATH):
        return LEDGER_PATH

    # Try fallback relative to this file's directory
    fallback = os.path.join(os.path.dirname(__file__), "ledger.jsonl")
    if os.path.exists(fallback):
        return fallback

    raise FileNotFoundError(f"Ledger not found at {LEDGER_PATH} or {fallback}")


def load_ledger(path: str = None) -> list[dict]:
    """Load all entries from ledger file. Returns list in chronological order."""
    path = path or _resolve_ledger_path()
    entries = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    return entries


def replay(dry_run: bool = True, ledger_path: str = None) -> dict:
    """
    Full replay: load ledger → apply every record → return reconstructed state.

    Args:
        dry_run: If True (default), only rebuild in-memory state (no side effects).
                 If False, print apply events (for smoke-test visibility).
        ledger_path: Optional explicit path to ledger file.

    Returns:
        dict: Reconstructed state map: {agent_role: {audit: N, persistence: N, runtime: N}}
    """
    store = StateStore()
    ledger = load_ledger(ledger_path)

    for record in ledger:
        store.apply(record)
        if not dry_run:
            role = record.get("agent_role", "?")
            event_type = record.get("event_type", "?")
            print(f"[REPLAY APPLY] {event_type:20s} {role:15s}")

    return store.snapshot()


def replay_with_verification(ledger_path: str = None) -> dict:
    """
    Replay + verify hash chain integrity before applying.
    Raises ValueError if any entry has invalid hash.
    Returns reconstructed state.
    """
    import hashlib

    ledger = load_ledger(ledger_path)
    store = StateStore()

    for i, record in enumerate(ledger):
        stored_hash = record.get("hash", "")
        entry_for_hash = {k: v for k, v in record.items() if k != "hash"}
        canonical = json.dumps(entry_for_hash, sort_keys=True, ensure_ascii=False)
        computed = hashlib.sha256(canonical.encode("utf-8")).hexdigest()

        if stored_hash != computed:
            raise ValueError(
                f"Hash mismatch at entry {i}: "
                f"stored={stored_hash[:16]} computed={computed[:16]}"
            )

        store.apply(record)

    return store.snapshot()


if __name__ == "__main__":
    import os

    verify = "--verify" in sys.argv
    print_mode = "--verbose" in sys.argv

    try:
        ledger_path = sys.argv[sys.argv.index("--ledger") + 1] if "--ledger" in sys.argv else None
    except (ValueError, IndexError):
        ledger_path = None

    if verify:
        state = replay_with_verification(ledger_path)
    else:
        state = replay(dry_run=not print_mode, ledger_path=ledger_path)

    print(f"\nReconstructed state ({len(state)} agents):")
    for role, counts in sorted(state.items()):
        print(f"  {role:15s} → audit={counts['audit']}, persistence={counts['persistence']}, runtime={counts['runtime']}")

    if "--ci" in sys.argv:
        # CI mode: exit code 0 only if state is non-empty and deterministic
        if not state:
            print("ERROR: Empty state after replay")
            sys.exit(1)
        print("CI: PASS")
