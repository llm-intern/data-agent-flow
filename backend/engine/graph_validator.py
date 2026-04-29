"""
Graph Validator - validates FlowIR graphs for correctness.

Checks:
1. Node types exist in registry
2. Required params are present
3. Edge source/target nodes exist
4. No cycles
5. Port type compatibility
6. No duplicate node/edge IDs
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from engine.ir import FlowIR
from engine.graph_analyzer import GraphAnalyzer


@dataclass
class ValidationError:
    message: str
    severity: str = "error"  # "error" or "warning"
    node_id: Optional[str] = None
    edge_id: Optional[str] = None


class GraphValidator:
    """Validates a FlowIR graph against the node registry."""

    @staticmethod
    def validate(flow: FlowIR) -> List[ValidationError]:
        """Validate a flow graph. Returns list of errors (empty = valid)."""
        errors: List[ValidationError] = []

        # Lazy import to avoid circular dependency
        from engine.registry import get_registry
        registry = get_registry()

        # 1. Check for duplicate node IDs
        node_ids = set()
        for node in flow.nodes:
            if node.id in node_ids:
                errors.append(ValidationError(
                    message=f"Duplicate node ID: {node.id}",
                    node_id=node.id,
                ))
            node_ids.add(node.id)

        # 2. Check node types exist
        for node in flow.nodes:
            if not registry.has_node(node.type):
                errors.append(ValidationError(
                    message=f"Unknown node type: '{node.type}' for node {node.id}",
                    node_id=node.id,
                ))
                continue

            # 3. Check required params
            node_info = registry.get_node(node.type)
            if node_info:
                for p_schema in node_info.get("params", []):
                    if p_schema.get("required") and p_schema["name"] not in node.params:
                        # Skip if it has a default
                        if p_schema.get("default") is not None:
                            continue
                        errors.append(ValidationError(
                            message=f"Node {node.id} missing required param: {p_schema['name']}",
                            node_id=node.id,
                        ))

                # 4. Validate param values against options
                for p_schema in node_info.get("params", []):
                    p_name = p_schema["name"]
                    if p_name in node.params and p_schema.get("options"):
                        val = node.params[p_name]
                        if val not in p_schema["options"]:
                            errors.append(ValidationError(
                                message=f"Node {node.id} param '{p_name}' has invalid value '{val}', "
                                        f"expected one of {p_schema['options']}",
                                node_id=node.id,
                            ))

        # 5. Check edge source/target exist
        for edge in flow.edges:
            if edge.source not in node_ids:
                errors.append(ValidationError(
                    message=f"Edge {edge.id} source '{edge.source}' does not exist",
                    edge_id=edge.id,
                ))
            if edge.target not in node_ids:
                errors.append(ValidationError(
                    message=f"Edge {edge.id} target '{edge.target}' does not exist",
                    edge_id=edge.id,
                ))

        # 6. Check for duplicate edge IDs
        edge_ids = set()
        for edge in flow.edges:
            if edge.id in edge_ids:
                errors.append(ValidationError(
                    message=f"Duplicate edge ID: {edge.id}",
                    edge_id=edge.id,
                ))
            edge_ids.add(edge.id)

        # 7. Check for cycles
        if GraphAnalyzer.detect_cycle(flow):
            errors.append(ValidationError(
                message="Graph contains a cycle",
            ))

        # 8. Check port type compatibility
        for edge in flow.edges:
            if edge.source not in node_ids or edge.target not in node_ids:
                continue
            source_node = flow.get_node(edge.source)
            target_node = flow.get_node(edge.target)
            if source_node is None or target_node is None:
                continue

            # Get port types from registry, fall back to inline port schemas
            source_info = registry.get_node(source_node.type)
            target_info = registry.get_node(target_node.type)

            if source_info and target_info:
                source_outputs = {p["name"]: p["data_type"] for p in source_info.get("outputs", [])}
                target_inputs = {p["name"]: p["data_type"] for p in target_info.get("inputs", [])}
            else:
                source_outputs = {}
                target_inputs = {}

            # Inline port schemas override/augment registry
            for p in source_node.outputs:
                source_outputs[p.name] = p.data_type
            for p in target_node.inputs:
                target_inputs[p.name] = p.data_type

            src_type = source_outputs.get(edge.source_port, "any")
            tgt_type = target_inputs.get(edge.target_port, "any")

            if src_type != "any" and tgt_type != "any" and src_type != tgt_type:
                    errors.append(ValidationError(
                        message=f"Incompatible port types: {edge.source}:{edge.source_port} "
                                f"({src_type}) -> {edge.target}:{edge.target_port} ({tgt_type})",
                        edge_id=edge.id,
                    ))

        return errors
