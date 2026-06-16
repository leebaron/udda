"""
report.py — Unified Analysis Report Builder

Combines PnL attribution, replay view, and anomaly detection
into a single standalone HTML report.
"""

import json
from typing import Any
from .pnl import PnLReport
from .anomaly import Anomaly


class ReportBuilder:
    """Builds the three-in-one analysis report (HTML)."""

    def build_html(self,
                   pnl_reports: list[PnLReport],
                   replay_events: list[dict],
                   anomalies: list[Anomaly],
                   replay_summary: dict) -> str:
        """Generate standalone HTML report."""

        # PnL section
        pnl_rows = ""
        for r in pnl_reports:
            pnl_rows += f"""
            <div class="card">
              <div class="card-title">Trace {r.trace_id} — Total PnL: <span class="{'green' if r.total_pnl >= 0 else 'red'}">{r.total_pnl:+.2f}</span></div>
              <table><tr><th>Layer</th><th>Event</th><th>PnL</th><th>Weight</th><th>Type</th></tr>
            """
            for c in r.contributions:
                pnl_rows += f"<tr><td>{c.layer}</td><td>{c.event_type}</td><td class=\"{'green' if c.pnl >= 0 else 'red'}\">{c.pnl:+.4f}</td><td>{c.weight:.2%}</td><td>{c.contribution_type}</td></tr>"
            pnl_rows += "</table></div>"

        # Replay section
        replay_rows = ""
        for i, step in enumerate(replay_events[:50]):
            replay_rows += f"""
            <div class="event-line">
              <span class="step-num">#{i+1}</span>
              <span class="layer-badge {step['layer']}">{step['layer']}</span>
              <span class="event-type">{step['event_type']}</span>
              <code>{step['payload_summary']}</code>
            </div>
            """
        if len(replay_events) > 50:
            replay_rows += f"<p>... and {len(replay_events) - 50} more events</p>"

        # Anomaly section
        anomaly_rows = ""
        for a in anomalies:
            risk_style = {"high": "danger", "medium": "warning", "low": "info"}
            anomaly_rows += f"""
            <div class="card">
              <div class="card-title"><span class="risk-{risk_style[a.risk]}">⚠ {a.risk.upper()}</span> {a.reason}</div>
              <table><tr><th>Trace</th><th>Layer</th><th>Event</th></tr>
              <tr><td>{a.trace_id}</td><td>{a.layer}</td><td>{a.event_type}</td></tr>
              </table>
            </div>
            """

        if not anomaly_rows:
            anomaly_rows = '<p style="color: #22c55e; font-size: 16px;">✅ No anomalies detected.</p>'

        pnl_summary = f"{len(pnl_reports)} traces analyzed, total PnL: {sum(r.total_pnl for r in pnl_reports):+.2f}"

        html = f"""<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CSCO Value Layer v1 — Analysis Report</title>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ font: 14px/1.5 ui-sans-serif, sans-serif; background: #0f172a; color: #e5e7eb; padding: 32px 20px; max-width: 1100px; margin: 0 auto; }}
  h1 {{ color: #f1f5f9; font-size: 22px; margin-bottom: 4px; }}
  h2 {{ color: #94a3b8; font-size: 16px; font-weight: 600; margin: 28px 0 12px; border-bottom: 1px solid #334155; padding-bottom: 6px; }}
  .subtitle {{ color: #64748b; font-size: 13px; margin-bottom: 20px; }}
  .section {{ background: #1e293b; border-radius: 8px; padding: 16px; margin-bottom: 20px; }}
  .card {{ background: #334155; border-radius: 6px; padding: 12px; margin: 8px 0; }}
  .card-title {{ font-weight: 600; margin-bottom: 8px; font-size: 14px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
  th, td {{ text-align: left; padding: 4px 8px; border-bottom: 1px solid #475569; }}
  th {{ color: #94a3b8; font-weight: 500; }}
  .green {{ color: #22c55e; }}
  .red {{ color: #ef4444; }}
  .event-line {{ display: flex; gap: 8px; padding: 4px 0; font-size: 12px; border-bottom: 1px solid #334155; align-items: center; }}
  .step-num {{ color: #64748b; min-width: 32px; }}
  .layer-badge {{ padding: 1px 6px; border-radius: 3px; font-weight: 600; font-size: 11px; min-width: 24px; text-align: center; }}
  .layer-badge.L1 {{ background: #166534; color: #bbf7d0; }}
  .layer-badge.L2 {{ background: #92400e; color: #fed7aa; }}
  .layer-badge.L3 {{ background: #1d4ed8; color: #bfdbfe; }}
  .event-type {{ color: #94a3b8; min-width: 70px; }}
  code {{ color: #cbd5e1; font-size: 11px; word-break: break-all; }}
  .risk-danger {{ color: #ef4444; background: #450a0a; padding: 2px 8px; border-radius: 4px; }}
  .risk-warning {{ color: #f97316; background: #431407; padding: 2px 8px; border-radius: 4px; }}
  .risk-info {{ color: #60a5fa; background: #172554; padding: 2px 8px; border-radius: 4px; }}
</style>
<body>
<h1>🔍 CSCO Value Layer v1 — Analysis Report</h1>
<p class="subtitle">PnL Attribution + Replay + Anomaly Detection</p>

<div class="section">
  <strong>Replay Summary:</strong> {replay_summary.get('total_traces', 0)} traces,
  {replay_summary.get('total_events', 0)} events,
  layers: {', '.join(replay_summary.get('layers', []))}
</div>

<h2>📈 PnL Causal Attribution</h2>
<div class="section">{pnl_rows or '<p>No execution data to attribute.</p>'}</div>
<p style="color:#64748b;font-size:12px">{pnl_summary}</p>

<h2>🔁 Replay Timeline</h2>
<div class="section">{replay_rows or '<p>No replay events.</p>'}</div>

<h2>🧠 Anomaly Detection</h2>
<div class="section">{anomaly_rows}</div>
</body>
</html>"""
        return html
