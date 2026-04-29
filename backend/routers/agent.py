"""AI Agent API endpoints."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Any, Dict, List, Optional

from engine.graph_patch_agent import GraphPatchAgent
from engine.ir import FlowIR

router = APIRouter(prefix="/api/agent", tags=["agent"])

_agent = GraphPatchAgent()


class PlanRequest(BaseModel):
    user_message: str
    current_graph: Dict[str, Any]


class RepairRequest(BaseModel):
    flow: Dict[str, Any]


class ExplainRequest(BaseModel):
    flow: Dict[str, Any]


@router.post("/plan-flow")
def plan_flow(req: PlanRequest):
    """Plan graph modifications based on a natural language instruction."""
    try:
        flow = FlowIR.from_dict(req.current_graph)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid flow: {e}")

    response = _agent.plan(
        user_message=req.user_message,
        current_graph=flow,
    )
    return response.to_dict()


@router.post("/repair-flow")
def repair_flow(req: RepairRequest):
    """Suggest patches to repair a broken flow graph."""
    try:
        flow = FlowIR.from_dict(req.flow)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid flow: {e}")

    response = _agent.repair(flow)
    return response.to_dict()


@router.post("/explain-flow")
def explain_flow(req: ExplainRequest):
    """Explain what a flow graph does in natural language."""
    try:
        flow = FlowIR.from_dict(req.flow)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid flow: {e}")

    explanation = _agent.explain(flow)
    return {"explanation": explanation}
