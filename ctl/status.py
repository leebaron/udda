"""status.py — System status command"""

import os
import sys


def status_cmd(args: list = None):
    """Full system overview: L1 trace + L2 ledger + L3 runtime + TAL + components."""

    _base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    print()
    print("\033[1;36m╔══════════════════════════════════════╗\033[0m")
    print("\033[1;36m║   UDDA — System Status              ║\033[0m")
    print("\033[1;36m╚══════════════════════════════════════╝\033[0m")

    # ── L1: Trace buffer ──
    try:
        from trace.collector import trace_manager
        count = trace_manager.count()
        print(f"\n  \033[1mL1 (Trace Buffer):\033[0m  \033[93m{count}\033[0m events in memory")
        if count > 0:
            from trace.builder import TraceBuilder
            trace_map = TraceBuilder().build(trace_manager.peek())
            for tid, evts in sorted(trace_map.items()):
                layers = " → ".join(e.layer for e in evts)
                print(f"    \033[90m{tid[:8]}\033[0m  {layers}")
    except Exception as e:
        print(f"\n  \033[1mL1:\033[0m \033[91m{e}\033[0m")

    # ── L2: Ledger ──
    try:
        from l2.query.engine import LedgerQueryEngine
        ledger_path = os.path.join(_base, "l2", "query", "query_ledger.jsonl")
        store_path = os.path.join(_base, "l2", "event_store.jsonl")
        total = 0
        decisions = {}
        for lp in [ledger_path, store_path]:
            if os.path.exists(lp):
                eng = LedgerQueryEngine(lp)
                s = eng.count()
                total += s.get("total", 0)
                for k, v in s.items():
                    if k != "total":
                        decisions[k] = decisions.get(k, 0) + v
        print(f"\n  \033[1mL2 (Ledger):\033[0m       \033[93m{total}\033[0m total events")
        for d, c in sorted(decisions.items()):
            color = "\033[92m" if d == "approved" else "\033[93m" if d in ("observation_only", "observed") else "\033[90m"
            print(f"    {color}{d:<20} {c}\033[0m")
    except Exception as e:
        print(f"\n  \033[1mL2:\033[0m \033[91m{e}\033[0m")

    # ── L3: Runtime ──
    print(f"\n  \033[1mL3 (Runtime):\033[0m")
    print(f"    \033[90mMode:\033[0m       OECP (restricted execution)")
    print(f"    \033[90mCI Guard:\033[0m   \033[92mactive\033[0m")

    # ── TAL ──
    try:
        from arbiter.truth_arbiter import TruthArbiter
        ta = TruthArbiter()
        print(f"\n  \033[1mTAL (Arbiter):\033[0m   \033[92mactive\033[0m")
    except:
        print(f"\n  \033[1mTAL:\033[0m \033[93mnot loaded\033[0m")

    # ── Components ──
    components = [
        ("CLI",     os.path.exists(os.path.join(_base, "l2-cli"))),
        ("Query",   os.path.exists(os.path.join(_base, "l2", "query", "engine.py"))),
        ("Snapshot",os.path.exists(os.path.join(_base, "snapshot", "exporter.py"))),
        ("Trace",   os.path.exists(os.path.join(_base, "trace_graph.html"))),
        ("SIL",     os.path.exists(os.path.join(_base, "sil", "report.py"))),
        ("CSL",     os.path.exists(os.path.join(_base, "csl", "report.py"))),
    ]
    print(f"\n  \033[1mComponents:\033[0m")
    for name, ok in components:
        icon = "\033[92m✅\033[0m" if ok else "\033[91m❌\033[0m"
        print(f"    {icon} {name}")

    print()
