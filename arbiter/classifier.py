"""
source_classifier.py — Truth Arbiter Layer (TAL) 第一層

所有資料進 kernel 前先分類來源等級。
等級決定能否寫入 production state。
"""

SOURCE_LEVELS = {
    "notion": "CANONICAL",
    "primary_db": "CANONICAL",
    "ledger": "DERIVED",
    "kernel_compute": "DERIVED",
    "test": "SIMULATION",
    "mock": "SIMULATION",
    "sandbox": "SIMULATION",
    "cli": "UNTRUSTED",
    "traceback": "UNTRUSTED",
    "partial_json": "UNTRUSTED",
    "unknown": "UNTRUSTED",
}


def classify(source: dict) -> dict:
    """
    Classify a data source into a truth level.

    Input:
      {
        "origin": str,        # notion|primary_db|ledger|test|mock|cli|...
        "auth_verified": bool, # was the source authenticated?
        "tag": str | None,     # optional tag like "mock", "production"
        "event_id": str | None,
      }

    Returns:
      {
        "source": str,
        "level": "CANONICAL" | "DERIVED" | "SIMULATION" | "UNTRUSTED",
        "auth_verified": bool,
        "can_write_state": bool,
        "tag": str | None,
      }
    """
    origin = source.get("origin", "unknown")
    auth = source.get("auth_verified", False)
    tag = source.get("tag")

    if origin == "notion" and auth:
        level = "CANONICAL"
    elif origin == "primary_db":
        level = "CANONICAL"
    elif origin in ("ledger", "kernel_compute"):
        level = "DERIVED"
    elif origin in ("test", "mock", "sandbox") or tag == "mock":
        level = "SIMULATION"
    else:
        level = "UNTRUSTED"

    return {
        "source": origin,
        "level": level,
        "auth_verified": auth,
        "can_write_state": level == "CANONICAL",
        "tag": tag,
    }
