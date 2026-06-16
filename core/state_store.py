"""
state_store.py — Deterministic In-Memory State Reconstruction

Replays ledger records into a deterministic state map.
Each agent_role accumulates audit/persistence/runtime event counts.
The store is purely functional: same ledger → same state.
"""


class StateStore:
    """
    Deterministic in-memory reconstructed state.

    Properties:
      - idempotent: replay(ledger) always produces same state
      - side-effect-free: no IO, no randomness
      - inspectable: snapshot() returns full state dict
    """

    def __init__(self):
        self.state = {}

    def apply(self, record: dict):
        role = record.get("agent_role", "UNKNOWN")
        event_type = record.get("event_type", "UNKNOWN")

        if role not in self.state:
            self.state[role] = {"audit": 0, "persistence": 0, "runtime": 0}

        # Deterministic state evolution based on event_type → domain mapping
        if event_type in ("WATCHDOG_REPORT", "INCIDENT"):
            self.state[role]["audit"] += 1
        elif event_type == "MEMORY_WRITE":
            self.state[role]["persistence"] += 1
        elif event_type == "STATE_DELTA":
            self.state[role]["persistence"] += 1
        else:
            self.state[role]["runtime"] += 1

    def snapshot(self):
        return self.state

    def reset(self):
        self.state = {}
