#!/usr/bin/env python3
"""
gen_csl.py — Generate CSCO CSL Closed-loop Strategy Report

Usage:
  python gen_csl.py                          # default: csl_report.html
  python gen_csl.py output.html              # custom path
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from trace.collector import trace_manager
from trace.builder import TraceBuilder
from analysis.pnl import PnLAnalyzer
from analysis.anomaly import AnomalyDetector
from sil.optimizer import StrategyOptimizer
from csl.evolution import StrategyEvolutionEngine
from csl.risk import RiskEngine
from csl.feedback import StrategyFeedbackLoop
from csl.report import CSLReportBuilder


def generate(output_path: str = "csl_report.html"):
    """Run full CSL closed-loop pipeline."""
    events = trace_manager.peek()
    if not events:
        print("No trace events in buffer. Run some entries first.")
        return

    trace_map = TraceBuilder().build(events)

    # 1. Analysis inputs
    pnl_analyzer = PnLAnalyzer()
    pnl_reports = pnl_analyzer.analyze(trace_map)
    print(f"[PnL] {len(pnl_reports)} traces attributed")

    detector = AnomalyDetector()
    anomalies = detector.detect(trace_map)
    print(f"[Anomaly] {len(anomalies)} detected")

    # 2. Strategy signals (from SIL)
    optimizer = StrategyOptimizer()
    signals = optimizer.extract(pnl_reports)
    print(f"[Signals] {len(signals)} strategy signals")

    # 3. Evolution Engine (A + C)
    engine = StrategyEvolutionEngine()
    genomes = engine.evolve(signals, anomalies)
    print(f"[Evolution] {len(genomes)} genomes (positive: {sum(1 for g in genomes if g.fitness > 0)})")

    # 4. Risk Engine (B)
    risk_engine = RiskEngine()
    profiles = risk_engine.compute(genomes)
    print(f"[Risk] {len(profiles)} profiles (exposed: {sum(1 for p in profiles if p.exposure > 0)})")

    # 5. Feedback Loop (close the loop)
    feedback = StrategyFeedbackLoop()
    loop_signals = feedback.update_weights(profiles)
    print(f"[Feedback] {len(loop_signals)} signals written to ledger")

    # 6. Build report
    builder = CSLReportBuilder()
    html = builder.build_html(genomes, profiles, loop_signals)
    with open(output_path, "w") as f:
        f.write(html)

    print(f"\n✅ {output_path}")
    return output_path


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "csl_report.html"
    generate(path)
