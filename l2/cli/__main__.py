"""
__main__.py — python -m udda.l2.cli entry
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from l2.cli.main import main

main()
