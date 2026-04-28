from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Any
import math
from engine import execute_workflow, execute_single_node, list_nodes

router = APIRouter()


class SingleNodeRequest(BaseModel):
    nodeType: str
    params: dict[str, Any] = {}
    inputs: list[dict[str, Any]] = []


class WorkflowRequest(BaseModel):
    nodes: list[dict[str, Any]]
    edges: list[dict[str, Any]]


def _json_safe(value: Any) -> Any:
    """Convert executor output into strict JSON-safe values."""
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_json_safe(v) for v in value]
    try:
        import pandas as pd
        if pd.isna(value):
            return None
    except Exception:
        pass
    try:
        import numpy as np
        if isinstance(value, np.generic):
            return _json_safe(value.item())
    except Exception:
        pass
    return str(value)


@router.post("/execute/node")
def execute_node(req: SingleNodeRequest):
    """Execute a single node."""
    result = execute_single_node(req.nodeType, req.params, req.inputs)
    return _json_safe(result)


@router.post("/execute/workflow")
def execute_workflow_api(req: WorkflowRequest):
    """Execute an entire workflow graph."""
    result = execute_workflow(req.nodes, req.edges)
    return _json_safe(result)


@router.get("/execute/nodes")
def get_available_nodes():
    """List all registered node types."""
    return {"nodes": list_nodes()}
