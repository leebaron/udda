"""
commands.py — CLI command implementations

Each command maps to one CLI subcommand.
All read-only — no ledger mutations.
"""

import os, sys
_script_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _script_dir not in sys.path:
    sys.path.insert(0, _script_dir)

from l2.query.engine import LedgerQueryEngine
from l2.query.replay import LedgerReplayEngine
from l2.query.diff import DriftDetector
from .format import fmt_event, fmt_decision_chain, fmt_drift_report, fmt_summary


def cmd_query(engine: LedgerQueryEngine, args) -> None:
    """Query ledger by decision, gate, layer, or source_tag."""
    events = engine.filter(
        decision=args.decision,
        gate_id=args.gate,
        layer=args.layer,
        limit=args.limit or 0,
    )
    if not events:
        print("No matching events.")
        return
    for e in events:
        print(fmt_event(e, verbose=args.verbose))


def cmd_latest(engine: LedgerQueryEngine, args) -> None:
    """Show n most recent events."""
    for e in engine.latest(args.n or 10):
        print(fmt_event(e, verbose=True))


def cmd_replay(engine: LedgerQueryEngine, args) -> None:
    """Replay events filtered by decision."""
    events = engine.filter(decision=args.decision)
    if not events:
        print(f"No events with decision='{args.decision}'")
        return

    replay = LedgerReplayEngine()
    chain = replay.replay_decision_chain(events)
    print(fmt_decision_chain(chain))


def cmd_drift(engine: LedgerQueryEngine, args) -> None:
    """Run drift detection on full ledger."""
    events = engine.scan()
    detector = DriftDetector()

    print("\033[1mDecision Drift\033[0m")
    drift = detector.detect_decision_drift(events)
    print(fmt_drift_report(drift))

    missing = detector.detect_missing_gate(events)
    if missing:
        print(f"\n\033[91m⚠ {len(missing)} events without gate_id\033[0m")
    else:
        print(f"\n\033[92m✓ All events have gate_id\033[0m")

    unknown = detector.detect_unknown_decision(events)
    if unknown:
        print(f"\n\033[93mℹ {len(unknown)} events with unknown decision types\033[0m")

    skip = detector.detect_layer_skip(events)
    if skip:
        print(f"\n\033[91m⚠ {len(skip)} layer skip anomalies\033[0m")
    else:
        print(f"\n\033[92m✓ No layer skips detected\033[0m")


def cmd_summary(engine: LedgerQueryEngine, args) -> None:
    """Show ledger event counts by decision type."""
    stats = engine.count()
    print(fmt_summary(stats))
