"""
report.py — SIL Unified Report Builder

Combines Strategy Signals + Portfolio Allocation + Research Hypotheses
into a single standalone HTML report.
"""

import json
from typing import Any
from .optimizer import StrategySignal
from .portfolio import Portfolio, PortfolioAllocation
from .research import Hypothesis


class SILReportBuilder:
    """Builds the three-in-one SIL report (HTML)."""

    def build_html(self,
                   signals: list[StrategySignal],
                   portfolio: Portfolio,
                   hypotheses: list[Hypothesis]) -> str:
        """Generate standalone HTML report."""

        # Strategy Signals table
        signal_rows = ""
        for s in signals:
            rec_style = {"PREFER": "green", "AVOID": "red", "MONITOR": "yellow"}
            signal_rows += f"""
            <tr>
              <td>{s.pattern_id}</td>
              <td>{s.layer}</td>
              <td>{s.event_type}</td>
              <td class="{rec_style[s.recommendation]}">{s.expected_pnl:+.4f}</td>
              <td>{s.confidence:.0%}</td>
              <td>{s.sample_count}</td>
              <td><span class="tag {rec_style[s.recommendation]}">{s.recommendation}</span></td>
            </tr>"""

        # Portfolio table
        port_rows = ""
        for a in portfolio.allocations:
            risk_color = "red" if a.risk > 0.5 else "green" if a.risk < 0.2 else "yellow"
            port_rows += f"""
            <tr>
              <td>{a.strategy_id}</td>
              <td>{a.weight:.2%}</td>
              <td class="green">{a.expected_pnl:+.4f}</td>
              <td class="{risk_color}">{a.risk:.2%}</td>
              <td style="color:#94a3b8;font-size:11px">{a.rationale}</td>
            </tr>"""

        port_summary = ""
        if portfolio.allocations:
            port_summary = f"Diversification score: {portfolio.diversification_score:.3f} ({'well diversified' if portfolio.diversification_score > 0.5 else 'concentrated'})"
        else:
            port_summary = "No positive signals to allocate."

        # Research hypotheses
        h_rows = ""
        for h in hypotheses:
            risk_label = {"high": "danger", "medium": "warning", "low": "info"}
            h_rows += f"""
            <div class="card">
              <div class="card-title">
                <span class="risk-{risk_label[h.risk_level]}">⚡ {h.risk_level.upper()}</span>
                {h.hypothesis}
              </div>
              <div class="meta">
                based on: {h.based_on}<br/>
                validate: {h.validation_method} | confidence: {h.confidence:.0%}
              </div>
            </div>"""

        if not h_rows:
            h_rows = '<p style="color:#22c55e">✅ System stable, no hypotheses generated.</p>'

        html = f"""<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CSCO SIL v1 — Strategy Intelligence Report</title>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ font: 14px/1.5 ui-sans-serif, sans-serif; background: #0f172a; color: #e5e7eb; padding: 32px 20px; max-width: 1100px; margin: 0 auto; }}
  h1 {{ color: #f1f5f9; font-size: 22px; margin-bottom: 4px; }}
  h2 {{ color: #94a3b8; font-size: 16px; font-weight: 600; margin: 28px 0 12px; border-bottom: 1px solid #334155; padding-bottom: 6px; }}
  .subtitle {{ color: #64748b; font-size: 13px; margin-bottom: 20px; }}
  .section {{ background: #1e293b; border-radius: 8px; padding: 16px; margin-bottom: 20px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
  th, td {{ text-align: left; padding: 6px 8px; border-bottom: 1px solid #475569; }}
  th {{ color: #94a3b8; font-weight: 500; }}
  .green {{ color: #22c55e; font-weight: 600; }}
  .red {{ color: #ef4444; font-weight: 600; }}
  .yellow {{ color: #facc15; font-weight: 600; }}
  .tag {{ padding: 1px 6px; border-radius: 3px; font-size: 11px; }}
  .tag.green {{ background: #052e16; }}
  .tag.red {{ background: #450a0a; }}
  .tag.yellow {{ background: #422006; }}
  .card {{ background: #334155; border-radius: 6px; padding: 12px; margin: 8px 0; }}
  .card-title {{ font-weight: 600; margin-bottom: 6px; font-size: 14px; }}
  .meta {{ color: #64748b; font-size: 12px; line-height: 1.6; }}
  .risk-danger {{ color: #ef4444; background: #450a0a; padding: 2px 8px; border-radius: 4px; font-size: 11px; }}
  .risk-warning {{ color: #f97316; background: #431407; padding: 2px 8px; border-radius: 4px; font-size: 11px; }}
  .risk-info {{ color: #60a5fa; background: #172554; padding: 2px 8px; border-radius: 4px; font-size: 11px; }}
  .summary-box {{ display: flex; gap: 16px; margin: 12px 0; flex-wrap: wrap; }}
  .stat {{ background: #334155; padding: 10px 16px; border-radius: 6px; }}
  .stat-label {{ color: #64748b; font-size: 11px; }}
  .stat-value {{ font-size: 18px; font-weight: 700; }}
</style>
<body>
<h1>🧠 CSCO Strategy Intelligence Layer v1</h1>
<p class="subtitle">Strategy Optimizer + Portfolio Intelligence + Auto Research Agent</p>

<div class="summary-box">
  <div class="stat"><div class="stat-label">Signals</div><div class="stat-value">{len(signals)}</div></div>
  <div class="stat"><div class="stat-label">Allocations</div><div class="stat-value">{len(portfolio.allocations)}</div></div>
  <div class="stat"><div class="stat-label">Hypotheses</div><div class="stat-value">{len(hypotheses)}</div></div>
  {f'<div class="stat"><div class="stat-label">Diversification</div><div class="stat-value">{portfolio.diversification_score:.2f}</div></div>' if portfolio.allocations else ''}
</div>

<h2>🧠 Strategy Optimizer</h2>
<div class="section">
<table>
  <tr><th>Pattern</th><th>Layer</th><th>Type</th><th>Expected PnL</th><th>Confidence</th><th>Samples</th><th>Recommendation</th></tr>
  {signal_rows or '<tr><td colspan="7" style="text-align:center;color:#64748b">No strategy signals — need execution data</td></tr>'}
</table>
</div>

<h2>📊 Portfolio Intelligence</h2>
<div class="section">
<p style="color:#64748b;font-size:12px;margin-bottom:8px">{port_summary}</p>
<table>
  <tr><th>Strategy</th><th>Weight</th><th>Expected PnL</th><th>Risk</th><th>Rationale</th></tr>
  {port_rows or '<tr><td colspan="5" style="text-align:center;color:#64748b">No allocations available</td></tr>'}
</table>
</div>

<h2>🤖 Auto Research Hypotheses</h2>
<div class="section">
  {h_rows}
</div>
</body>
</html>"""
        return html
