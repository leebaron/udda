"""
renderer.py — Trace HTML Renderer

Outputs a standalone HTML timeline of all traces.
Can also output JSON for programmatic use.
"""

import json
from typing import Any
from .schema import TraceEvent


class TraceRenderer:
    """
    Renders trace data as standalone HTML (timeline view)
    or JSON (for programmatic consumption).
    """

    def to_html(self, trace_map: dict[str, list[TraceEvent]]) -> str:
        """Render trace map as standalone HTML timeline."""
        html = """<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CSCO Trace</title>
<style>
  body { font: 14px/1.5 ui-sans-serif, system-ui, sans-serif;
         background: #0f172a; color: #e5e7eb; max-width: 960px; margin: 32px auto; padding: 0 20px; }
  h1 { color: #94a3b8; font-weight: 600; font-size: 20px; }
  h2 { color: #e2e8f0; font-size: 16px; border-bottom: 1px solid #334155; padding-bottom: 4px; }
  .trace { margin: 20px 0; padding: 12px; background: #1e293b; border-radius: 8px; }
  .event { display: flex; gap: 8px; padding: 6px 0; align-items: flex-start; border-bottom: 1px solid #334155; }
  .event:last-child { border: none; }
  .layer { font-weight: 600; padding: 2px 8px; border-radius: 4px; font-size: 12px; white-space: nowrap; }
  .L1 { background: #166534; color: #bbf7d0; }
  .L2 { background: #92400e; color: #fed7aa; }
  .L3 { background: #1d4ed8; color: #bfdbfe; }
  .etype { color: #94a3b8; font-size: 12px; min-width: 70px; }
  .payload { font-size: 12px; color: #cbd5e1; font-family: monospace; white-space: pre-wrap; word-break: break-all; max-height: 80px; overflow-y: auto; }
</style>
<body>
<h1>🔍 CSCO Trace</h1>
<p style="color:#64748b;font-size:13px">L1 input → L2 classify → L2 ledger → L3 execute</p>
"""
        for trace_id, events in trace_map.items():
            html += f'<div class="trace"><h2>Trace {trace_id}</h2>'
            for e in events:
                layer = e.layer
                payload_str = json.dumps(e.payload, indent=2, ensure_ascii=False) if not isinstance(e.payload, str) else e.payload
                if len(payload_str) > 500:
                    payload_str = payload_str[:500] + "..."
                html += f'''
                <div class="event">
                  <span class="layer {layer}">{layer}</span>
                  <span class="etype">{e.event_type}</span>
                  <span class="payload">{payload_str}</span>
                </div>'''
            html += '</div>'

        html += "</body></html>"
        return html

    def to_json(self, trace_map: dict[str, list[TraceEvent]]) -> str:
        """Render trace map as JSON."""
        output = {}
        for trace_id, events in trace_map.items():
            output[trace_id] = [
                {
                    "layer": e.layer,
                    "event_type": e.event_type,
                    "timestamp": e.timestamp,
                    "payload": e.payload,
                }
                for e in events
            ]
        return json.dumps(output, indent=2, ensure_ascii=False)
