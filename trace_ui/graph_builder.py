"""
graph_builder.py — Trace → Causal Graph Builder

Converts flat trace event list into a structured Node + Edge graph.
Each trace_id becomes a directed chain: L1 → L2 → L3.
"""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Node:
    id: str
    layer: str      # L1 / L2 / L3
    type: str       # input / classify / ledger / execute
    payload: Any
    trace_id: str = ""


@dataclass
class Edge:
    from_id: str
    to_id: str
    trace_id: str = ""


@dataclass
class Graph:
    nodes: list[Node] = field(default_factory=list)
    edges: list[Edge] = field(default_factory=list)


class TraceGraphBuilder:
    """
    Builds a causal execution graph from trace event map.

    Input:  trace_map (from TraceBuilder.build())
            {trace_id: [TraceEvent, TraceEvent, ...]}

    Output: Graph(nodes=[...], edges=[...])
    """

    def build(self, trace_map: dict[str, list]) -> Graph:
        nodes = []
        edges = []

        for trace_id, events in trace_map.items():
            prev_node_id = None

            for idx, e in enumerate(events):
                node_id = f"{trace_id}_{e.layer}_{e.event_type}_{idx}"

                node = Node(
                    id=node_id,
                    layer=e.layer,
                    type=e.event_type,
                    payload=e.payload,
                    trace_id=trace_id,
                )
                nodes.append(node)

                if prev_node_id:
                    edges.append(Edge(
                        from_id=prev_node_id,
                        to_id=node_id,
                        trace_id=trace_id,
                    ))

                prev_node_id = node_id

        return Graph(nodes, edges)

    def build_flat(self, trace_map: dict[str, list]) -> dict:
        """Return graph as plain dict (for JSON export)."""
        graph = self.build(trace_map)
        return {
            "nodes": [
                {"id": n.id, "layer": n.layer, "type": n.type,
                 "payload": n.payload, "trace_id": n.trace_id}
                for n in graph.nodes
            ],
            "edges": [
                {"from": e.from_id, "to": e.to_id, "trace_id": e.trace_id}
                for e in graph.edges
            ],
        }
