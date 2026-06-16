#!/usr/bin/env python3
"""
gen_trace_graph.py — Generate CSCO Trace Graph HTML

Usage:
  python gen_trace_graph.py              # default: trace_graph.html
  python gen_trace_graph.py output.html   # custom path
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from trace.collector import trace_manager
from trace.builder import TraceBuilder
from trace_ui.graph_builder import TraceGraphBuilder
from trace_ui.exporter import GraphExporter


def generate(output_path: str = "trace_graph.html"):
    """Build and export trace graph."""
    events = trace_manager.peek()
    if not events:
        print("No trace events in buffer. Run main.py entry() first.")
        return

    trace_map = TraceBuilder().build(events)
    graph_data = TraceGraphBuilder().build_flat(trace_map)

    # Build Graph object for HTML export
    graph = TraceGraphBuilder().build(trace_map)
    exporter = GraphExporter()
    html = exporter.to_html(graph)

    with open(output_path, "w") as f:
        f.write(html)

    print(f"✅ {output_path} — {len(graph.nodes)} nodes, {len(graph.edges)} edges")
    return output_path


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "trace_graph.html"
    generate(path)
