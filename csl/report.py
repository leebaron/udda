"""
report.py — CSL Unified Report Builder

Combines Strategy Genomes + Risk Profiles + Feedback Signals
into a single standalone HTML report.
"""

from typing import Any
from .evolution import StrategyGenome
from .risk import RiskProfile
from .feedback import StrategySignalEvent


class CSLReportBuilder:
    """Builds the closed-loop strategy report (HTML)."""

    def build_html(self,
                   genomes: list[StrategyGenome],
                   profiles: list[RiskProfile],
                   signals: list[StrategySignalEvent]) -> str:
        """Generate standalone HTML report."""

        # Genomes table
        g_rows = ""
        for g in genomes:
            fitness_style = "green" if g.fitness > 0 else "red"
            source_style = "green" if g.source == "historical" else "yellow"
            g_rows += f"""
            <tr>
              <td>{g.id}</td>
              <td><span class="tag {source_style}">{g.source}</span></td>
              <td class="{fitness_style}">{g.expected_return:+.4f}</td>
              <td>{g.risk:.2%}</td>
              <td class="{fitness_style}">{g.fitness:+.4f}</td>
              <td>{g.sample_count}</td>
              <td><code style="font-size:11px">{g.signal_pattern}</code></td>
            </tr>"""

        # Risk profiles table
        p_rows = ""
        for p in profiles:
            rec_style = {"HOLD": "green", "MONITOR": "yellow", "REDUCE": "red", "AVOID": "red"}
            exp_label = f"{p.exposure:.1%}" if p.exposure > 0 else "—"
            p_rows += f"""
            <tr>
              <td>{p.strategy_id}</td>
              <td><span class="tag {rec_style[p.recommendation]}">{p.recommendation}</span></td>
              <td>{exp_label}</td>
              <td>{p.max_drawdown:.2%}</td>
              <td>{p.risk:.2%}</td>
              <td class="{'green' if p.expected_return > 0 else 'red'}">{p.expected_return:+.4f}</td>
            </tr>"""

        # Feedback signals
        s_rows = ""
        for s in signals:
            s_rows += f"""
            <div class="card">
              <div class="card-title">✍ {s.strategy_id}</div>
              <div class="meta">
                new_weight: <strong>{s.new_weight:.1%}</strong> |
                risk_cap: {s.risk_cap:.1%} |
                expected_return: {s.expected_return:+.4f} |
                type: {s.event_type}
              </div>
            </div>"""

        # Summary stats
        n_positive = sum(1 for g in genomes if g.fitness > 0)
        n_mutations = sum(1 for g in genomes if g.source == "mutation")
        exposed = sum(1 for p in profiles if p.exposure > 0)

        html = f"""<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CSCO CSL — Closed-loop Strategy Report</title>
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
  .summary-box {{ display: flex; gap: 16px; margin: 12px 0; flex-wrap: wrap; }}
  .stat {{ background: #334155; padding: 10px 16px; border-radius: 6px; }}
  .stat-label {{ color: #64748b; font-size: 11px; }}
  .stat-value {{ font-size: 18px; font-weight: 700; }}
</style>
<body>
<h1>🔄 CSCO Closed-loop Strategy Layer</h1>
<p class="subtitle">Evolution → Risk → Feedback — writes signals to ledger, controls nothing</p>

<div class="summary-box">
  <div class="stat"><div class="stat-label">Genomes</div><div class="stat-value">{len(genomes)}</div></div>
  <div class="stat"><div class="stat-label">Positive fitness</div><div class="stat-value">{n_positive}</div></div>
  <div class="stat"><div class="stat-label">Mutations</div><div class="stat-value">{n_mutations}</div></div>
  <div class="stat"><div class="stat-label">Exposed</div><div class="stat-value">{exposed}</div></div>
  <div class="stat"><div class="stat-label">Signals written</div><div class="stat-value">{len(signals)}</div></div>
</div>

<h2>🧬 Strategy Genomes</h2>
<div class="section">
<table>
  <tr><th>ID</th><th>Source</th><th>Expected Return</th><th>Risk</th><th>Fitness</th><th>Samples</th><th>Pattern</th></tr>
  {g_rows or '<tr><td colspan="7" style="text-align:center;color:#64748b">No genomes — need execution data</td></tr>'}
</table>
</div>

<h2>📉 Risk Profiles</h2>
<div class="section">
<table>
  <tr><th>Strategy</th><th>Rec</th><th>Exposure</th><th>Max Drawdown</th><th>Risk</th><th>Expected Return</th></tr>
  {p_rows or '<tr><td colspan="6" style="text-align:center;color:#64748b">No risk profiles available</td></tr>'}
</table>
</div>

<h2>✍ Feedback Loop (written to ledger)</h2>
<div class="section">
  {s_rows or '<p style="color:#64748b">No feedback signals written to ledger.</p>'}
  {f'<p style="color:#64748b;font-size:12px">Stored in: l2/strategy_signals.jsonl</p>' if signals else ''}
</div>
</body>
</html>"""
        return html
