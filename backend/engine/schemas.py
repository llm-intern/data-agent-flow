from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class PortSchema(BaseModel):
    name: str
    data_type: str  # "dataframe", "ndarray", "scalar", "dict", "html", "text", "any"
    required_fields: list[str] = []
    description: str = ""


class ParamSchema(BaseModel):
    name: str
    type: str  # "text", "select", "number", "textarea", "boolean"
    default: Any = None
    options: list[str] = []
    description: str = ""


class NodeIOSchema(BaseModel):
    node_type: str
    category: str  # "io", "pandas", "numpy", "streamlit", "openai", "polars", "datasets", "pipeline"
    sub_category: str = ""  # "Input", "Column Ops", "Transform", "Cleaning", "Combine", "Inspect", "Output", etc.
    label: str
    inputs: list[PortSchema] = []
    outputs: list[PortSchema] = []
    params: list[ParamSchema] = []


_SCHEMA_REGISTRY: dict[str, NodeIOSchema] = {}

_COMPATIBILITY: dict[str, set[str]] = {
    "dataframe": {"dataframe", "polars_df", "any"},
    "ndarray": {"ndarray", "any"},
    "scalar": {"scalar", "any"},
    "dict": {"dict", "any"},
    "html": {"html", "any"},
    "text": {"text", "any"},
    "any": {"dataframe", "ndarray", "scalar", "dict", "html", "text", "polars_df", "dataset", "image", "audio", "embedding", "any"},
    "polars_df": {"polars_df", "dataframe", "any"},
    "dataset": {"dataset", "any"},
    "image": {"image", "any"},
    "audio": {"audio", "any"},
    "embedding": {"embedding", "any"},
}


def register_schema(schema: NodeIOSchema) -> None:
    _SCHEMA_REGISTRY[schema.node_type] = schema


def get_schema(node_type: str) -> NodeIOSchema | None:
    return _SCHEMA_REGISTRY.get(node_type)


def list_schemas() -> list[NodeIOSchema]:
    return list(_SCHEMA_REGISTRY.values())


def validate_connection(
    source_type: str,
    source_port: str,
    target_type: str,
    target_port: str,
) -> dict[str, Any]:
    source_schema = _SCHEMA_REGISTRY.get(source_type)
    target_schema = _SCHEMA_REGISTRY.get(target_type)
    if not source_schema or not target_schema:
        return {"valid": True, "reason": "unknown node type"}

    source_port_def = next((p for p in source_schema.outputs if p.name == source_port), None)
    target_port_def = next((p for p in target_schema.inputs if p.name == target_port), None)
    if not source_port_def or not target_port_def:
        return {"valid": True, "reason": "unknown port"}

    src_dt = source_port_def.data_type
    tgt_dt = target_port_def.data_type
    compatible = tgt_dt in _COMPATIBILITY.get(src_dt, set())

    if not compatible:
        return {
            "valid": False,
            "reason": f"type mismatch: {src_dt} → {tgt_dt}",
        }

    if target_port_def.required_fields:
        if not source_port_def.required_fields and src_dt != "dataframe":
            return {
                "valid": False,
                "reason": f"source does not declare fields, target requires: {target_port_def.required_fields}",
            }

    return {"valid": True, "reason": "ok"}
