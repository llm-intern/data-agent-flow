from fastapi import APIRouter
from fastapi.responses import JSONResponse
import json
import os
import tempfile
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


def _all_examples() -> list[dict]:
    return _discover_simple_examples() + _discover_workflow_examples()


@router.get("")
async def list_examples():
    return {"examples": _all_examples()}


@router.get("/{example_id}/load")
async def load_example(example_id: str):
    for ex in _all_examples():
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
    """Fill missing local data for examples without masking real external calls."""
    DUMMY_DATA = [
        {
            "id": i,
            "order_id": f"ORD-{1000 + i}",
            "product_id": f"P-{(i % 4) + 1}",
            "name": name,
            "age": age,
            "city": city,
            "dept": dept,
            "department": dept,
            "level": level,
            "join_year": 2017 + (i % 6),
            "tenure": 1 + (i % 7),
            "rating": round(3.5 + (i % 5) * 0.3, 1),
            "salary": salary,
            "month": f"2024-{(i % 12) + 1:02d}",
            "year": 2024,
            "region": region,
            "category": category,
            "product": product,
            "quantity": 10 + i * 2,
            "amount": 120 + i * 15,
            "revenue": revenue,
            "cost": cost,
            "returns": i % 3,
            "unit_cost": 12 + i,
            "profit": revenue - cost,
            "margin": round((revenue - cost) / revenue * 100, 2),
            "order_count": 1 + (i % 4),
            "text": f"{name} reported {product} feedback from {region} with rating {round(3.5 + (i % 5) * 0.3, 1)}.",
            "label": i % 2,
            "feature_a": round(i * 0.11, 2),
            "feature_b": round(i * 0.17, 2),
            "feature_c": round(i * 0.23, 2),
            "input_ids": f"{i},{i + 1},{i + 2}",
            "attention_mask": "1,1,1",
            "category_text": category,
            "sentiment": "positive" if i % 2 else "neutral",
            "urgency": ["low", "medium", "high"][i % 3],
            "date": f"2024-03-{(i % 28) + 1:02d}",
        }
        for i, (name, age, city, dept, level, region, category, product, salary, revenue, cost) in enumerate([
            ("Alice", 30, "Beijing", "Engineering", "Senior", "North", "Hardware", "Widget", 8500, 420, 260),
            ("Bob", 25, "Shanghai", "Marketing", "Junior", "East", "Software", "Gadget", 7200, 360, 210),
            ("Charlie", 35, "Guangzhou", "Engineering", "Lead", "South", "Services", "Doohickey", 9800, 560, 330),
            ("Diana", 28, "Shenzhen", "Design", "Mid", "South", "Hardware", "Widget", 8100, 460, 280),
            ("Eve", 32, "Hangzhou", "Engineering", "Senior", "East", "Software", "Gadget", 9200, 510, 300),
            ("Frank", 27, "Chengdu", "Sales", "Junior", "West", "Services", "Doohickey", 6800, 340, 220),
            ("Grace", 29, "Wuhan", "Marketing", "Mid", "Central", "Hardware", "Widget", 7900, 430, 250),
            ("Henry", 31, "Nanjing", "Engineering", "Senior", "East", "Software", "Gadget", 8800, 490, 290),
            ("Ivy", 26, "Xian", "Sales", "Junior", "North", "Services", "Doohickey", 7000, 370, 230),
            ("Jack", 34, "Suzhou", "Design", "Lead", "East", "Hardware", "Widget", 9600, 540, 320),
            ("Kelly", 33, "Qingdao", "HR", "Senior", "North", "Software", "Gadget", 8300, 410, 240),
            ("Leo", 24, "Dalian", "Operations", "Junior", "North", "Services", "Doohickey", 6500, 330, 205),
        ], start=1)
    ]
    dummy_json = json.dumps(DUMMY_DATA, ensure_ascii=False)

    FILE_READ_TYPES = {
        "pandas-read-csv", "pandas-read-json", "pandas-read-parquet", "pandas-read-excel",
        "polars-read-csv", "polars-read-json", "polars-read-parquet", "polars-read-excel",
        "polars-scan-csv", "polars-scan-parquet", "polars-scan-ndjson",
        "datasets-from-csv", "datasets-from-json", "datasets-from-parquet",
        "data-reader",
    }
    DATASET_LOAD_TYPES = {
        "datasets-load-dataset",
        "datasets-load-from-disk",
    }
    LOCAL_OUTPUT_TYPES = {
        "datasets-save-to-disk",
        "pandas-to-csv",
        "pandas-to-json",
        "pandas-to-parquet",
        "pandas-to-excel",
        "polars-to-csv",
        "polars-to-parquet",
    }
    OUTPUT_DIR = Path(tempfile.gettempdir()) / "data-agent-flow-generated"
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    def _output_path(node_id: str, node_type: str) -> str:
        suffix_by_type = {
            "datasets-save-to-disk": "",
            "pandas-to-csv": ".csv",
            "pandas-to-json": ".json",
            "pandas-to-parquet": ".parquet",
            "pandas-to-excel": ".xlsx",
            "polars-to-csv": ".csv",
            "polars-to-parquet": ".parquet",
        }
        safe_id = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in node_id)
        suffix = suffix_by_type.get(node_type, ".out")
        if node_type == "datasets-save-to-disk":
            return str(OUTPUT_DIR / f"{safe_id}_dataset")
        return str(OUTPUT_DIR / f"{safe_id}{suffix}")

    def _fill_local_output_paths(node: dict, ndata: dict, ntype: str) -> None:
        if ntype not in LOCAL_OUTPUT_TYPES:
            return
        pv = ndata.setdefault("paramValues", {})
        if not isinstance(pv, dict):
            return
        path = _output_path(str(node.get("id", ntype)), ntype)
        pv["path"] = path
        ndata["path"] = path

    def _process_nodes(nodes: list) -> None:
        for node in nodes:
            ndata = node.get("data", {})
            ntype = ndata.get("type", "")
            if ntype in FILE_READ_TYPES or ntype in DATASET_LOAD_TYPES:
                # Keep examples self-contained by providing inline source data only.
                ndata["type"] = "data-reader"
                ndata["sourceType"] = "inline"
                ndata["inlineJson"] = dummy_json
                ndata.pop("paramValues", None)
            else:
                _fill_local_output_paths(node, ndata, ntype)
            # Recurse into sub-flow nodes
            if ntype == "sub-flow":
                _process_nodes(ndata.get("subNodes", []))

    _process_nodes(workflow.get("nodes", []))
