"""
exporter.py — Graph JSON / HTML export

Outputs the causal graph as JSON (for JS frontend)
or standalone HTML (self-contained D3.js viewer).
"""

import json
from typing import Any
from .graph_builder import Graph


class GraphExporter:
    """Export trace graph to JSON or standalone HTML."""

    def to_json(self, graph: Graph) -> str:
        """Export graph as JSON string."""
        return json.dumps({
            "nodes": [
                {"id": n.id, "layer": n.layer, "type": n.type,
                 "payload": n.payload, "trace_id": n.trace_id}
                for n in graph.nodes
            ],
            "edges": [
                {"from": e.from_id, "to": e.to_id, "trace_id": e.trace_id}
                for e in graph.edges
            ],
        }, indent=2, ensure_ascii=False)

    def to_html(self, graph: Graph) -> str:
        """Export graph as self-contained D3.js force-directed HTML."""
        graph_data = {
            "nodes": [
                {"id": n.id, "layer": n.layer, "type": n.type,
                 "trace_id": n.trace_id}
                for n in graph.nodes
            ],
            "edges": [
                {"from": e.from_id, "to": e.to_id}
                for e in graph.edges
            ],
        }
        graph_json = json.dumps(graph_data, indent=2)

        html = f"""<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CSCO Trace Graph</title>
<style>
  body {{ margin: 0; background: #0f172a; color: #e5e7eb; font: 14px/1.4 ui-sans-serif, sans-serif; }}
  #controls {{ position: fixed; top: 12px; left: 12px; background: #1e293b; padding: 8px 14px; border-radius: 8px; z-index: 10; font-size: 13px; }}
  #controls a {{ color: #60a5fa; text-decoration: none; margin-left: 8px; }}
  #controls a:hover {{ text-decoration: underline; }}
  .legend {{ display: inline-flex; gap: 12px; margin-left: 16px; }}
  .legend-item {{ display: flex; align-items: center; gap: 4px; }}
  .dot {{ width: 10px; height: 10px; border-radius: 50%; display: inline-block; }}
  .dot.L1 {{ background: #22c55e; }}
  .dot.L2 {{ background: #f97316; }}
  .dot.L3 {{ background: #3b82f6; }}
  svg {{ width: 100%; height: 100vh; }}
  line {{ stroke: #334155; stroke-width: 1.5; }}
  circle {{ stroke: #1e293b; stroke-width: 1.5; cursor: pointer; }}
  circle:hover {{ stroke: #fbbf24; stroke-width: 2.5; }}
  text {{ fill: #94a3b8; font-size: 10px; pointer-events: none; }}
  #tooltip {{ position: fixed; display: none; background: #1e293b; border: 1px solid #334155; border-radius: 6px; padding: 8px 12px; font-size: 12px; max-width: 400px; z-index: 100; }}
</style>
<body>
<div id="controls">
  <strong>🔍 CSCO Trace Graph</strong>
  <span class="legend">
    <span class="legend-item"><span class="dot L1"></span> L1 Truth</span>
    <span class="legend-item"><span class="dot L2"></span> L2 Ledger</span>
    <span class="legend-item"><span class="dot L3"></span> L3 Runtime</span>
  </span>
</div>
<div id="tooltip"></div>
<svg id="graph"></svg>
<script src="https://d3js.org/d3.v7.min.js"></script>
<script>
const graph = {graph_json};
const svg = d3.select("#graph");
const width = window.innerWidth;
const height = window.innerHeight;

const nodes = graph.nodes.map(d => ({{...d}}));
const links = graph.edges.map(d => ({{source: d.from, target: d.to}}));

const sim = d3.forceSimulation(nodes)
  .force("link", d3.forceLink(links).id(d => d.id).distance(120))
  .force("charge", d3.forceManyBody().strength(-200))
  .force("center", d3.forceCenter(width/2, height/2))
  .force("x", d3.forceX(width/2).strength(0.05))
  .force("y", d3.forceY(height/2).strength(0.05));

const link = svg.append("g")
  .selectAll("line")
  .data(links).enter().append("line");

const node = svg.append("g")
  .selectAll("circle")
  .data(nodes).enter()
  .append("circle")
  .attr("r", 7)
  .attr("fill", d => {{
    if (d.layer === "L1") return "#22c55e";
    if (d.layer === "L2") return "#f97316";
    return "#3b82f6";
  }})
  .call(d3.drag()
    .on("start", (e, d) => {{ if (!e.active) sim.alphaTarget(0.3).restart(); d.fx = d.x; d.fy = d.y; }})
    .on("drag", (e, d) => {{ d.fx = e.x; d.fy = e.y; }})
    .on("end", (e, d) => {{ if (!e.active) sim.alphaTarget(0); d.fx = null; d.fy = null; }})
  )
  .on("mouseover", (e, d) => {{
    const tip = d3.select("#tooltip");
    tip.style("display", "block")
      .style("left", (e.pageX + 14) + "px")
      .style("top", (e.pageY - 14) + "px")
      .html(`<b>${{d.layer}} — ${{d.type}}</b><br/>trace: ${{d.trace_id}}`);
  }})
  .on("mouseout", () => d3.select("#tooltip").style("display", "none"));

node.append("title").text(d => JSON.stringify(d));

sim.on("tick", () => {{
  link.attr("x1", d => d.source.x).attr("y1", d => d.source.y)
      .attr("x2", d => d.target.x).attr("y2", d => d.target.y);
  node.attr("cx", d => d.x).attr("cy", d => d.y);
}});
</script>
</body>
</html>"""
        return html
