"""Node registry API endpoints."""
from fastapi import APIRouter, HTTPException
from engine.registry import get_registry

router = APIRouter(prefix="/api/nodes", tags=["nodes"])


@router.get("")
def list_nodes():
    """List all registered node types."""
    registry = get_registry()
    nodes = registry.list_nodes()
    return {"nodes": nodes}


@router.get("/categories")
def list_nodes_by_category():
    """List nodes grouped by category."""
    registry = get_registry()
    return {"categories": registry.list_nodes_by_category()}


@router.get("/{node_type}")
def get_node(node_type: str):
    """Get metadata for a specific node type."""
    registry = get_registry()
    info = registry.get_node(node_type)
    if info is None:
        raise HTTPException(status_code=404, detail=f"Node type '{node_type}' not found")
    return info
