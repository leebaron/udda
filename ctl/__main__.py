"""__main__.py — uddactl entry point

Usage:
  python -m udda.ctl status
  python udda/ctl status
  python ctl/__main__.py status
"""

import sys
import os

# Ensure the parent of udda/ is on sys.path for -m to work
_script_dir = os.path.dirname(os.path.abspath(__file__))
_udda_dir = os.path.dirname(_script_dir)
_workspace_dir = os.path.dirname(_udda_dir)
# Add both udda/ and its parent to path
if _udda_dir not in sys.path:
    sys.path.insert(0, _udda_dir)
if _workspace_dir not in sys.path:
    sys.path.insert(0, _workspace_dir)

from udda.ctl.router import route


def main():
    if len(sys.argv) < 2:
        print("usage: uddactl <status|query|snapshot|report|gen>")
        print()
        print("Commands:")
        print("  status              System status (L1/L2/L3/TAL)")
        print("  query [--decision]  Query ledger events")
        print("  snapshot [dir]      Export system snapshot")
        print("  report [name]       Open HTML report in browser")
        print("  gen [name]          Run generator script")
        print()
        print("Examples:")
        print("  python -m udda.ctl status")
        print("  python -m udda.ctl query --decision approved")
        print("  python -m udda.ctl report sil")
        print("  python -m udda.ctl snapshot")
        print("  python -m udda.ctl gen csl")
        return

    cmd = sys.argv[1]
    args = sys.argv[2:]
    route(cmd, args)


if __name__ == "__main__":
    main()
