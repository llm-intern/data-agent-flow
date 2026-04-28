"""Workflow execution engine: topological sort + sequential execution."""

from __future__ import annotations
from typing import Any
from .node_executors import get_executor, normalize_node_params
from .schemas import get_schema


def execute_workflow(nodes: list[dict], edges: list[dict]) -> dict:
    """Execute a full workflow graph.

    Args:
        nodes: list of node objects, each with {id, data: {type, ...}}
        edges: list of edge objects, each with {source, target}

    Returns:
        dict with {results: {nodeId: output}, error: str | None}
    """
    node_map = {n["id"]: n for n in nodes}

    # Build adjacency
    in_degree: dict[str, int] = {n["id"]: 0 for n in nodes}
    children: dict[str, list[str]] = {n["id"]: [] for n in nodes}
    for edge in edges:
        src, tgt = edge.get("source"), edge.get("target")
        if src in in_degree and tgt in in_degree:
            in_degree[tgt] += 1
            children[src].append(tgt)

    # Topological sort (Kahn's algorithm)
    queue = [nid for nid, deg in in_degree.items() if deg == 0]
    order: list[str] = []
    while queue:
        nid = queue.pop(0)
        order.append(nid)
        for child in children[nid]:
            in_degree[child] -= 1
            if in_degree[child] == 0:
                queue.append(child)

    if len(order) != len(nodes):
        return {"results": {}, "error": "Cycle detected in workflow"}

    # Execute in order
    results: dict[str, dict] = {}
    for nid in order:
        node = node_map[nid]
        node_type = node.get("data", {}).get("type", "")
        node_params = normalize_node_params(node.get("data", {}))

        # Collect upstream outputs
        upstream: list[dict] = []
        for edge in edges:
            if edge.get("target") == nid and edge.get("source") in results:
                upstream.append(results[edge["source"]])

        # I/O validation
        node_schema = get_schema(node_type)
        if node_schema and node_schema.inputs:
            for i, port in enumerate(node_schema.inputs):
                if i < len(upstream):
                    upstream_result = upstream[i]
                    if port.required_fields:
                        output_data = upstream_result.get("output", upstream_result)
                        if isinstance(output_data, list) and output_data:
                            missing = [f for f in port.required_fields if f not in (output_data[0] if output_data else {})]
                            if missing:
                                results[nid] = {
                                    "output": [],
                                    "error": f"Missing required fields: {missing}",
                                }
                                continue
                        elif isinstance(output_data, dict):
                            missing = [f for f in port.required_fields if f not in output_data]
                            if missing:
                                results[nid] = {
                                    "output": [],
                                    "error": f"Missing required fields: {missing}",
                                }
                                continue

        executor = get_executor(node_type)
        if executor:
            try:
                results[nid] = executor(node_params, upstream)
            except Exception as e:
                results[nid] = {"output": [], "error": str(e)}
        else:
            # Pass-through: forward first upstream output
            results[nid] = upstream[0] if upstream else {"output": []}

    return {"results": results, "error": None}


def execute_single_node(
    node_type: str,
    params: dict,
    inputs: list[dict],
) -> dict:
    """Execute a single node with given params and upstream inputs."""
    # I/O validation
    node_schema = get_schema(node_type)
    if node_schema and node_schema.inputs:
        for i, port in enumerate(node_schema.inputs):
            if i < len(inputs):
                upstream_result = inputs[i]
                if port.required_fields:
                    output_data = upstream_result.get("output", upstream_result)
                    if isinstance(output_data, list) and output_data:
                        missing = [f for f in port.required_fields if f not in (output_data[0] if output_data else {})]
                        if missing:
                            return {"output": [], "error": f"Missing required fields: {missing}"}
                    elif isinstance(output_data, dict):
                        missing = [f for f in port.required_fields if f not in output_data]
                        if missing:
                            return {"output": [], "error": f"Missing required fields: {missing}"}

    executor = get_executor(node_type)
    if not executor:
        return {"output": [], "error": f"Unknown node type: {node_type}"}
    try:
        return executor(normalize_node_params(params), inputs)
    except Exception as e:
        return {"output": [], "error": str(e)}
