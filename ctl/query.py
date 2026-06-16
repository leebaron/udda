"""query.py — Unified query command (proxy to l2-cli)"""

import os
import sys
import subprocess


def query_cmd(args: list):
    """Proxy to l2-cli for ledger queries."""
    _base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cli_path = os.path.join(_base, "l2-cli")

    # Default to 'query' subcommand if first arg is a flag
    if args and args[0].startswith("--"):
        args = ["query"] + args
    elif not args:
        args = ["query"]

    if os.path.exists(cli_path):
        cmd = [cli_path] + args
        subprocess.run(cmd)
    else:
        # Fallback: direct import
        sys.path.insert(0, _base)
        from l2.cli.main import main
        sys.argv = ["l2-cli"] + args
        main()
