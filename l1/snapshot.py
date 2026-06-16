"""
snapshot.py — L1 to L2 Snapshot Bridge

Snapshots L1 (Notion) canonical state and writes to L2 (Ledger).
Used to enable L2 → L3 replay without re-querying Notion.
"""

import json
import time


def snapshot_tasks(tasks: list) -> list:
    """
    Take a snapshot of tasks from L1 and prepare for L2 append.

    Args:
        tasks: list of task dicts from Notion

    Returns:
        list of event log entries ready for ledger.append()
    """
    timestamp = int(time.time())
    entries = []
    for task in tasks:
        entry = {
            "event_type": "TASK_SNAPSHOT",
            "source": "notion",
            "timestamp": timestamp,
            "payload": {
                "action": "snapshot",
                "task_title": task.get("title"),
                "task_status": task.get("status"),
                "task_progress": task.get("progress", ""),
            },
        }
        entries.append(entry)
    return entries


def snapshot_roles(roles: list) -> list:
    """Snapshot role definitions from L1 to L2."""
    timestamp = int(time.time())
    return [
        {
            "event_type": "ROLE_SNAPSHOT",
            "source": "notion",
            "timestamp": timestamp,
            "payload": {
                "action": "snapshot",
                "role_code": r.get("code"),
                "role_title": r.get("title"),
            },
        }
        for r in roles
    ]
