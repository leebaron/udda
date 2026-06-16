"""gen.py — Run generator scripts"""

import os
import sys
import subprocess


def gen_cmd(args: list = None):
    """Run a generator script for HTML reports."""
    _base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    generators = {
        "trace":    "gen_trace_graph.py",
        "analysis": "gen_analysis.py",
        "sil":      "gen_sil.py",
        "csl":      "gen_csl.py",
        "snapshot": "gen_snapshot.py",
    }

    name = args[0] if args else ""

    if not name or name == "list":
        print("Available generators:")
        for key, script in generators.items():
            path = os.path.join(_base, script)
            exists = os.path.exists(path)
            icon = "\033[92m✅\033[0m" if exists else "\033[91m❌\033[0m"
            print(f"  {icon} \033[1m{key:<10}\033[0m → {script}")
        if not name:
            print()
            print("Usage: python -m udda.ctl gen <name>")
        return

    script = generators.get(name)
    if not script:
        print(f"Unknown generator: {name}")
        print(f"Available: {', '.join(generators.keys())}")
        return

    path = os.path.join(_base, script)
    if not os.path.exists(path):
        print(f"Script not found: {script}")
        return

    subprocess.run([sys.executable, path])
