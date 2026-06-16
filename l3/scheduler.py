"""
scheduler.py — L3 Runtime: Task Scheduler

Cron-style scheduler for L3 runtime tasks.
Does NOT define truth — only execution timing.
"""

import time
import json


class Scheduler:
    """
    L3 task scheduler.

    - Reads task schedule from config
    - Executes tasks at intervals
    - Logs execution events to L2
    - NEVER writes to L1
    """

    def __init__(self, interval_seconds: int = 3600):
        self.interval = interval_seconds
        self.last_run = 0

    def tick(self, force: bool = False) -> bool:
        """Check if it's time to run. Returns True if run."""
        now = int(time.time())
        if force or (now - self.last_run >= self.interval):
            self.last_run = now
            return True
        return False

    def set_interval(self, seconds: int):
        self.interval = seconds
