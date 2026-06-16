"""snapshot.py — Export system snapshot"""

import os
import sys


def snapshot_cmd(args: list = None):
    """Export full system snapshot."""
    _base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, _base)

    output_dir = args[0] if args else ""

    from gen_snapshot import generate
    generate(output_dir)
