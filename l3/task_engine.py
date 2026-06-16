"""
task_engine.py — L3 Runtime: Task Execution Engine

Runs tasks from L1 truth + L2 event log.
Cannot write truth. Cannot define reality.
"""

import json


class TaskEngine:
    """
    L3 task execution engine.

    - Reads from production_tasks (L2 event-store)
    - Executes task logic
    - Logs outcomes to L2 (event log)
    - NEVER writes to L1 (Notion)
    """

    def __init__(self, task_path: str = ""):
        self.task_path = task_path or "l2/event_store.jsonl"
        self.tasks = []

    def load_tasks(self):
        """Load production tasks from L2 event-store."""
        try:
            with open(self.task_path) as f:
                self.tasks = [json.loads(l) for l in f if l.strip()]
            return self.tasks
        except FileNotFoundError:
            return []

    def list_pending(self) -> list:
        """Return all non-DONE tasks."""
        return [t for t in self.tasks
                if t.get("task", {}).get("status") != "DONE"]

    def list_completed(self) -> list:
        """Return all DONE tasks."""
        return [t for t in self.tasks
                if t.get("task", {}).get("status") == "DONE"]
