"""
Version Store - SQLite-backed versioning for FlowIR graphs.

Supports:
- Save/load versions of flow graphs
- List version history
- Diff between versions
- Rollback to previous versions
- Tag versions for releases
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from engine.ir import FlowIR


@dataclass
class VersionEntry:
    """A single version of a flow graph."""
    flow_id: str
    version: int
    flow: FlowIR
    message: str = ""
    graph_hash: str = ""
    created_at: str = ""
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "flow_id": self.flow_id,
            "version": self.version,
            "flow": self.flow.to_dict(),
            "message": self.message,
            "graph_hash": self.graph_hash,
            "created_at": self.created_at,
            "tags": self.tags,
        }


class VersionStore:
    """SQLite-backed version store for flow graphs."""

    def __init__(self, db_path: str = "versions.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        """Initialize the SQLite database."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS versions (
                    flow_id TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    flow_json TEXT NOT NULL,
                    message TEXT DEFAULT '',
                    graph_hash TEXT DEFAULT '',
                    created_at TEXT DEFAULT '',
                    tags TEXT DEFAULT '[]',
                    PRIMARY KEY (flow_id, version)
                )
            """)
            conn.commit()

    def save_version(
        self, flow: FlowIR, message: str = "", author: str = ""
    ) -> VersionEntry:
        """Save a new version of a flow graph."""
        flow_id = flow.id
        graph_hash = flow.graph_hash()

        # Get next version number
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT MAX(version) FROM versions WHERE flow_id = ?",
                (flow_id,),
            ).fetchone()
            next_version = (row[0] or 0) + 1

            created_at = datetime.utcnow().isoformat()
            flow_json = json.dumps(flow.to_dict())

            conn.execute(
                """INSERT INTO versions (flow_id, version, flow_json, message, graph_hash, created_at, tags)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (flow_id, next_version, flow_json, message, graph_hash, created_at, "[]"),
            )
            conn.commit()

        return VersionEntry(
            flow_id=flow_id,
            version=next_version,
            flow=flow,
            message=message,
            graph_hash=graph_hash,
            created_at=created_at,
        )

    def get_version(self, flow_id: str, version: int) -> Optional[VersionEntry]:
        """Get a specific version of a flow graph."""
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT flow_json, message, graph_hash, created_at, tags FROM versions WHERE flow_id = ? AND version = ?",
                (flow_id, version),
            ).fetchone()

        if row is None:
            return None

        flow_json, message, graph_hash, created_at, tags_json = row
        flow = FlowIR.from_dict(json.loads(flow_json))
        tags = json.loads(tags_json)

        return VersionEntry(
            flow_id=flow_id,
            version=version,
            flow=flow,
            message=message,
            graph_hash=graph_hash,
            created_at=created_at,
            tags=tags,
        )

    def list_versions(self, flow_id: str) -> List[VersionEntry]:
        """List all versions of a flow graph."""
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT version, flow_json, message, graph_hash, created_at, tags FROM versions WHERE flow_id = ? ORDER BY version",
                (flow_id,),
            ).fetchall()

        entries = []
        for version, flow_json, message, graph_hash, created_at, tags_json in rows:
            flow = FlowIR.from_dict(json.loads(flow_json))
            tags = json.loads(tags_json)
            entries.append(VersionEntry(
                flow_id=flow_id,
                version=version,
                flow=flow,
                message=message,
                graph_hash=graph_hash,
                created_at=created_at,
                tags=tags,
            ))
        return entries

    def get_latest_version(self, flow_id: str) -> Optional[VersionEntry]:
        """Get the latest version of a flow graph."""
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT MAX(version) FROM versions WHERE flow_id = ?",
                (flow_id,),
            ).fetchone()

        if row is None or row[0] is None:
            return None

        return self.get_version(flow_id, row[0])

    def diff_versions(self, flow_id: str, v1: int, v2: int) -> Optional[Dict[str, Any]]:
        """Compute a diff between two versions."""
        entry1 = self.get_version(flow_id, v1)
        entry2 = self.get_version(flow_id, v2)

        if entry1 is None or entry2 is None:
            return None

        nodes1 = {n.id: n.type for n in entry1.flow.nodes}
        nodes2 = {n.id: n.type for n in entry2.flow.nodes}

        added_nodes = [nid for nid in nodes2 if nid not in nodes1]
        removed_nodes = [nid for nid in nodes1 if nid not in nodes2]
        common_nodes = [nid for nid in nodes1 if nid in nodes2]

        # Check param changes for common nodes
        param_changes = []
        for nid in common_nodes:
            n1 = entry1.flow.get_node(nid)
            n2 = entry2.flow.get_node(nid)
            if n1 and n2 and n1.params != n2.params:
                param_changes.append({
                    "node_id": nid,
                    "old_params": n1.params,
                    "new_params": n2.params,
                })

        edges1 = {(e.source, e.target) for e in entry1.flow.edges}
        edges2 = {(e.source, e.target) for e in entry2.flow.edges}

        added_edges = [f"{s}->{t}" for s, t in edges2 if (s, t) not in edges1]
        removed_edges = [f"{s}->{t}" for s, t in edges1 if (s, t) not in edges2]

        return {
            "flow_id": flow_id,
            "from_version": v1,
            "to_version": v2,
            "added_nodes": added_nodes,
            "removed_nodes": removed_nodes,
            "param_changes": param_changes,
            "added_edges": added_edges,
            "removed_edges": removed_edges,
        }

    def rollback(self, flow_id: str, target_version: int, message: str = "") -> VersionEntry:
        """Rollback to a previous version by creating a new version with the old flow."""
        entry = self.get_version(flow_id, target_version)
        if entry is None:
            raise ValueError(f"Version {target_version} not found for flow {flow_id}")

        msg = message or f"Rollback to version {target_version}"
        return self.save_version(entry.flow, message=msg)

    def tag_version(self, flow_id: str, version: int, tag: str) -> None:
        """Add a tag to a version."""
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT tags FROM versions WHERE flow_id = ? AND version = ?",
                (flow_id, version),
            ).fetchone()

            if row is None:
                return

            tags = json.loads(row[0])
            if tag not in tags:
                tags.append(tag)

            conn.execute(
                "UPDATE versions SET tags = ? WHERE flow_id = ? AND version = ?",
                (json.dumps(tags), flow_id, version),
            )
            conn.commit()
