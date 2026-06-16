"""router.py — Central command router"""

from .status import status_cmd
from .query import query_cmd
from .snapshot import snapshot_cmd
from .report import report_cmd
from .gen import gen_cmd


def route(cmd: str, args: list):
    handlers = {
        "status": status_cmd,
        "query": query_cmd,
        "snapshot": snapshot_cmd,
        "report": report_cmd,
        "gen": gen_cmd,
    }

    handler = handlers.get(cmd)
    if not handler:
        print(f"Unknown command: {cmd}")
        print("Available: status, query, snapshot, report, gen")
        return

    handler(args)
