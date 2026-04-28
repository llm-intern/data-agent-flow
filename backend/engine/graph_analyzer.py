"""
Graph Analyzer - topological analysis of FlowIR graphs.

Provides: topo_sort, topo_levels, detect_cycle, get_entry_nodes, get_exit_nodes.
"""
from __future__ import annotations

from collections import defaultdict, deque
from typing import Dict, List, Set

from engine.ir import FlowIR


class GraphAnalyzer:
    """Static analysis methods for FlowIR graphs."""

    @staticmethod
    def _build_adjacency(flow: FlowIR) -> Dict[str, List[str]]:
        """Build adjacency list: node_id -> list of successor node_ids."""
        adj: Dict[str, List[str]] = {n.id: [] for n in flow.nodes}
        for e in flow.edges:
            if e.source in adj:
                adj[e.source].append(e.target)
        return adj

    @staticmethod
    def _build_in_degree(flow: FlowIR) -> Dict[str, int]:
        """Compute in-degree for each node."""
        in_deg: Dict[str, int] = {n.id: 0 for n in flow.nodes}
        for e in flow.edges:
            if e.target in in_deg:
                in_deg[e.target] += 1
        return in_deg

    @staticmethod
    def topo_sort(flow: FlowIR) -> List[str]:
        """Kahn's algorithm for topological sort.

        Returns node IDs in topological order.
        Raises ValueError if the graph contains a cycle.
        """
        in_deg = GraphAnalyzer._build_in_degree(flow)
        adj = GraphAnalyzer._build_adjacency(flow)

        queue = deque([nid for nid, deg in in_deg.items() if deg == 0])
        result = []

        while queue:
            node_id = queue.popleft()
            result.append(node_id)
            for succ in adj.get(node_id, []):
                in_deg[succ] -= 1
                if in_deg[succ] == 0:
                    queue.append(succ)

        if len(result) != len(flow.nodes):
            raise ValueError("Graph contains a cycle")

        return result

    @staticmethod
    def topo_levels(flow: FlowIR) -> List[List[str]]:
        """Compute topological levels for parallel execution.

        Returns a list of levels, where each level is a list of node IDs
        that can be executed in parallel.

        Level 0: nodes with no predecessors
        Level k: nodes whose predecessors are all in levels < k
        """
        in_deg = GraphAnalyzer._build_in_degree(flow)
        adj = GraphAnalyzer._build_adjacency(flow)

        current_level = [nid for nid, deg in in_deg.items() if deg == 0]
        levels = []

        while current_level:
            # Sort for deterministic output
            current_level.sort()
            levels.append(list(current_level))
            next_level = []
            for node_id in current_level:
                for succ in adj.get(node_id, []):
                    in_deg[succ] -= 1
                    if in_deg[succ] == 0:
                        next_level.append(succ)
            current_level = next_level

        if sum(len(lvl) for lvl in levels) != len(flow.nodes):
            raise ValueError("Graph contains a cycle")

        return levels

    @staticmethod
    def detect_cycle(flow: FlowIR) -> bool:
        """Detect if the graph contains a cycle using DFS."""
        adj = GraphAnalyzer._build_adjacency(flow)
        node_ids = {n.id for n in flow.nodes}

        WHITE, GRAY, BLACK = 0, 1, 2
        color: Dict[str, int] = {nid: WHITE for nid in node_ids}

        def dfs(node: str) -> bool:
            color[node] = GRAY
            for succ in adj.get(node, []):
                if succ not in color:
                    continue
                if color[succ] == GRAY:
                    return True  # back edge = cycle
                if color[succ] == WHITE and dfs(succ):
                    return True
            color[node] = BLACK
            return False

        for nid in node_ids:
            if color[nid] == WHITE:
                if dfs(nid):
                    return True
        return False

    @staticmethod
    def get_entry_nodes(flow: FlowIR) -> List[str]:
        """Get nodes with no incoming edges (entry points)."""
        has_incoming: Set[str] = set()
        for e in flow.edges:
            has_incoming.add(e.target)
        return [n.id for n in flow.nodes if n.id not in has_incoming]

    @staticmethod
    def get_exit_nodes(flow: FlowIR) -> List[str]:
        """Get nodes with no outgoing edges (exit points)."""
        has_outgoing: Set[str] = set()
        for e in flow.edges:
            has_outgoing.add(e.source)
        return [n.id for n in flow.nodes if n.id not in has_outgoing]
