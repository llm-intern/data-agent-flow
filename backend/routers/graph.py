"""Graph patch and validation API endpoints."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Any, Dict, List, Optional

from engine.ir import FlowIR
from engine.graph_validator import GraphValidator
from engine.graph_patch import PatchOperation, apply_patch

router = APIRouter(prefix="/api/graph", tags=["graph"])


class ValidatePatchRequest(BaseModel):
    flow: Dict[str, Any]


class ApplyPatchRequest(BaseModel):
    flow: Dict[str, Any]
    operations: List[Dict[str, Any]]


class ValidatePatchResponse(BaseModel):
    valid: bool
    errors: List[Dict[str, Any]]


class ApplyPatchResponse(BaseModel):
    success: bool
    flow: Optional[Dict[str, Any]] = None
    errors: List[str] = []
    applied_ops: List[str] = []


@router.post("/validate-patch", response_model=ValidatePatchResponse)
def validate_patch(request: ValidatePatchRequest):
    """Validate a flow graph."""
    flow = FlowIR.from_dict(request.flow)
    errors = GraphValidator.validate(flow)
    return ValidatePatchResponse(
        valid=len(errors) == 0,
        errors=[{"message": e.message, "severity": e.severity, "node_id": e.node_id, "edge_id": e.edge_id} for e in errors],
    )


@router.post("/apply-patch", response_model=ApplyPatchResponse)
def apply_patch_endpoint(request: ApplyPatchRequest):
    """Apply patch operations to a flow graph."""
    flow = FlowIR.from_dict(request.flow)
    operations = []
    for op_dict in request.operations:
        op = PatchOperation(
            op=op_dict["op"],
            node_id=op_dict.get("node_id"),
            params=op_dict.get("params"),
            edge_id=op_dict.get("edge_id"),
            source_id=op_dict.get("source_id"),
            target_id=op_dict.get("target_id"),
            subflow_id=op_dict.get("subflow_id"),
            subflow_label=op_dict.get("subflow_label"),
            node_ids=op_dict.get("node_ids"),
            old_nodes=op_dict.get("old_nodes"),
        )
        # Parse node/edge objects if present
        if "node" in op_dict and op_dict["node"]:
            from engine.ir import NodeIR
            op.node = NodeIR.from_dict(op_dict["node"])
        if "new_node" in op_dict and op_dict["new_node"]:
            from engine.ir import NodeIR
            op.new_node = NodeIR.from_dict(op_dict["new_node"])
        if "edge" in op_dict and op_dict["edge"]:
            from engine.ir import EdgeIR
            op.edge = EdgeIR.from_dict(op_dict["edge"])
        if "new_nodes" in op_dict and op_dict["new_nodes"]:
            from engine.ir import NodeIR
            op.new_nodes = [NodeIR.from_dict(n) for n in op_dict["new_nodes"]]
        if "new_edges" in op_dict and op_dict["new_edges"]:
            from engine.ir import EdgeIR
            op.new_edges = [EdgeIR.from_dict(e) for e in op_dict["new_edges"]]

        operations.append(op)

    result = apply_patch(flow, operations)
    return ApplyPatchResponse(
        success=result.success,
        flow=result.flow.to_dict() if result.success else None,
        errors=result.errors,
        applied_ops=result.applied_ops,
    )
