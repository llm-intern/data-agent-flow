from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Any
from engine import execute_workflow, execute_single_node, list_nodes

router = APIRouter()


class SingleNodeRequest(BaseModel):
    nodeType: str
    params: dict[str, Any] = {}
    inputs: list[dict[str, Any]] = []


class WorkflowRequest(BaseModel):
    nodes: list[dict[str, Any]]
    edges: list[dict[str, Any]]


@router.post("/execute/node")
def execute_node(req: SingleNodeRequest):
    """Execute a single node."""
    result = execute_single_node(req.nodeType, req.params, req.inputs)
    return result


@router.post("/execute/workflow")
def execute_workflow_api(req: WorkflowRequest):
    """Execute an entire workflow graph."""
    result = execute_workflow(req.nodes, req.edges)
    return result


@router.get("/execute/nodes")
def get_available_nodes():
    """List all registered node types."""
    return {"nodes": list_nodes()}
