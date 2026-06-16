#!/usr/bin/env python3
"""
gen_analysis.py — Generate CSCO Value Layer v1 Analysis Report

Usage:
  python gen_analysis.py                          # default: analysis_report.html
  python gen_analysis.py output.html              # custom path
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from trace.collector import trace_manager
from trace.builder import TraceBuilder
from analysis.pnl import PnLAnalyzer
from analysis.replay import ReplayEngine
from analysis.anomaly import AnomalyDetector
from analysis.report import ReportBuilder


def generate(output_path: str = "analysis_report.html"):
    """Run all three analyses and generate HTML report."""
    events = trace_manager.peek()
    if not events:
        print("No trace events in buffer. Run some entries first.")
        return

    trace_map = TraceBuilder().build(events)

    # 1. PnL Attribution
    pnl_analyzer = PnLAnalyzer()
    pnl_reports = pnl_analyzer.analyze(trace_map)
    print(f"[PnL] {len(pnl_reports)} traces attributed")

    # 2. Replay
    replay_engine = ReplayEngine()
    replay_events = list(replay_engine.replay(trace_map))
    replay_summary = replay_engine.summary(trace_map)
    print(f"[Replay] {len(replay_events)} events across {replay_summary['total_traces']} traces")

    # 3. Anomaly Detection
    detector = AnomalyDetector()
    anomalies = detector.detect(trace_map)
    print(f"[Anomaly] {len(anomalies)} detected")

    # 4. Build report
    builder = ReportBuilder()
    html = builder.build_html(pnl_reports, replay_events, anomalies, replay_summary)

    with open(output_path, "w") as f:
        f.write(html)

    print(f"\n✅ {output_path}")
    print(f"   {len(pnl_reports)} PnL attributions | {len(replay_events)} replay steps | {len(anomalies)} anomalies")
    return output_path


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "analysis_report.html"
    generate(path)
