"""
Graph Patch - atomic patch operations on FlowIR graphs.

All AI and user modifications must go through Graph Patch to ensure
validation and auditability. Patches are atomic: if any operation fails,
the entire patch is rolled back.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from engine.ir import FlowIR, NodeIR, EdgeIR, PortSchema
from engine.graph_validator import GraphValidator


@dataclass
class PatchOperation:
    """A single patch operation."""
    op: str  # add_node, update_node, delete_node, add_edge, delete_edge, insert_between, create_subflow, replace_subgraph
    # For add_node / insert_between
    node: Optional[NodeIR] = None
    # For update_node
    node_id: Optional[str] = None
    params: Optional[Dict[str, Any]] = None
    # For add_edge / insert_between
    edge: Optional[EdgeIR] = None
    # For delete_edge
    edge_id: Optional[str] = None
    # For insert_between
    new_node: Optional[NodeIR] = None
    source_id: Optional[str] = None
    target_id: Optional[str] = None
    # For create_subflow
    node_ids: Optional[List[str]] = None
    subflow_id: Optional[str] = None
    subflow_label: Optional[str] = None
    # For replace_subgraph
    old_nodes: Optional[List[str]] = None
    new_nodes: Optional[List[NodeIR]] = None
    new_edges: Optional[List[EdgeIR]] = None


@dataclass
class PatchResult:
    """Result of applying a patch."""
    success: bool
    flow: FlowIR
    errors: List[str] = field(default_factory=list)
    applied_ops: List[str] = field(default_factory=list)


def apply_patch(flow: FlowIR, operations: List[PatchOperation]) -> PatchResult:
    """Apply a list of patch operations atomically.

    If any operation fails, the entire patch is rolled back and the
    original flow is returned unchanged.
    """
    # Deep copy the flow so we can rollback on failure
    working = copy.deepcopy(flow)
    applied_ops: List[str] = []
    errors: List[str] = []

    for op in operations:
        try:
            result = _apply_single(working, op)
            if result is not None:
                errors.append(result)
                # Atomic: rollback on first failure
                return PatchResult(
                    success=False,
                    flow=flow,  # original unchanged
                    errors=errors,
                    applied_ops=applied_ops,
                )
            applied_ops.append(op.op)
        except Exception as e:
            errors.append(str(e))
            return PatchResult(
                success=False,
                flow=flow,
                errors=errors,
                applied_ops=applied_ops,
            )

    # Final validation
    validation_errors = GraphValidator.validate(working)
    if validation_errors:
        # Filter out warnings, only block on errors
        blocking = [e for e in validation_errors if e.severity == "error"]
        if blocking:
            return PatchResult(
                success=False,
                flow=flow,
                errors=[e.message for e in blocking],
                applied_ops=[],
            )

    return PatchResult(
        success=True,
        flow=working,
        errors=[],
        applied_ops=applied_ops,
    )


def _apply_single(flow: FlowIR, op: PatchOperation) -> Optional[str]:
    """Apply a single operation. Returns error message or None on success."""
    if op.op == "add_node":
        return _add_node(flow, op)
    elif op.op == "update_node":
        return _update_node(flow, op)
    elif op.op == "delete_node":
        return _delete_node(flow, op)
    elif op.op == "add_edge":
        return _add_edge(flow, op)
    elif op.op == "delete_edge":
        return _delete_edge(flow, op)
    elif op.op == "insert_between":
        return _insert_between(flow, op)
    elif op.op == "create_subflow":
        return _create_subflow(flow, op)
    elif op.op == "replace_subgraph":
        return _replace_subgraph(flow, op)
    else:
        return f"Unknown patch operation: {op.op}"


def _add_node(flow: FlowIR, op: PatchOperation) -> Optional[str]:
    if op.node is None:
        return "add_node requires 'node' field"
    # Check node type exists
    from engine.registry import get_registry
    registry = get_registry()
    if not registry.has_node(op.node.type):
        return f"Unknown node type: '{op.node.type}'"
    # Check for duplicate ID
    if flow.get_node(op.node.id) is not None:
        return f"Node ID already exists: {op.node.id}"
    flow.nodes.append(op.node)
    return None


def _update_node(flow: FlowIR, op: PatchOperation) -> Optional[str]:
    if op.node_id is None:
        return "update_node requires 'node_id' field"
    node = flow.get_node(op.node_id)
    if node is None:
        return f"Node not found: {op.node_id}"
    if op.params:
        # Validate params against registry
        from engine.registry import get_registry
        registry = get_registry()
        node_info = registry.get_node(node.type)
        if node_info:
            for p_schema in node_info.get("params", []):
                p_name = p_schema["name"]
                if p_name in op.params and p_schema.get("options"):
                    if op.params[p_name] not in p_schema["options"]:
                        return f"Invalid value '{op.params[p_name]}' for param '{p_name}', " \
                               f"expected one of {p_schema['options']}"
        node.params.update(op.params)
    return None


def _delete_node(flow: FlowIR, op: PatchOperation) -> Optional[str]:
    if op.node_id is None:
        return "delete_node requires 'node_id' field"
    node = flow.get_node(op.node_id)
    if node is None:
        return f"Node not found: {op.node_id}"
    # Remove node
    flow.nodes = [n for n in flow.nodes if n.id != op.node_id]
    # Remove connected edges
    flow.edges = [e for e in flow.edges
                  if e.source != op.node_id and e.target != op.node_id]
    return None


def _add_edge(flow: FlowIR, op: PatchOperation) -> Optional[str]:
    if op.edge is None:
        return "add_edge requires 'edge' field"
    # Check source and target exist
    if flow.get_node(op.edge.source) is None:
        return f"Edge source node not found: {op.edge.source}"
    if flow.get_node(op.edge.target) is None:
        return f"Edge target node not found: {op.edge.target}"
    # Check for cycle
    flow.edges.append(op.edge)
    from engine.graph_analyzer import GraphAnalyzer
    if GraphAnalyzer.detect_cycle(flow):
        flow.edges.pop()  # Remove the edge we just added
        return f"Adding edge would create a cycle: {op.edge.source} -> {op.edge.target}"
    return None


def _delete_edge(flow: FlowIR, op: PatchOperation) -> Optional[str]:
    if op.edge_id is None:
        return "delete_edge requires 'edge_id' field"
    original_len = len(flow.edges)
    flow.edges = [e for e in flow.edges if e.id != op.edge_id]
    if len(flow.edges) == original_len:
        return f"Edge not found: {op.edge_id}"
    return None


def _insert_between(flow: FlowIR, op: PatchOperation) -> Optional[str]:
    """Insert a new node between source and target, rewiring the edge."""
    if op.new_node is None:
        return "insert_between requires 'new_node' field"
    if op.source_id is None or op.target_id is None:
        return "insert_between requires 'source_id' and 'target_id'"

    # Check node type
    from engine.registry import get_registry
    registry = get_registry()
    if not registry.has_node(op.new_node.type):
        return f"Unknown node type: '{op.new_node.type}'"

    # Find the existing edge
    edge_idx = None
    for i, e in enumerate(flow.edges):
        if e.source == op.source_id and e.target == op.target_id:
            edge_idx = i
            break

    if edge_idx is None:
        return f"No edge found from {op.source_id} to {op.target_id}"

    # Add the new node
    flow.nodes.append(op.new_node)

    # Replace the edge: source -> new -> target
    old_edge = flow.edges[edge_idx]
    flow.edges[edge_idx] = EdgeIR(
        id=f"{old_edge.id}-a",
        source=op.source_id,
        target=op.new_node.id,
        source_port=old_edge.source_port,
        target_port=op.new_node.inputs[0].name if op.new_node.inputs else "data",
    )
    flow.edges.append(EdgeIR(
        id=f"{old_edge.id}-b",
        source=op.new_node.id,
        target=op.target_id,
        source_port=op.new_node.outputs[0].name if op.new_node.outputs else "data",
        target_port=old_edge.target_port,
    ))

    return None


def _create_subflow(flow: FlowIR, op: PatchOperation) -> Optional[str]:
    """Group nodes into a subflow node."""
    if op.node_ids is None or op.subflow_id is None:
        return "create_subflow requires 'node_ids' and 'subflow_id'"

    # Verify all nodes exist
    for nid in op.node_ids:
        if flow.get_node(nid) is None:
            return f"Node not found: {nid}"

    # Collect internal edges
    internal_edges = []
    external_in_edges = []  # edges coming into the subflow from outside
    external_out_edges = []  # edges going out of the subflow to outside

    node_set = set(op.node_ids)
    for e in flow.edges:
        if e.source in node_set and e.target in node_set:
            internal_edges.append(e)
        elif e.source not in node_set and e.target in node_set:
            external_in_edges.append(e)
        elif e.source in node_set and e.target not in node_set:
            external_out_edges.append(e)

    # Remove the grouped nodes
    flow.nodes = [n for n in flow.nodes if n.id not in node_set]

    # Remove all edges involving these nodes
    flow.edges = [e for e in flow.edges
                  if e.source not in node_set and e.target not in node_set]

    # Create subflow node
    subflow_node = NodeIR(
        id=op.subflow_id,
        type="sub-flow",
        label=op.subflow_label or "Subflow",
        inputs=[PortSchema(name="data", data_type="dataframe")] if external_in_edges else [],
        outputs=[PortSchema(name="data", data_type="dataframe")] if external_out_edges else [],
        extra_data={
            "child_node_ids": op.node_ids,
            "child_edges": [e.to_dict() for e in internal_edges],
        },
    )
    flow.nodes.append(subflow_node)

    # Rewire external edges
    for e in external_in_edges:
        flow.edges.append(EdgeIR(
            id=f"sf-{e.id}",
            source=e.source,
            target=op.subflow_id,
            source_port=e.source_port,
            target_port="data",
        ))

    for e in external_out_edges:
        flow.edges.append(EdgeIR(
            id=f"sf-{e.id}",
            source=op.subflow_id,
            target=e.target,
            source_port="data",
            target_port=e.target_port,
        ))

    return None


def _replace_subgraph(flow: FlowIR, op: PatchOperation) -> Optional[str]:
    """Replace a set of nodes with new nodes."""
    if op.old_nodes is None or op.new_nodes is None:
        return "replace_subgraph requires 'old_nodes' and 'new_nodes'"

    # Find incoming and outgoing edges to the old subgraph
    old_set = set(op.old_nodes)
    incoming = []  # edges from outside into old nodes
    outgoing = []  # edges from old nodes to outside

    for e in flow.edges:
        if e.source not in old_set and e.target in old_set:
            incoming.append(e)
        elif e.source in old_set and e.target not in old_set:
            outgoing.append(e)

    # Remove old nodes and their edges
    flow.nodes = [n for n in flow.nodes if n.id not in old_set]
    flow.edges = [e for e in flow.edges
                  if e.source not in old_set and e.target not in old_set]

    # Add new nodes
    for n in op.new_nodes:
        flow.nodes.append(n)

    # Add new edges
    for e in (op.new_edges or []):
        flow.edges.append(e)

    # Rewire: connect first incoming source to first new node
    if incoming and op.new_nodes:
        first_new = op.new_nodes[0]
        for e in incoming:
            flow.edges.append(EdgeIR(
                id=f"repl-{e.id}",
                source=e.source,
                target=first_new.id,
                source_port=e.source_port,
                target_port=first_new.inputs[0].name if first_new.inputs else "data",
            ))

    # Rewire: connect last new node to first outgoing target
    if outgoing and op.new_nodes:
        last_new = op.new_nodes[-1]
        for e in outgoing:
            flow.edges.append(EdgeIR(
                id=f"repl-{e.id}",
                source=last_new.id,
                target=e.target,
                source_port=last_new.outputs[0].name if last_new.outputs else "data",
                target_port=e.target_port,
            ))

    return None
