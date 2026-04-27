"""Project CRUD: save, load, list, delete workflow projects."""

from __future__ import annotations
import json
import os
import time
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()

PROJECTS_DIR = Path(__file__).parent.parent.parent / "projects"
PROJECTS_DIR.mkdir(parents=True, exist_ok=True)


def _project_path(name: str) -> Path:
    # Sanitize name to prevent path traversal
    safe_name = "".join(c for c in name if c.isalnum() or c in (" ", "-", "_")).strip()
    if not safe_name:
        raise HTTPException(status_code=400, detail="Invalid project name")
    return PROJECTS_DIR / f"{safe_name}.json"


class SaveProjectRequest(BaseModel):
    name: str
    nodes: list[dict[str, Any]]
    edges: list[dict[str, Any]]
    viewport: dict[str, Any] = {}


class RenameProjectRequest(BaseModel):
    oldName: str
    newName: str


@router.post("/projects/save")
def save_project(req: SaveProjectRequest):
    """Save a project to disk."""
    filepath = _project_path(req.name)
    data = {
        "name": req.name,
        "nodes": req.nodes,
        "edges": req.edges,
        "viewport": req.viewport,
        "updatedAt": time.time(),
    }
    # If file exists, preserve createdAt
    if filepath.exists():
        with open(filepath, "r", encoding="utf-8") as f:
            existing = json.load(f)
            data["createdAt"] = existing.get("createdAt", time.time())
    else:
        data["createdAt"] = time.time()

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return {"status": "ok", "name": req.name, "path": str(filepath)}


@router.get("/projects/list")
def list_projects():
    """List all saved projects."""
    projects = []
    for filepath in sorted(PROJECTS_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            projects.append({
                "name": data.get("name", filepath.stem),
                "nodeCount": len(data.get("nodes", [])),
                "edgeCount": len(data.get("edges", [])),
                "createdAt": data.get("createdAt"),
                "updatedAt": data.get("updatedAt"),
            })
        except Exception:
            continue
    return {"projects": projects}


@router.get("/projects/{name}")
def load_project(name: str):
    """Load a project by name."""
    filepath = _project_path(name)
    if not filepath.exists():
        raise HTTPException(status_code=404, detail=f"Project '{name}' not found")
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data


@router.delete("/projects/{name}")
def delete_project(name: str):
    """Delete a project by name."""
    filepath = _project_path(name)
    if not filepath.exists():
        raise HTTPException(status_code=404, detail=f"Project '{name}' not found")
    filepath.unlink()
    return {"status": "ok"}


@router.post("/projects/rename")
def rename_project(req: RenameProjectRequest):
    """Rename a project."""
    old_path = _project_path(req.oldName)
    new_path = _project_path(req.newName)
    if not old_path.exists():
        raise HTTPException(status_code=404, detail=f"Project '{req.oldName}' not found")
    if new_path.exists():
        raise HTTPException(status_code=409, detail=f"Project '{req.newName}' already exists")

    with open(old_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    data["name"] = req.newName
    data["updatedAt"] = time.time()

    with open(new_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    old_path.unlink()

    return {"status": "ok", "name": req.newName}
