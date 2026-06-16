"""report.py — Open HTML reports in browser"""

import os
import webbrowser


def report_cmd(args: list = None):
    """Open HTML report in browser."""
    _base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    reports = {
        "trace":    ("trace_graph.html",     "Causal Trace Graph"),
        "analysis": ("analysis_report.html", "PnL + Replay + Anomaly"),
        "sil":      ("sil_report.html",      "Strategy Intelligence"),
        "csl":      ("csl_report.html",      "Closed-loop Strategy"),
    }

    name = args[0] if args else ""

    if not name or name == "list":
        print("Available reports:")
        for key, (fname, desc) in reports.items():
            path = os.path.join(_base, fname)
            exists = os.path.exists(path)
            icon = "\033[92m✅\033[0m" if exists else "\033[91m❌\033[0m"
            print(f"  {icon} \033[1m{key:<10}\033[0m {desc}")
        if not name:
            print()
            print("Usage: python -m udda.ctl report <name>")
        return

    entry = reports.get(name)
    if not entry:
        print(f"Unknown report: {name}")
        print(f"Available: {', '.join(reports.keys())}")
        return

    fname, desc = entry
    path = os.path.join(_base, fname)
    if not os.path.exists(path):
        print(f"Report not found: {fname}")
        print(f"Run 'python -m udda.ctl gen {name}' first")
        return

    webbrowser.open(f"file://{os.path.abspath(path)}")
    print(f"Opened: {desc}")
