from fastapi import APIRouter
from fastapi.responses import JSONResponse
import json
import os
from pathlib import Path

router = APIRouter(prefix="/examples", tags=["examples"])

_EXAMPLES_DIR = Path(__file__).resolve().parent.parent.parent / "examples"
_WORKFLOWS_DIR = _EXAMPLES_DIR / "workflows"


def _discover_simple_examples() -> list[dict]:
    """Discover simple .py examples in examples/ directory."""
    results = []
    if not _EXAMPLES_DIR.exists():
        return results
    for f in sorted(_EXAMPLES_DIR.iterdir()):
        if f.suffix == ".py" and f.name != "__init__.py":
            name = f.stem
            desc = ""
            text = f.read_text(encoding="utf-8", errors="ignore")
            for line in text.splitlines():
                if line.startswith('"""') or line.startswith("'''"):
                    desc = line.strip('"""').strip("'''").strip()
                    break
            results.append({
                "id": f"simple-{name}",
                "name": name.replace("-", " ").replace("_", " ").title(),
                "description": desc,
                "type": "simple",
                "filepath": str(f),
            })
    return results


def _discover_workflow_examples() -> list[dict]:
    """Discover workflow .json examples in examples/workflows/ directory."""
    results = []
    if not _WORKFLOWS_DIR.exists():
        return results
    for f in sorted(_WORKFLOWS_DIR.iterdir()):
        if f.suffix != ".json":
            continue
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        nodes = data.get("nodes", [])
        edges = data.get("edges", [])
        sub_flow_count = sum(1 for n in nodes if n.get("data", {}).get("type") == "sub-flow")
        results.append({
            "id": f"workflow-{f.stem}",
            "name": data.get("name", f.stem),
            "description": data.get("description", ""),
            "type": "workflow",
            "node_count": len(nodes),
            "edge_count": len(edges),
            "sub_flow_count": sub_flow_count,
            "filepath": str(f),
        })
    return results


_SIMPLE_EXAMPLES = _discover_simple_examples()
_WORKFLOW_EXAMPLES = _discover_workflow_examples()
_ALL_EXAMPLES = _SIMPLE_EXAMPLES + _WORKFLOW_EXAMPLES


@router.get("")
async def list_examples():
    return {"examples": _ALL_EXAMPLES}


@router.get("/{example_id}/load")
async def load_example(example_id: str):
    for ex in _ALL_EXAMPLES:
        if ex["id"] == example_id:
            filepath = ex["filepath"]
            if ex["type"] == "workflow":
                data = json.loads(Path(filepath).read_text(encoding="utf-8"))
                # Inject dummy inline data for file-reading nodes that lack real files
                _inject_dummy_data(data)
                return JSONResponse(content=data)
            else:
                code = Path(filepath).read_text(encoding="utf-8")
                return JSONResponse(content={"code": code, "name": ex["name"]})
    return JSONResponse(content={"error": "Example not found"}, status_code=404)


def _inject_dummy_data(workflow: dict) -> None:
    """Replace file-reading nodes' filepath params with inline dummy data
    so examples can run without real files."""
    DUMMY_DATA = [
        {"id": 1, "name": "Alice", "age": 30, "city": "Beijing", "salary": 8500, "department": "Engineering", "score": 92},
        {"id": 2, "name": "Bob", "age": 25, "city": "Shanghai", "salary": 7200, "department": "Marketing", "score": 78},
        {"id": 3, "name": "Charlie", "age": 35, "city": "Guangzhou", "salary": 9800, "department": "Engineering", "score": 95},
        {"id": 4, "name": "Diana", "age": 28, "city": "Shenzhen", "salary": 8100, "department": "Design", "score": 88},
        {"id": 5, "name": "Eve", "age": 32, "city": "Hangzhou", "salary": 9200, "department": "Engineering", "score": 91},
        {"id": 6, "name": "Frank", "age": 27, "city": "Chengdu", "salary": 6800, "department": "Sales", "score": 72},
        {"id": 7, "name": "Grace", "age": 29, "city": "Wuhan", "salary": 7900, "department": "Marketing", "score": 85},
        {"id": 8, "name": "Henry", "age": 31, "city": "Nanjing", "salary": 8800, "department": "Engineering", "score": 90},
    ]
    dummy_json = json.dumps(DUMMY_DATA, ensure_ascii=False)

    FILE_READ_TYPES = {
        "pandas-read-csv", "pandas-read-json", "pandas-read-parquet", "pandas-read-excel",
        "polars-read-csv", "polars-read-json", "polars-read-parquet", "polars-read-excel",
        "polars-scan-csv", "polars-scan-parquet", "polars-scan-ndjson",
        "datasets-from-csv", "datasets-from-json", "datasets-from-parquet",
        "data-reader",
    }

    def _process_nodes(nodes: list) -> None:
        for node in nodes:
            ndata = node.get("data", {})
            ntype = ndata.get("type", "")
            if ntype in FILE_READ_TYPES:
                # Replace with data-reader that has inline data
                ndata["type"] = "data-reader"
                ndata["sourceType"] = "inline"
                ndata["inlineJson"] = dummy_json
                ndata.pop("paramValues", None)
            # Also inject dummy data for nodes that have filepath params
            if ntype not in FILE_READ_TYPES:
                pv = ndata.get("paramValues", {})
                if isinstance(pv, dict):
                    for k, v in list(pv.items()):
                        if isinstance(v, str) and ("filepath" in k.lower() or "path" in k.lower() or "file" in k.lower()):
                            pv[k] = ""
            # Recurse into sub-flow nodes
            if ntype == "sub-flow":
                _process_nodes(ndata.get("subNodes", []))

    _process_nodes(workflow.get("nodes", []))
