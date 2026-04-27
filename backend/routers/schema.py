from fastapi import APIRouter
from pydantic import BaseModel
from typing import Any
from engine.node_executors import execute_schema_extractor

router = APIRouter()


class SchemaRequest(BaseModel):
    data: list[dict[str, Any]]


@router.post("/schema")
def extract_schema(req: SchemaRequest):
    """Extract schema from a list of records."""
    import pandas as pd
    df = pd.DataFrame(req.data)
    result = execute_schema_extractor({"_": ""}, [{"output": req.data}])
    return {"schema": result.get("schema", []), "rowCount": len(df), "columnCount": len(df.columns)}
