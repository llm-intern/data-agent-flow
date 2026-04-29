"""
Script-to-Flow - converts parsed Python scripts into FlowIR graphs.

Takes ParsedBlock objects from script_parser and produces a FlowIR
graph with appropriate node types, edges, and parameters.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from engine.ir import FlowIR, NodeIR, EdgeIR, PortSchema
from engine.script_parser import ParsedBlock, ScriptParser


# Mapping from parsed block kind to registry node type
KIND_TO_NODE_TYPE = {
    "read_csv": "pandas-read-csv",
    "read_json": "pandas-read-json",
    "read_excel": "pandas-read-excel",
    "read_parquet": "pandas-read-parquet",
    "to_csv": "pandas-to-csv",
    "to_json": "pandas-to-json",
    "to_excel": "pandas-to-excel",
    "to_parquet": "pandas-to-parquet",
    "filter_rows": "pandas-filter-rows",
    "drop_columns": "pandas-drop-columns",
    "rename_columns": "pandas-rename-columns",
    "fillna": "pandas-fillna",
    "dropna": "pandas-dropna",
    "astype": "pandas-astype",
    "groupby_agg": "pandas-groupby-agg",
    "merge": "pandas-merge",
    "function_def": "sub-flow",
    "custom_python": "custom-python",
}

# Params mapping from parsed block params to node params
KIND_TO_PARAMS = {
    "read_csv": lambda p: {"sourceType": "csv", "filePath": p.get("filePath", "")},
    "read_json": lambda p: {"sourceType": "json", "filePath": p.get("filePath", "")},
    "read_excel": lambda p: {"sourceType": "excel", "filePath": p.get("filePath", "")},
    "read_parquet": lambda p: {"sourceType": "parquet", "filePath": p.get("filePath", "")},
    "to_csv": lambda p: {"filePath": p.get("filePath", "")},
    "to_json": lambda p: {"filePath": p.get("filePath", "")},
    "to_excel": lambda p: {"filePath": p.get("filePath", "")},
    "to_parquet": lambda p: {"filePath": p.get("filePath", "")},
    "filter_rows": lambda p: {
        "field": p.get("field", ""),
        "operator": p.get("operator", "=="),
        "value": p.get("value", ""),
    },
    "drop_columns": lambda p: {"columns": ",".join(str(c) for c in p.get("columns", []))},
    "rename_columns": lambda p: {"columns": p.get("columns", {})},
    "fillna": lambda p: {"value": str(p.get("value", ""))},
    "dropna": lambda p: {},
    "astype": lambda p: {"dtype_map": p.get("dtype_map", {})},
    "groupby_agg": lambda p: {
        "groupBy": p.get("groupBy", ""),
        "aggColumn": p.get("aggColumn", ""),
        "aggFunc": p.get("aggFunc", "mean"),
    },
    "merge": lambda p: {
        "how": p.get("how", "inner"),
        "on": p.get("on", ""),
    },
    "custom_python": lambda p: {"code": p.get("code", "")},
}

DF_PORT = PortSchema(name="data", data_type="dataframe")


@dataclass
class ScriptToFlowResult:
    """Result of converting a script to a FlowIR graph."""
    flow: FlowIR
    explanation: str
    unsupported_blocks: List[str] = field(default_factory=list)
    confidence: float = 1.0


def script_to_flow(source: str, flow_id: Optional[str] = None) -> ScriptToFlowResult:
    """Convert a Python script to a FlowIR graph.

    Args:
        source: Python source code string
        flow_id: Optional ID for the resulting flow

    Returns:
        ScriptToFlowResult with the flow graph, explanation, and metadata
    """
    blocks = ScriptParser.parse(source)
    return _blocks_to_flow(blocks, source, flow_id)


def _blocks_to_flow(
    blocks: List[ParsedBlock], source: str, flow_id: Optional[str] = None
) -> ScriptToFlowResult:
    """Convert parsed blocks to a FlowIR graph."""
    nodes: List[NodeIR] = []
    edges: List[EdgeIR] = []
    var_to_node: Dict[str, str] = {}  # variable name -> node ID
    unsupported_blocks: List[str] = []
    explanations: List[str] = []
    total_blocks = len(blocks)
    supported_blocks = 0

    for i, block in enumerate(blocks):
        if block.kind == "function_def":
            # Create a subflow node
            node_id = f"node-{_uid()}"
            subflow_label = block.func_name or "Subflow"

            # Parse the function body blocks into child nodes
            child_nodes, child_edges, child_var_map = _build_subflow(
                block.func_body_blocks or []
            )

            node = NodeIR(
                id=node_id,
                type="sub-flow",
                label=subflow_label,
                inputs=[DF_PORT] if child_nodes else [],
                outputs=[DF_PORT] if child_nodes else [],
                params={"label": subflow_label},
                extra_data={
                    "child_node_ids": [n.id for n in child_nodes],
                    "child_edges": [e.to_dict() for e in child_edges],
                    "child_nodes": [n.to_dict() for n in child_nodes],
                },
            )
            nodes.append(node)
            if block.target_var:
                var_to_node[block.target_var] = node_id
            supported_blocks += 1
            explanations.append(f"Function '{subflow_label}' converted to subflow node")

        elif block.kind == "custom_python":
            node_id = f"node-{_uid()}"
            node_type = "custom-python"
            params = KIND_TO_PARAMS.get("custom_python", lambda p: {})(block.params)
            params["code"] = block.source
            node = NodeIR(
                id=node_id,
                type=node_type,
                label="Custom Python",
                inputs=[DF_PORT],
                outputs=[DF_PORT],
                params=params,
            )
            nodes.append(node)
            if block.target_var:
                var_to_node[block.target_var] = node_id
            unsupported_blocks.append(block.source)
            explanations.append(f"Unsupported code block at line {block.lineno}")

        else:
            # Standard node
            node_type = KIND_TO_NODE_TYPE.get(block.kind)
            if node_type is None:
                # Unknown kind -> custom python
                node_id = f"node-{_uid()}"
                node = NodeIR(
                    id=node_id,
                    type="custom-python",
                    label="Custom Python",
                    inputs=[DF_PORT],
                    outputs=[DF_PORT],
                    params={"code": block.source},
                )
                nodes.append(node)
                if block.target_var:
                    var_to_node[block.target_var] = node_id
                unsupported_blocks.append(block.source)
                continue

            node_id = f"node-{_uid()}"
            params = KIND_TO_PARAMS.get(block.kind, lambda p: {})(block.params)

            # Determine inputs/outputs based on kind
            has_input = block.kind not in (
                "read_csv", "read_json", "read_excel", "read_parquet",
            )
            has_output = block.kind not in (
                "to_csv", "to_json", "to_excel", "to_parquet",
            )

            # For merge nodes, need two inputs
            if block.kind == "merge":
                node = NodeIR(
                    id=node_id,
                    type=node_type,
                    label=_make_label(block.kind),
                    inputs=[PortSchema(name="left", data_type="dataframe"),
                            PortSchema(name="right", data_type="dataframe")],
                    outputs=[DF_PORT],
                    params=params,
                )
            else:
                node = NodeIR(
                    id=node_id,
                    type=node_type,
                    label=_make_label(block.kind),
                    inputs=[DF_PORT] if has_input else [],
                    outputs=[DF_PORT] if has_output else [],
                    params=params,
                )

            nodes.append(node)
            if block.target_var:
                var_to_node[block.target_var] = node_id
            supported_blocks += 1
            explanations.append(f"Created {_make_label(block.kind)} node")

            # Create edges based on variable flow
            if block.kind == "merge":
                # Connect left and right inputs
                left_var = block.params.get("left")
                right_var = block.params.get("right")
                if left_var and left_var in var_to_node:
                    edges.append(EdgeIR(
                        id=f"edge-{_uid()}",
                        source=var_to_node[left_var],
                        target=node_id,
                        source_port="data",
                        target_port="left",
                    ))
                if right_var and right_var in var_to_node:
                    edges.append(EdgeIR(
                        id=f"edge-{_uid()}",
                        source=var_to_node[right_var],
                        target=node_id,
                        source_port="data",
                        target_port="right",
                    ))
            elif has_input and block.source_var and block.source_var in var_to_node:
                edges.append(EdgeIR(
                    id=f"edge-{_uid()}",
                    source=var_to_node[block.source_var],
                    target=node_id,
                    source_port="data",
                    target_port="data",
                ))

    # Auto-connect sequential nodes that aren't already connected
    # For nodes with inputs that don't have edges yet, connect to the
    # most recent node with an output
    _auto_connect(nodes, edges)

    flow = FlowIR(
        id=flow_id or f"flow-{_uid()}",
        name="Imported Script",
        nodes=nodes,
        edges=edges,
    )

    confidence = supported_blocks / total_blocks if total_blocks > 0 else 1.0
    explanation = "Script imported successfully. " + "; ".join(explanations)

    return ScriptToFlowResult(
        flow=flow,
        explanation=explanation,
        unsupported_blocks=unsupported_blocks,
        confidence=round(confidence, 2),
    )


def _build_subflow(
    blocks: List[ParsedBlock],
) -> tuple:
    """Build child nodes and edges for a subflow from function body blocks."""
    nodes: List[NodeIR] = []
    edges: List[EdgeIR] = []
    var_to_node: Dict[str, str] = {}

    for block in blocks:
        if block.kind in ("custom_python",):
            node_id = f"sf-node-{_uid()}"
            node = NodeIR(
                id=node_id,
                type="custom-python",
                label="Custom Python",
                inputs=[DF_PORT],
                outputs=[DF_PORT],
                params={"code": block.source},
            )
            nodes.append(node)
            if block.target_var:
                var_to_node[block.target_var] = node_id
            continue

        node_type = KIND_TO_NODE_TYPE.get(block.kind)
        if node_type is None:
            continue

        node_id = f"sf-node-{_uid()}"
        params = KIND_TO_PARAMS.get(block.kind, lambda p: {})(block.params)

        has_input = block.kind not in (
            "read_csv", "read_json", "read_excel", "read_parquet",
        )
        has_output = block.kind not in (
            "to_csv", "to_json", "to_excel", "to_parquet",
        )

        node = NodeIR(
            id=node_id,
            type=node_type,
            label=_make_label(block.kind),
            inputs=[DF_PORT] if has_input else [],
            outputs=[DF_PORT] if has_output else [],
            params=params,
        )
        nodes.append(node)
        if block.target_var:
            var_to_node[block.target_var] = node_id

        if has_input and block.source_var and block.source_var in var_to_node:
            edges.append(EdgeIR(
                id=f"sf-edge-{_uid()}",
                source=var_to_node[block.source_var],
                target=node_id,
                source_port="data",
                target_port="data",
            ))

    _auto_connect(nodes, edges)
    return nodes, edges, var_to_node


def _auto_connect(nodes: List[NodeIR], edges: List[EdgeIR]) -> None:
    """Auto-connect sequential nodes that have unconnected inputs/outputs."""
    if not nodes:
        return

    connected_targets = {e.target for e in edges}
    connected_sources = {e.source for e in edges}

    # Find nodes with unconnected inputs and connect them to the
    # nearest preceding node with an unconnected output
    for i, node in enumerate(nodes):
        if not node.inputs:
            continue
        if node.id in connected_targets:
            continue

        # Look backwards for a node with an unconnected output
        for j in range(i - 1, -1, -1):
            prev = nodes[j]
            if not prev.outputs:
                continue
            if prev.id in connected_sources:
                continue

            # Determine target port
            target_port = "data"
            if node.type == "pandas-merge":
                # For merge, use "left" for first unconnected input
                target_port = "left"

            edges.append(EdgeIR(
                id=f"edge-{_uid()}",
                source=prev.id,
                target=node.id,
                source_port="data",
                target_port=target_port,
            ))
            connected_targets.add(node.id)
            connected_sources.add(prev.id)
            break


def _make_label(kind: str) -> str:
    """Create a human-readable label from a block kind."""
    labels = {
        "read_csv": "Read CSV",
        "read_json": "Read JSON",
        "read_excel": "Read Excel",
        "read_parquet": "Read Parquet",
        "to_csv": "Write CSV",
        "to_json": "Write JSON",
        "to_excel": "Write Excel",
        "to_parquet": "Write Parquet",
        "filter_rows": "Filter Rows",
        "drop_columns": "Drop Columns",
        "rename_columns": "Rename Columns",
        "fillna": "Fill NA",
        "dropna": "Drop NA",
        "astype": "Astype",
        "groupby_agg": "GroupBy Agg",
        "merge": "Merge",
        "custom_python": "Custom Python",
    }
    return labels.get(kind, kind)


def _uid() -> str:
    """Generate a short unique ID."""
    return uuid.uuid4().hex[:8]
