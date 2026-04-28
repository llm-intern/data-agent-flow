from fastapi import APIRouter
from pydantic import BaseModel
from typing import Any

from engine.schemas import list_schemas, get_schema, validate_connection

router = APIRouter()


class SchemaRequest(BaseModel):
    data: list[dict[str, Any]]


class ValidateConnectionRequest(BaseModel):
    sourceType: str
    sourcePort: str = "data"
    targetType: str
    targetPort: str = "data"


@router.get("/nodes/schema")
def get_all_schemas():
    """Return I/O schemas for all registered node types."""
    return {"schemas": [s.model_dump() for s in list_schemas()]}


@router.get("/nodes/schema/{node_type}")
def get_node_schema(node_type: str):
    """Return I/O schema for a specific node type."""
    schema = get_schema(node_type)
    if not schema:
        return {"error": f"Unknown node type: {node_type}"}
    return schema.model_dump()


@router.post("/nodes/validate-connection")
def validate_node_connection(req: ValidateConnectionRequest):
    """Validate if a connection between two node ports is compatible."""
    result = validate_connection(req.sourceType, req.sourcePort, req.targetType, req.targetPort)
    return result


@router.post("/schema")
def extract_schema(req: SchemaRequest):
    """Extract schema from a list of records (legacy endpoint)."""
    from engine.node_executors import execute_schema_extractor
    import pandas as pd
    df = pd.DataFrame(req.data)
    result = execute_schema_extractor({"_": ""}, [{"output": req.data}])
    return {"schema": result.get("schema", []), "rowCount": len(df), "columnCount": len(df.columns)}
