#!/usr/bin/env python3
"""
trace_viewer.py — CSCO Trace Viewer

Generates a self-contained HTML file with the full trace history.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from trace.collector import trace_manager
from trace.builder import TraceBuilder
from trace.renderer import TraceRenderer


def generate(output_path: str = "trace_output.html"):
    """Flush traces, build chains, render HTML, write to file."""
    events = trace_manager.flush()
    if not events:
        print("No trace events found in buffer.")
        return

    builder = TraceBuilder()
    trace_map = builder.build(events)

    renderer = TraceRenderer()
    html = renderer.to_html(trace_map)

    with open(output_path, "w") as f:
        f.write(html)

    print(f"✅ Trace written to {output_path}")
    print(f"   {len(events)} events across {len(trace_map)} traces")
    return output_path


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "trace_output.html"
    generate(path)
