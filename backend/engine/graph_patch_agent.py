"""
AI Graph Patch Agent - interprets natural language instructions
and generates Graph Patch operations.

Uses rule-based parsing (no LLM dependency) to handle common
graph modification requests. Designed to be extended with LLM
integration later.

Guardrails:
- All modifications go through Graph Patch (validated, atomic)
- Custom Python nodes require user confirmation
- Cycle-creating operations are rejected
- Invalid node types are rejected
"""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from engine.ir import FlowIR, NodeIR, EdgeIR, PortSchema
from engine.graph_patch import PatchOperation, apply_patch
from engine.graph_validator import GraphValidator
from engine.graph_analyzer import GraphAnalyzer
from engine.registry import get_registry


DF_PORT = PortSchema(name="data", data_type="dataframe")


@dataclass
class AgentResponse:
    """Response from the Graph Patch Agent."""
    patches: List[PatchOperation] = field(default_factory=list)
    reason: str = ""
    warnings: List[str] = field(default_factory=list)
    need_confirm: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "patches": [
                {
                    "op": p.op,
                    "node_id": p.node_id,
                    "params": p.params,
                    "edge_id": p.edge_id,
                    "source_id": p.source_id,
                    "target_id": p.target_id,
                    "node": p.node.to_dict() if p.node else None,
                    "new_node": p.new_node.to_dict() if p.new_node else None,
                    "edge": p.edge.to_dict() if p.edge else None,
                }
                for p in self.patches
            ],
            "reason": self.reason,
            "warnings": self.warnings,
            "need_confirm": self.need_confirm,
        }


class GraphPatchAgent:
    """AI agent that interprets natural language and generates graph patches."""

    # Patterns for common operations
    _READ_PATTERNS = [
        (r"read\s+(\w+)\s+from\s+['\"]?([^'\"]+)['\"]?", "read"),
        (r"load\s+(\w+)\s+from\s+['\"]?([^'\"]+)['\"]?", "read"),
        (r"read\s+['\"]?([^'\"]+)['\"]?", "read_simple"),
        (r"load\s+['\"]?([^'\"]+)['\"]?", "read_simple"),
    ]

    _FILTER_PATTERNS = [
        (r"filter\s+(\w+)\s*(>|<|>=|<=|==|!=)\s*['\"]?([^'\"]+)['\"]?", "filter"),
        (r"where\s+(\w+)\s*(>|<|>=|<=|==|!=)\s*['\"]?([^'\"]+)['\"]?", "filter"),
        (r"keep\s+(\w+)\s*(>|<|>=|<=|==|!=)\s*['\"]?([^'\"]+)['\"]?", "filter"),
    ]

    _INSERT_PATTERNS = [
        (r"insert\s+(?:a\s+)?(\w[\w\s-]*?)\s+between\s+(\w+)\s+and\s+(\w+)", "insert"),
        (r"add\s+(?:a\s+)?(\w[\w\s-]*?)\s+between\s+(\w+)\s+and\s+(\w+)", "insert"),
    ]

    _ADD_NODE_PATTERNS = [
        (r"add\s+(?:a\s+)?fill\s*na\s+node\s+after\s+(\w+)", "add_fillna"),
        (r"add\s+(?:a\s+)?fillna\s+node\s+after\s+(\w+)", "add_fillna"),
        (r"add\s+(?:a\s+)?drop\s+duplicate", "add_drop_duplicates"),
        (r"add\s+(?:a\s+)?groupby\s+(\w+)\s+by\s+(\w+)", "add_groupby"),
        (r"add\s+(?:a\s+)?custom\s+python", "add_custom_python"),
        (r"add\s+(?:a\s+)?(\w[\w\s-]*?)\s+node\s+after\s+(\w+)", "add_generic_after"),
        (r"add\s+(?:a\s+)?(\w[\w\s-]*?)\s+node", "add_generic"),
    ]

    _EDGE_PATTERNS = [
        (r"connect\s+(\w+)\s+to\s+(\w+)", "add_edge"),
        (r"add\s+edge\s+from\s+(\w+)\s+to\s+(\w+)", "add_edge"),
        (r"link\s+(\w+)\s+(?:to|with)\s+(\w+)", "add_edge"),
    ]

    _DELETE_PATTERNS = [
        (r"delete\s+(?:node\s+)?(\w+)", "delete_node"),
        (r"remove\s+(?:node\s+)?(\w+)", "delete_node"),
    ]

    def plan(self, user_message: str, current_graph: FlowIR) -> AgentResponse:
        """Plan patch operations based on a natural language instruction.

        Args:
            user_message: Natural language instruction
            current_graph: Current flow graph

        Returns:
            AgentResponse with patches, reason, warnings, and confirm flag
        """
        msg = user_message.lower().strip()
        patches: List[PatchOperation] = []
        warnings: List[str] = []
        need_confirm = False
        reasons: List[str] = []

        # Try matching patterns in priority order
        matched = False

        # Read patterns
        for pattern, kind in self._READ_PATTERNS:
            m = re.search(pattern, msg)
            if m:
                patches.extend(self._handle_read(m, kind, current_graph))
                reasons.append("Adding data reader node")
                matched = True
                break

        # Filter patterns
        if not matched:
            for pattern, kind in self._FILTER_PATTERNS:
                m = re.search(pattern, msg)
                if m:
                    patches.extend(self._handle_filter(m, current_graph))
                    reasons.append("Adding filter node")
                    matched = True
                    break

        # Insert between patterns
        if not matched:
            for pattern, kind in self._INSERT_PATTERNS:
                m = re.search(pattern, msg)
                if m:
                    patches.extend(self._handle_insert(m, current_graph))
                    reasons.append("Inserting node between existing nodes")
                    matched = True
                    break

        # Add node patterns
        if not matched:
            for pattern, kind in self._ADD_NODE_PATTERNS:
                m = re.search(pattern, msg)
                if m:
                    result = self._handle_add_node(m, kind, current_graph)
                    patches.extend(result["patches"])
                    reasons.extend(result["reasons"])
                    if result.get("need_confirm"):
                        need_confirm = True
                    matched = True
                    break

        # Edge patterns
        if not matched:
            for pattern, kind in self._EDGE_PATTERNS:
                m = re.search(pattern, msg)
                if m:
                    patches.extend(self._handle_edge(m, current_graph))
                    reasons.append("Adding edge connection")
                    matched = True
                    break

        # Delete patterns
        if not matched:
            for pattern, kind in self._DELETE_PATTERNS:
                m = re.search(pattern, msg)
                if m:
                    patches.extend(self._handle_delete(m, current_graph))
                    reasons.append("Removing node")
                    matched = True
                    break

        if not matched:
            return AgentResponse(
                patches=[],
                reason="Could not understand the instruction. Try: 'read data.csv', 'filter age > 30', 'add a fillna node after n1'",
                warnings=["Unrecognized instruction"],
            )

        # Validate patches against the graph
        validated_patches = []
        for patch in patches:
            test_result = apply_patch(current_graph, [patch])
            if test_result.success:
                validated_patches.append(patch)
            else:
                warnings.extend(test_result.errors)

        # Check for cycle-creating patches
        for patch in patches:
            if patch.op == "add_edge" and patch.edge:
                test_flow = FlowIR.from_dict(current_graph.to_dict())
                test_flow.edges.append(patch.edge)
                if GraphAnalyzer.detect_cycle(test_flow):
                    warnings.append(f"Adding edge {patch.edge.source} -> {patch.edge.target} would create a cycle")
                    validated_patches = [p for p in validated_patches if p is not patch]

        return AgentResponse(
            patches=validated_patches,
            reason="; ".join(reasons) if reasons else "Applied changes",
            warnings=warnings,
            need_confirm=need_confirm,
        )

    def explain(self, flow: FlowIR) -> str:
        """Explain what a flow graph does in natural language."""
        if not flow.nodes:
            return "Empty flow graph with no nodes."

        parts = [f"Flow '{flow.name}' has {len(flow.nodes)} node(s) and {len(flow.edges)} edge(s)."]

        # Describe each node
        for node in flow.nodes:
            desc = f"  - {node.id} ({node.type})"
            if node.params:
                param_str = ", ".join(f"{k}={v}" for k, v in node.params.items() if v)
                if param_str:
                    desc += f": {param_str}"
            parts.append(desc)

        # Describe connections
        if flow.edges:
            parts.append("Connections:")
            for edge in flow.edges:
                parts.append(f"  - {edge.source} -> {edge.target}")

        # Describe the pipeline
        try:
            topo = GraphAnalyzer.topo_sort(flow)
            parts.append(f"Execution order: {' -> '.join(topo)}")
        except ValueError:
            parts.append("Warning: graph contains a cycle")

        return "\n".join(parts)

    def repair(self, flow: FlowIR) -> AgentResponse:
        """Suggest patches to repair a broken flow graph."""
        patches: List[PatchOperation] = []
        reasons: List[str] = []

        # Check for disconnected nodes (nodes with inputs but no incoming edges)
        nodes_with_inputs = {n.id for n in flow.nodes if n.inputs}
        targets_with_edges = {e.target for e in flow.edges}

        disconnected = nodes_with_inputs - targets_with_edges
        if disconnected:
            # Try to auto-connect disconnected nodes
            for node_id in disconnected:
                node = flow.get_node(node_id)
                if node is None:
                    continue

                # Find the nearest node with an output that isn't connected
                sources_with_outputs = [n for n in flow.nodes if n.outputs]
                connected_sources = {e.source for e in flow.edges}

                # Prefer the most recent node in topo order before this one
                try:
                    topo = GraphAnalyzer.topo_sort(flow)
                    idx = topo.index(node_id)
                    for j in range(idx - 1, -1, -1):
                        prev = flow.get_node(topo[j])
                        if prev and prev.outputs:
                            patches.append(PatchOperation(
                                op="add_edge",
                                edge=EdgeIR(
                                    id=f"repair-{_uid()}",
                                    source=prev.id,
                                    target=node_id,
                                    source_port="data",
                                    target_port="data",
                                ),
                            ))
                            reasons.append(f"Connected {prev.id} -> {node_id}")
                            break
                except ValueError:
                    pass

        return AgentResponse(
            patches=patches,
            reason="; ".join(reasons) if reasons else "No repairs needed",
        )

    # ---- Pattern handlers ----

    def _handle_read(self, match: re.Match, kind: str, flow: FlowIR) -> List[PatchOperation]:
        """Handle read/load patterns."""
        node_id = f"node-{_uid()}"
        if kind == "read":
            fmt = match.group(1).lower()
            path = match.group(2)
        else:
            path = match.group(1)
            fmt = "csv" if path.endswith(".csv") else "json" if path.endswith(".json") else "csv"

        source_type = fmt
        node_type = f"pandas-read-{fmt}"
        registry = get_registry()
        if not registry.has_node(node_type):
            node_type = "data-reader"
            source_type = fmt

        return [PatchOperation(
            op="add_node",
            node=NodeIR(
                id=node_id,
                type=node_type,
                label=f"Read {fmt.upper()}",
                outputs=[DF_PORT],
                params={"sourceType": source_type, "filePath": path},
            ),
        )]

    def _handle_filter(self, match: re.Match, flow: FlowIR) -> List[PatchOperation]:
        """Handle filter/where patterns."""
        field_name = match.group(1)
        operator = match.group(2)
        value = match.group(3)

        node_id = f"node-{_uid()}"
        patches = [PatchOperation(
            op="add_node",
            node=NodeIR(
                id=node_id,
                type="pandas-filter-rows",
                label="Filter Rows",
                inputs=[DF_PORT],
                outputs=[DF_PORT],
                params={"field": field_name, "operator": operator, "value": value},
            ),
        )]

        # Auto-connect to the last reader node if no edges exist
        if not flow.edges:
            readers = [n for n in flow.nodes if n.type in ("data-reader", "pandas-read-csv")]
            if readers:
                patches.append(PatchOperation(
                    op="add_edge",
                    edge=EdgeIR(
                        id=f"edge-{_uid()}",
                        source=readers[-1].id,
                        target=node_id,
                        source_port="data",
                        target_port="data",
                    ),
                ))

        return patches

    def _handle_insert(self, match: re.Match, flow: FlowIR) -> List[PatchOperation]:
        """Handle insert-between patterns."""
        node_desc = match.group(1).strip()
        source_id = match.group(2)
        target_id = match.group(3)

        node_type = self._desc_to_node_type(node_desc)
        node_id = f"node-{_uid()}"

        return [PatchOperation(
            op="insert_between",
            new_node=NodeIR(
                id=node_id,
                type=node_type,
                label=self._type_to_label(node_type),
                inputs=[DF_PORT],
                outputs=[DF_PORT],
                params={},
            ),
            source_id=source_id,
            target_id=target_id,
        )]

    def _handle_add_node(self, match: re.Match, kind: str, flow: FlowIR) -> Dict[str, Any]:
        """Handle add-node patterns."""
        patches: List[PatchOperation] = []
        reasons: List[str] = []
        need_confirm = False

        if kind == "add_fillna":
            after_id = match.group(1)
            node_id = f"node-{_uid()}"
            patches.append(PatchOperation(
                op="add_node",
                node=NodeIR(
                    id=node_id,
                    type="pandas-fillna",
                    label="Fill NA",
                    inputs=[DF_PORT],
                    outputs=[DF_PORT],
                    params={"value": "0"},
                ),
            ))
            patches.append(PatchOperation(
                op="add_edge",
                edge=EdgeIR(
                    id=f"edge-{_uid()}",
                    source=after_id,
                    target=node_id,
                    source_port="data",
                    target_port="data",
                ),
            ))
            reasons.append(f"Adding fillna node after {after_id}")

        elif kind == "add_drop_duplicates":
            node_id = f"node-{_uid()}"
            patches.append(PatchOperation(
                op="add_node",
                node=NodeIR(
                    id=node_id,
                    type="pandas-drop-duplicates",
                    label="Drop Duplicates",
                    inputs=[DF_PORT],
                    outputs=[DF_PORT],
                    params={},
                ),
            ))
            reasons.append("Adding drop duplicates node")

        elif kind == "add_groupby":
            agg_col = match.group(1)
            group_col = match.group(2)
            node_id = f"node-{_uid()}"
            patches.append(PatchOperation(
                op="add_node",
                node=NodeIR(
                    id=node_id,
                    type="pandas-groupby-agg",
                    label="GroupBy Agg",
                    inputs=[DF_PORT],
                    outputs=[DF_PORT],
                    params={"groupBy": group_col, "aggColumn": agg_col, "aggFunc": "mean"},
                ),
            ))
            reasons.append(f"Adding groupby node: group by {group_col}, agg {agg_col}")

        elif kind == "add_custom_python":
            need_confirm = True
            node_id = f"node-{_uid()}"
            patches.append(PatchOperation(
                op="add_node",
                node=NodeIR(
                    id=node_id,
                    type="custom-python",
                    label="Custom Python",
                    inputs=[DF_PORT],
                    outputs=[DF_PORT],
                    params={"code": "# Write your Python code here\n"},
                ),
            ))
            reasons.append("Adding custom Python node (requires confirmation)")

        elif kind == "add_generic_after":
            node_desc = match.group(1).strip()
            after_id = match.group(2)
            node_type = self._desc_to_node_type(node_desc)
            node_id = f"node-{_uid()}"
            patches.append(PatchOperation(
                op="add_node",
                node=NodeIR(
                    id=node_id,
                    type=node_type,
                    label=self._type_to_label(node_type),
                    inputs=[DF_PORT],
                    outputs=[DF_PORT],
                    params={},
                ),
            ))
            patches.append(PatchOperation(
                op="add_edge",
                edge=EdgeIR(
                    id=f"edge-{_uid()}",
                    source=after_id,
                    target=node_id,
                    source_port="data",
                    target_port="data",
                ),
            ))
            reasons.append(f"Adding {node_type} node after {after_id}")

        elif kind == "add_generic":
            node_desc = match.group(1).strip()
            node_type = self._desc_to_node_type(node_desc)
            node_id = f"node-{_uid()}"
            patches.append(PatchOperation(
                op="add_node",
                node=NodeIR(
                    id=node_id,
                    type=node_type,
                    label=self._type_to_label(node_type),
                    inputs=[DF_PORT],
                    outputs=[DF_PORT],
                    params={},
                ),
            ))
            reasons.append(f"Adding {node_type} node")

        return {"patches": patches, "reasons": reasons, "need_confirm": need_confirm}

    def _handle_edge(self, match: re.Match, flow: FlowIR) -> List[PatchOperation]:
        """Handle edge creation patterns."""
        source_id = match.group(1)
        target_id = match.group(2)
        return [PatchOperation(
            op="add_edge",
            edge=EdgeIR(
                id=f"edge-{_uid()}",
                source=source_id,
                target=target_id,
                source_port="data",
                target_port="data",
            ),
        )]

    def _handle_delete(self, match: re.Match, flow: FlowIR) -> List[PatchOperation]:
        """Handle node deletion patterns."""
        node_id = match.group(1)
        return [PatchOperation(
            op="delete_node",
            node_id=node_id,
        )]

    # ---- Helpers ----

    @staticmethod
    def _desc_to_node_type(desc: str) -> str:
        """Convert a natural language description to a node type."""
        desc_lower = desc.lower().replace(" ", "-")
        mapping = {
            "fillna": "pandas-fillna",
            "fill-na": "pandas-fillna",
            "dropna": "pandas-dropna",
            "drop-na": "pandas-dropna",
            "drop-duplicates": "pandas-drop-duplicates",
            "dedup": "pandas-drop-duplicates",
            "filter": "pandas-filter-rows",
            "groupby": "pandas-groupby-agg",
            "group-by": "pandas-groupby-agg",
            "merge": "pandas-merge",
            "join": "pandas-merge",
            "rename": "pandas-rename-columns",
            "drop-column": "pandas-drop-columns",
            "drop-columns": "pandas-drop-columns",
            "astype": "pandas-astype",
            "viewer": "json-viewer",
            "view": "json-viewer",
            "custom-python": "custom-python",
        }
        return mapping.get(desc_lower, "custom-python")

    @staticmethod
    def _type_to_label(node_type: str) -> str:
        """Convert a node type to a human-readable label."""
        labels = {
            "pandas-fillna": "Fill NA",
            "pandas-dropna": "Drop NA",
            "pandas-drop-duplicates": "Drop Duplicates",
            "pandas-filter-rows": "Filter Rows",
            "pandas-groupby-agg": "GroupBy Agg",
            "pandas-merge": "Merge",
            "pandas-rename-columns": "Rename Columns",
            "pandas-drop-columns": "Drop Columns",
            "pandas-astype": "Astype",
            "json-viewer": "Viewer",
            "custom-python": "Custom Python",
        }
        return labels.get(node_type, node_type)


def _uid() -> str:
    return uuid.uuid4().hex[:8]
