"""
Artifact Store - manages large data artifacts from node execution.

Instead of passing DataFrames inline in JSON, artifacts are stored on disk
and referenced by ArtifactRef. This keeps API responses small and enables
caching and data lineage tracking.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional

import pandas as pd


@dataclass
class ArtifactSchema:
    """Schema information for an artifact."""
    columns: Dict[str, str] = field(default_factory=dict)  # column_name -> dtype

    def to_dict(self) -> Dict[str, str]:
        return dict(self.columns)


@dataclass
class ArtifactRef:
    """Reference to a stored artifact."""
    artifact_id: str
    uri: str  # file path on disk
    format: str  # "parquet" or "json"
    content_hash: str
    row_count: int = 0
    schema: Optional[ArtifactSchema] = None
    run_id: str = ""
    node_id: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "artifact_id": self.artifact_id,
            "uri": self.uri,
            "format": self.format,
            "content_hash": self.content_hash,
            "row_count": self.row_count,
            "schema": self.schema.to_dict() if self.schema else None,
            "run_id": self.run_id,
            "node_id": self.node_id,
        }


class ArtifactStore:
    """Store and retrieve data artifacts on disk."""

    def __init__(self, base_dir: Optional[str] = None):
        self.base_dir = Path(base_dir or tempfile.mkdtemp(prefix="artifacts-"))
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def save(
        self,
        df: pd.DataFrame,
        run_id: str = "",
        node_id: str = "",
        format: str = "parquet",
    ) -> ArtifactRef:
        """Save a DataFrame as an artifact."""
        artifact_id = f"art-{uuid.uuid4().hex[:8]}"
        ext = "parquet" if format == "parquet" else "csv"
        filename = f"{artifact_id}.{ext}"
        uri = str(self.base_dir / filename)

        if format == "parquet":
            df.to_parquet(uri, index=False)
        else:
            df.to_csv(uri, index=False)

        content_hash = self._hash_file(uri)
        schema = self._extract_schema(df)

        return ArtifactRef(
            artifact_id=artifact_id,
            uri=uri,
            format=format,
            content_hash=content_hash,
            row_count=len(df),
            schema=schema,
            run_id=run_id,
            node_id=node_id,
        )

    def read(self, ref: ArtifactRef) -> pd.DataFrame:
        """Read a DataFrame artifact."""
        if ref.format == "parquet":
            return pd.read_parquet(ref.uri)
        else:
            return pd.read_csv(ref.uri)

    def preview(self, ref: ArtifactRef, max_rows: int = 20) -> pd.DataFrame:
        """Read a preview of a DataFrame artifact."""
        df = self.read(ref)
        return df.head(max_rows)

    def save_json(
        self,
        data: Any,
        run_id: str = "",
        node_id: str = "",
    ) -> ArtifactRef:
        """Save a JSON-serializable artifact."""
        artifact_id = f"art-{uuid.uuid4().hex[:8]}"
        filename = f"{artifact_id}.json"
        uri = str(self.base_dir / filename)

        with open(uri, "w") as f:
            json.dump(data, f, default=str)

        content_hash = self._hash_file(uri)

        return ArtifactRef(
            artifact_id=artifact_id,
            uri=uri,
            format="json",
            content_hash=content_hash,
            row_count=0,
            schema=None,
            run_id=run_id,
            node_id=node_id,
        )

    def read_json(self, ref: ArtifactRef) -> Any:
        """Read a JSON artifact."""
        with open(ref.uri) as f:
            return json.load(f)

    def _hash_file(self, path: str) -> str:
        """Compute SHA256 hash of a file."""
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                h.update(chunk)
        return h.hexdigest()[:16]

    def _extract_schema(self, df: pd.DataFrame) -> ArtifactSchema:
        """Extract column schema from a DataFrame."""
        columns = {}
        for col in df.columns:
            columns[col] = str(df[col].dtype)
        return ArtifactSchema(columns=columns)
