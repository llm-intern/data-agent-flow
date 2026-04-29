"""Version and data release API endpoints."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Any, Dict, List, Optional

from engine.version_store import VersionStore

router = APIRouter(prefix="/api/versions", tags=["versions"])

# Use a default store (in production, this would be configured)
_store: Optional[VersionStore] = None


def _get_store() -> VersionStore:
    global _store
    if _store is None:
        _store = VersionStore(db_path="data/versions.db")
    return _store


class SaveVersionRequest(BaseModel):
    flow: Dict[str, Any]
    message: str = ""


class TagVersionRequest(BaseModel):
    tag: str


class RollbackRequest(BaseModel):
    message: str = ""


@router.post("/{flow_id}/save")
def save_version(flow_id: str, req: SaveVersionRequest):
    """Save a new version of a flow graph."""
    from engine.ir import FlowIR
    try:
        flow = FlowIR.from_dict(req.flow)
        flow.id = flow_id  # Ensure consistency
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid flow: {e}")

    store = _get_store()
    entry = store.save_version(flow, message=req.message)
    return entry.to_dict()


@router.get("/{flow_id}/versions")
def list_versions(flow_id: str):
    """List all versions of a flow graph."""
    store = _get_store()
    versions = store.list_versions(flow_id)
    return {"versions": [v.to_dict() for v in versions]}


@router.get("/{flow_id}/versions/{version}")
def get_version(flow_id: str, version: int):
    """Get a specific version of a flow graph."""
    store = _get_store()
    entry = store.get_version(flow_id, version)
    if entry is None:
        raise HTTPException(status_code=404, detail="Version not found")
    return entry.to_dict()


@router.get("/{flow_id}/latest")
def get_latest_version(flow_id: str):
    """Get the latest version of a flow graph."""
    store = _get_store()
    entry = store.get_latest_version(flow_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="No versions found")
    return entry.to_dict()


@router.get("/{flow_id}/diff")
def diff_versions(flow_id: str, v1: int, v2: int):
    """Get the diff between two versions."""
    store = _get_store()
    diff = store.diff_versions(flow_id, v1, v2)
    if diff is None:
        raise HTTPException(status_code=404, detail="One or both versions not found")
    return diff


@router.post("/{flow_id}/rollback/{target_version}")
def rollback_version(flow_id: str, target_version: int, req: RollbackRequest):
    """Rollback to a previous version."""
    store = _get_store()
    try:
        entry = store.rollback(flow_id, target_version, message=req.message)
        return entry.to_dict()
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/{flow_id}/versions/{version}/tag")
def tag_version(flow_id: str, version: int, req: TagVersionRequest):
    """Add a tag to a version."""
    store = _get_store()
    store.tag_version(flow_id, version, req.tag)
    entry = store.get_version(flow_id, version)
    if entry is None:
        raise HTTPException(status_code=404, detail="Version not found")
    return entry.to_dict()
