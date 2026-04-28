"""Pipeline-as-Node CRUD: save any workflow as a reusable custom node."""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter
from pydantic import BaseModel

from engine.schemas import PortSchema, NodeIOSchema, register_schema
from engine.node_executors import register_node, _first_input, _df_from_input

router = APIRouter()

PIPELINE_DIR = Path(__file__).parent.parent.parent / "pipeline_nodes"
PIPELINE_DIR.mkdir(exist_ok=True)


def _sanitize(name: str) -> str:
    return "".join(c for c in name if c.isalnum() or c in "-_ ").strip().replace(" ", "-")


class CreatePipelineNodeRequest(BaseModel):
    name: str
    description: str = ""
    nodes: list[dict[str, Any]]
    edges: list[dict[str, Any]]


class PipelineNodeInfo(BaseModel):
    id: str
    name: str
    description: str
    nodeCount: int
    edgeCount: int
    createdAt: Optional[float] = None
    updatedAt: Optional[float] = None


@router.post("/pipeline-nodes/create")
def create_pipeline_node(req: CreatePipelineNodeRequest):
    """Save a workflow as a reusable pipeline node."""
    node_id = f"pipeline-{uuid.uuid4().hex[:8]}"
    safe_name = _sanitize(req.name) or node_id

    # Derive I/O schema from entry/exit nodes
    entry_nodes = []
    exit_nodes = []
    in_deg: dict[str, int] = {n["id"]: 0 for n in req.nodes}
    out_deg: dict[str, int] = {n["id"]: 0 for n in req.nodes}

    for edge in req.edges:
        src, tgt = edge.get("source"), edge.get("target")
        if src in in_deg:
            out_deg[src] = out_deg.get(src, 0) + 1
        if tgt in in_deg:
            in_deg[tgt] = in_deg.get(tgt, 0) + 1

    for n in req.nodes:
        if in_deg.get(n["id"], 0) == 0:
            entry_nodes.append(n)
        if out_deg.get(n["id"], 0) == 0:
            exit_nodes.append(n)

    # Build schema
    inputs = [PortSchema(name=f"input-{i}", data_type="dataframe", description=f"Entry: {n.get('data', {}).get('title', n['id'])}")
              for i, n in enumerate(entry_nodes)]
    outputs = [PortSchema(name=f"output-{i}", data_type="dataframe", description=f"Exit: {n.get('data', {}).get('title', n['id'])}")
               for i, n in enumerate(exit_nodes)]

    schema = NodeIOSchema(
        node_type=node_id,
        category="pipeline",
        label=safe_name,
        inputs=inputs,
        outputs=outputs,
        params=[],
    )

    # Register the pipeline node executor
    _register_pipeline_executor(node_id, req.nodes, req.edges)

    # Register its schema
    register_schema(schema)

    # Save to disk
    now = time.time()
    data = {
        "id": node_id,
        "name": safe_name,
        "description": req.description,
        "nodes": req.nodes,
        "edges": req.edges,
        "schema": schema.model_dump(),
        "createdAt": now,
        "updatedAt": now,
    }
    filepath = PIPELINE_DIR / f"{node_id}.json"
    filepath.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    return {"status": "ok", "id": node_id, "name": safe_name}


@router.get("/pipeline-nodes/list")
def list_pipeline_nodes():
    """List all saved pipeline nodes."""
    nodes = []
    for fp in PIPELINE_DIR.glob("*.json"):
        try:
            data = json.loads(fp.read_text(encoding="utf-8"))
            nodes.append(PipelineNodeInfo(
                id=data["id"],
                name=data["name"],
                description=data.get("description", ""),
                nodeCount=len(data.get("nodes", [])),
                edgeCount=len(data.get("edges", [])),
                createdAt=data.get("createdAt"),
                updatedAt=data.get("updatedAt"),
            ))
        except Exception:
            continue
    return {"pipelineNodes": [n.model_dump() for n in nodes]}


@router.get("/pipeline-nodes/{node_id}")
def get_pipeline_node(node_id: str):
    """Load a pipeline node definition."""
    safe_id = _sanitize(node_id)
    filepath = PIPELINE_DIR / f"{safe_id}.json"
    if not filepath.exists():
        return {"error": f"Pipeline node not found: {node_id}"}
    data = json.loads(filepath.read_text(encoding="utf-8"))
    return data


@router.delete("/pipeline-nodes/{node_id}")
def delete_pipeline_node(node_id: str):
    """Delete a pipeline node."""
    safe_id = _sanitize(node_id)
    filepath = PIPELINE_DIR / f"{safe_id}.json"
    if not filepath.exists():
        return {"error": f"Pipeline node not found: {node_id}"}
    filepath.unlink()
    return {"status": "ok"}


def _register_pipeline_executor(node_id: str, workflow_nodes: list, workflow_edges: list):
    """Register a pipeline node executor that runs the inner workflow."""
    from engine.executor import execute_workflow

    def pipeline_executor(params: dict, inputs: list[dict]) -> dict:
        # Feed external inputs to entry nodes
        nodes_copy = json.loads(json.dumps(workflow_nodes))
        edges_copy = json.loads(json.dumps(workflow_edges))

        # Execute the inner workflow
        result = execute_workflow(nodes_copy, edges_copy)

        # Collect outputs from exit nodes
        results = result.get("results", {})
        if not results:
            return {"output": [], "error": "Pipeline produced no results"}

        # Return the last result
        last_key = list(results.keys())[-1] if results else None
        if last_key:
            return results[last_key]
        return {"output": []}

    register_node(node_id, category="pipeline", label=node_id)(pipeline_executor)
