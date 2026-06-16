"""
main.py — L2 Ledger CLI entry point

Usage:
  python -m l2.cli query                    # default: show all
  python -m l2.cli query --decision approved
  python -m l2.cli query --gate tal_gate --limit 5
  python -m l2.cli latest --n 10
  python -m l2.cli replay --decision approved
  python -m l2.cli drift
  python -m l2.cli summary
"""

import argparse
import os
import sys

# Ensure udda/ is importable
_script_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _script_dir not in sys.path:
    sys.path.insert(0, _script_dir)

from l2.query.engine import LedgerQueryEngine
from l2.cli.commands import cmd_query, cmd_latest, cmd_replay, cmd_drift, cmd_summary


DEFAULT_LEDGER = os.path.join(
    os.path.dirname(__file__), "..", "query", "query_ledger.jsonl"
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="l2-cli",
        description="L2 Ledger Query CLI — query, replay, detect drift",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m l2.cli query --decision approved
  python -m l2.cli query --gate tal_gate --limit 5
  python -m l2.cli latest --n 10
  python -m l2.cli replay --decision approved
  python -m l2.cli drift
  python -m l2.cli summary
        """,
    )

    parser.add_argument(
        "--ledger",
        default=DEFAULT_LEDGER,
        help=f"Path to ledger JSONL (default: {DEFAULT_LEDGER})",
    )

    sub = parser.add_subparsers(dest="cmd")

    # query
    q = sub.add_parser("query", help="Query events")
    q.add_argument("--decision", type=str, help="Filter by decision type")
    q.add_argument("--gate", type=str, help="Filter by gate_id")
    q.add_argument("--layer", type=str, help="Filter by layer (L1/L2/L3)")
    q.add_argument("--limit", type=int, default=0, help="Max results")
    q.add_argument("-v", "--verbose", action="store_true", help="Show input hash")

    # latest
    lt = sub.add_parser("latest", help="Show most recent events")
    lt.add_argument("--n", type=int, default=10, help="Number of events (default: 10)")

    # replay
    r = sub.add_parser("replay", help="Replay decision chain")
    r.add_argument("--decision", type=str, default="approved", help="Decision type to replay (default: approved)")

    # drift
    sub.add_parser("drift", help="Detect drift in ledger")

    # summary
    sub.add_parser("summary", help="Show ledger event counts")

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    if not os.path.exists(args.ledger):
        print(f"\033[93m⚠ Ledger not found: {args.ledger}\033[0m")
        print("  Run gen_query_ledger.py first to populate data.")
        sys.exit(1)

    engine = LedgerQueryEngine(args.ledger)

    cmds = {
        "query": cmd_query,
        "latest": cmd_latest,
        "replay": cmd_replay,
        "drift": cmd_drift,
        "summary": cmd_summary,
    }

    if args.cmd in cmds:
        cmds[args.cmd](engine, args)
    else:
        # Default: show query with no filters (all events)
        cmd_query(engine, args)


if __name__ == "__main__":
    main()
