#!/usr/bin/env python3
"""
gen_sil.py — Generate CSCO SIL v1 Strategy Intelligence Report

Usage:
  python gen_sil.py                              # default: sil_report.html
  python gen_sil.py output.html                  # custom path
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from trace.collector import trace_manager
from trace.builder import TraceBuilder
from analysis.pnl import PnLAnalyzer
from analysis.anomaly import AnomalyDetector
from sil.optimizer import StrategyOptimizer
from sil.portfolio import PortfolioIntelligence
from sil.research import AutoResearchAgent
from sil.report import SILReportBuilder


def generate(output_path: str = "sil_report.html"):
    """Run full SIL pipeline and generate HTML report."""
    events = trace_manager.peek()
    if not events:
        print("No trace events in buffer. Run some entries first.")
        return

    trace_map = TraceBuilder().build(events)

    # 1. PnL attribution (input for optimizer + research)
    pnl_analyzer = PnLAnalyzer()
    pnl_reports = pnl_analyzer.analyze(trace_map)
    print(f"[PnL] {len(pnl_reports)} traces attributed")

    # 2. Anomaly detection (input for research)
    detector = AnomalyDetector()
    anomalies = detector.detect(trace_map)
    print(f"[Anomaly] {len(anomalies)} detected")

    # 3. Strategy Optimizer
    optimizer = StrategyOptimizer()
    signals = optimizer.extract(pnl_reports)
    print(f"[Optimizer] {len(signals)} strategy signals extracted")

    # 4. Portfolio Intelligence
    portfolio = PortfolioIntelligence().allocate(signals)
    print(f"[Portfolio] {len(portfolio.allocations)} allocations, diversification={portfolio.diversification_score}")

    # 5. Auto Research Agent
    hypotheses = AutoResearchAgent().propose(anomalies, pnl_reports)
    print(f"[Research] {len(hypotheses)} hypotheses generated")

    # 6. Build report
    builder = SILReportBuilder()
    html = builder.build_html(signals, portfolio, hypotheses)
    with open(output_path, "w") as f:
        f.write(html)

    print(f"\n✅ {output_path}")
    print(f"   {len(signals)} signals | {len(portfolio.allocations)} allocations | {len(hypotheses)} hypotheses")
    return output_path


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "sil_report.html"
    generate(path)
