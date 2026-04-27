from fastapi import APIRouter
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from typing import Any
from engine.node_executors import execute_compile_export

router = APIRouter()


class CompileRequest(BaseModel):
    nodes: list[dict[str, Any]]
    edges: list[dict[str, Any]]


@router.post("/compile")
def compile_workflow(req: CompileRequest):
    """Compile workflow to a standalone Python script."""
    result = execute_compile_export({"nodes": req.nodes, "edges": req.edges}, [])
    return {"script": result.get("script", ""), "filename": result.get("filename", "data_agent_flow.py")}


@router.post("/compile/download", response_class=PlainTextResponse)
def download_compiled_script(req: CompileRequest):
    """Compile and return the script as plain text for download."""
    result = execute_compile_export({"nodes": req.nodes, "edges": req.edges}, [])
    return result.get("script", "")
