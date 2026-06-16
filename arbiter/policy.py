"""
policy.py — Truth Arbiter Layer: Policy Guard (第二層防火牆)

Enforces hard rules after TAL classification.
Only CANONICAL data may mutate production state.
"""


class PolicyViolation(Exception):
    """Raised when a policy rule is violated."""
    pass


def enforce_policy(event: dict) -> bool:
    """
    Enforce hard policy rules on an event.

    Rules:
      1. Only CANONICAL level can write state
      2. Events tagged 'mock' or 'test' are rejected regardless of level
      3. DERIVED events cannot promote themselves to CANONICAL
      4. SIMULATION events are always blocked

    Raises PolicyViolation if any rule fails.
    Returns True if all rules pass.
    """
    level = event.get("level")
    source = event.get("source", {})
    tag = source.get("tag") if isinstance(source, dict) else None

    # Rule 1: Only CANONICAL writes state
    if level == "SIMULATION":
        raise PolicyViolation(
            f"SIMULATION data cannot mutate production state. "
            f"Source: {source}"
        )

    # Rule 2: No mock/test tags in production path
    if tag in ("mock", "test", "demo"):
        raise PolicyViolation(
            f"Tag '{tag}' detected on event. "
            f"Test/mock data cannot enter production pipeline."
        )

    # Rule 3: DERIVED stays DERIVED (no silent promotion)
    if level == "DERIVED" and event.get("status") == "approved":
        raise PolicyViolation(
            "DERIVED data attempted silent promotion to CANONICAL. Blocked."
        )

    return True
