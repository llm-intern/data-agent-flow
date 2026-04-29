"""Script import API endpoints."""
from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel
from typing import Optional

from engine.script_to_flow import script_to_flow, ScriptToFlowResult

router = APIRouter(prefix="/api/scripts", tags=["scripts"])


class ImportScriptRequest(BaseModel):
    source: str
    flow_id: Optional[str] = None


class ImportScriptResponse(BaseModel):
    flow: dict
    react_flow_nodes: list
    react_flow_edges: list
    explanation: str
    unsupported_blocks: list[str] = []
    confidence: float = 1.0


@router.post("/import", response_model=ImportScriptResponse)
def import_script(request: ImportScriptRequest):
    """Import a Python script as a FlowIR graph."""
    try:
        result = script_to_flow(request.source, flow_id=request.flow_id)
    except SyntaxError as e:
        raise HTTPException(status_code=400, detail=f"Syntax error: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    rf_nodes, rf_edges = result.flow.to_react_flow()
    return ImportScriptResponse(
        flow=result.flow.to_dict(),
        react_flow_nodes=rf_nodes,
        react_flow_edges=rf_edges,
        explanation=result.explanation,
        unsupported_blocks=result.unsupported_blocks,
        confidence=result.confidence,
    )


@router.post("/import-file", response_model=ImportScriptResponse)
async def import_script_file(file: UploadFile = File(...)):
    """Import a .py file as a FlowIR graph."""
    if not file.filename or not file.filename.endswith(".py"):
        raise HTTPException(status_code=400, detail="Only .py files are supported")

    content = await file.read()
    source = content.decode("utf-8")

    try:
        result = script_to_flow(source)
    except SyntaxError as e:
        raise HTTPException(status_code=400, detail=f"Syntax error: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    rf_nodes, rf_edges = result.flow.to_react_flow()
    return ImportScriptResponse(
        flow=result.flow.to_dict(),
        react_flow_nodes=rf_nodes,
        react_flow_edges=rf_edges,
        explanation=result.explanation,
        unsupported_blocks=result.unsupported_blocks,
        confidence=result.confidence,
    )
