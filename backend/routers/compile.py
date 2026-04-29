"""Compile API endpoints - now using the compiler plugin architecture."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from typing import Any, Optional

from engine.compiler_plugin import compile_flow, list_compilers

router = APIRouter()


class CompileRequest(BaseModel):
    nodes: list[dict[str, Any]]
    edges: list[dict[str, Any]]
    target: Optional[str] = "python"  # "python", "python_parallel", "ray"


class CompileFlowRequest(BaseModel):
    flow: dict[str, Any]
    target: Optional[str] = "python"


@router.post("/compile")
def compile_workflow(req: CompileRequest):
    """Compile workflow to a standalone Python script (legacy format)."""
    from engine.node_executors import execute_compile_export
    result = execute_compile_export({"nodes": req.nodes, "edges": req.edges}, [])
    return {"script": result.get("script", ""), "filename": result.get("filename", "data_agent_flow.py")}


@router.post("/compile/download", response_class=PlainTextResponse)
def download_compiled_script(req: CompileRequest):
    """Compile and return the script as plain text for download."""
    from engine.node_executors import execute_compile_export
    result = execute_compile_export({"nodes": req.nodes, "edges": req.edges}, [])
    return result.get("script", "")


@router.post("/compile/flow")
def compile_flow_graph(req: CompileFlowRequest):
    """Compile a FlowIR graph using the compiler plugin architecture."""
    from engine.ir import FlowIR
    try:
        flow = FlowIR.from_dict(req.flow)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid flow: {e}")

    result = compile_flow(flow, target=req.target or "python")
    return result.to_dict()


@router.get("/compile/targets")
def get_compile_targets():
    """List available compilation targets."""
    compilers = list_compilers()
    return {"targets": [{"name": c.name, "description": c.__class__.__doc__ or ""} for c in compilers]}