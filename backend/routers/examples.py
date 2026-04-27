"""Example workflow definitions and data serving."""

from __future__ import annotations
import json
import os
from pathlib import Path
from typing import Any

from fastapi import APIRouter
from fastapi.responses import FileResponse

router = APIRouter()

EXAMPLES_DIR = Path(__file__).parent.parent.parent / "examples"
DATA_DIR = EXAMPLES_DIR / "data"

# ── Example definitions ───────────────────────────────────────────────

EXAMPLES: list[dict[str, Any]] = [
    {
        "id": "employee-analysis",
        "title": "Employee Analysis",
        "description": "Analyze employee data: salary distribution, department breakdown, age filtering",
        "dataFile": "employees.jsonl",
        "tags": ["HR", "filter", "chart"],
        "coverColor": "#296dff",
    },
    {
        "id": "sales-dashboard",
        "title": "Sales Dashboard",
        "description": "Product sales analysis: category comparison, regional breakdown, price vs volume",
        "dataFile": "sales.jsonl",
        "tags": ["sales", "chart", "group"],
        "coverColor": "#12B76A",
    },
    {
        "id": "city-comparison",
        "title": "City Comparison",
        "description": "Compare Chinese cities by population, GDP, and area with scatter plots",
        "dataFile": "cities.jsonl",
        "tags": ["geo", "scatter", "compare"],
        "coverColor": "#F79009",
    },
    {
        "id": "student-grades",
        "title": "Student Grades",
        "description": "Analyze student scores across subjects, filter by class, find top performers",
        "dataFile": "students.jsonl",
        "tags": ["education", "filter", "bar chart"],
        "coverColor": "#9E77ED",
    },
    {
        "id": "iot-monitoring",
        "title": "IoT Sensor Monitoring",
        "description": "Monitor sensor readings: temperature trends, filter by location, detect anomalies",
        "dataFile": "iot_sensors.jsonl",
        "tags": ["IoT", "time series", "filter"],
        "coverColor": "#F04438",
    },
    {
        "id": "movie-ratings",
        "title": "Movie Ratings",
        "description": "Explore movie data: ratings vs budget, genre distribution, director comparison",
        "dataFile": "movies.jsonl",
        "tags": ["entertainment", "scatter", "pie"],
        "coverColor": "#E4B045",
    },
    {
        "id": "stock-prices",
        "title": "Stock Price Tracker",
        "description": "Track stock prices: line charts, volume analysis, multi-stock comparison",
        "dataFile": "stocks.jsonl",
        "tags": ["finance", "line chart", "group"],
        "coverColor": "#444CE7",
    },
    {
        "id": "country-stats",
        "title": "Country Statistics",
        "description": "Compare countries by population, GDP growth, and HDI with bar charts",
        "dataFile": "countries.jsonl",
        "tags": ["geo", "bar chart", "compare"],
        "coverColor": "#0BA5EC",
    },
    {
        "id": "order-analysis",
        "title": "Order Analysis",
        "description": "E-commerce orders: filter by status, customer spending, product popularity",
        "dataFile": "orders.jsonl",
        "tags": ["e-commerce", "filter", "pie"],
        "coverColor": "#D92D20",
    },
    {
        "id": "server-health",
        "title": "Server Health Monitor",
        "description": "Monitor server metrics: filter critical servers, CPU vs latency correlation",
        "dataFile": "server_metrics.jsonl",
        "tags": ["DevOps", "filter", "scatter"],
        "coverColor": "#4A1FB8",
    },
    {
        "id": "sports-stats",
        "title": "Sports Statistics",
        "description": "Player performance comparison: points, rebounds, assists across teams",
        "dataFile": "sports.jsonl",
        "tags": ["sports", "bar chart", "compare"],
        "coverColor": "#079455",
    },
    {
        "id": "github-projects",
        "title": "GitHub Projects",
        "description": "Analyze open-source projects: stars vs forks, language distribution, category breakdown",
        "dataFile": "github_projects.jsonl",
        "tags": ["tech", "scatter", "pie"],
        "coverColor": "#363F72",
    },
]


def _load_jsonl(filename: str) -> list[dict]:
    """Load a JSONL file and return as list of dicts."""
    filepath = DATA_DIR / filename
    if not filepath.exists():
        return []
    records = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def _build_workflow(example: dict[str, Any]) -> dict[str, Any]:
    """Build a complete workflow (nodes + edges) for an example."""
    data = _load_jsonl(example["dataFile"])
    columns = list(data[0].keys()) if data else []
    x_pos = 60
    y_pos = 120
    nodes = []
    edges = []

    # 1. Data Reader node
    reader_id = "reader-1"
    nodes.append({
        "id": reader_id,
        "type": "custom",
        "position": {"x": x_pos, "y": y_pos},
        "data": {
            "type": "data-reader",
            "title": example["title"],
            "desc": example["description"],
            "sourceType": "inline",
            "inlineJson": json.dumps(data, ensure_ascii=False),
            "_connectedSourceHandleIds": ["source"],
            "_connectedTargetHandleIds": [],
        },
    })

    # 2. Schema Extractor node
    schema_id = "schema-1"
    nodes.append({
        "id": schema_id,
        "type": "custom",
        "position": {"x": x_pos + 320, "y": y_pos - 80},
        "data": {
            "type": "schema-extractor",
            "title": "Get Schema",
            "desc": "Extract data schema",
            "_connectedSourceHandleIds": [],
            "_connectedTargetHandleIds": ["target"],
        },
    })
    edges.append({
        "id": f"{reader_id}-source-{schema_id}-target",
        "source": reader_id,
        "target": schema_id,
        "sourceHandle": "source",
        "targetHandle": "target",
        "type": "custom",
        "data": {
            "sourceType": "data-reader",
            "targetType": "schema-extractor",
            "_hovering": False,
            "_connectedNodeIsHovering": False,
            "_connectedNodeIsSelected": False,
        },
    })

    # 3. JSON Viewer node
    viewer_id = "viewer-1"
    nodes.append({
        "id": viewer_id,
        "type": "custom",
        "position": {"x": x_pos + 320, "y": y_pos + 80},
        "data": {
            "type": "json-viewer",
            "title": "JSON View",
            "desc": "View raw data",
            "_connectedSourceHandleIds": [],
            "_connectedTargetHandleIds": ["target"],
        },
    })
    edges.append({
        "id": f"{reader_id}-source-{viewer_id}-target",
        "source": reader_id,
        "target": viewer_id,
        "sourceHandle": "source",
        "targetHandle": "target",
        "type": "custom",
        "data": {
            "sourceType": "data-reader",
            "targetType": "json-viewer",
            "_hovering": False,
            "_connectedNodeIsHovering": False,
            "_connectedNodeIsSelected": False,
        },
    })

    # 4. Data Viz node — pick good fields for chart
    # Find a string field for X and numeric field for Y
    x_field = columns[0] if columns else ""
    y_field = ""
    for col in columns[1:]:
        if data and isinstance(data[0].get(col), (int, float)):
            y_field = col
            break
    if not y_field and len(columns) > 1:
        y_field = columns[1]

    viz_id = "viz-1"
    nodes.append({
        "id": viz_id,
        "type": "custom",
        "position": {"x": x_pos + 640, "y": y_pos - 80},
        "data": {
            "type": "data-viz",
            "title": f"{y_field} Chart" if y_field else "Chart",
            "desc": f"{x_field} vs {y_field}" if x_field and y_field else "Data visualization",
            "chartType": "Bar",
            "xField": x_field,
            "yField": y_field,
            "_connectedSourceHandleIds": [],
            "_connectedTargetHandleIds": ["target"],
        },
    })
    edges.append({
        "id": f"{reader_id}-source-{viz_id}-target",
        "source": reader_id,
        "target": viz_id,
        "sourceHandle": "source",
        "targetHandle": "target",
        "type": "custom",
        "data": {
            "sourceType": "data-reader",
            "targetType": "data-viz",
            "_hovering": False,
            "_connectedNodeIsHovering": False,
            "_connectedNodeIsSelected": False,
        },
    })

    # 5. Data Transform node — example filter
    transform_id = "transform-1"
    # Pick a good filter: numeric field > some value
    filter_field = y_field
    filter_val = ""
    if data and filter_field:
        vals = [r.get(filter_field) for r in data if isinstance(r.get(filter_field), (int, float))]
        if vals:
            median_val = sorted(vals)[len(vals) // 2]
            filter_val = str(median_val)

    nodes.append({
        "id": transform_id,
        "type": "custom",
        "position": {"x": x_pos + 640, "y": y_pos + 80},
        "data": {
            "type": "data-transform",
            "title": f"Filter {filter_field}" if filter_field else "Transform",
            "desc": f"{filter_field} > {filter_val}" if filter_field else "Data transformation",
            "operations": [{"type": "filter", "field": filter_field, "operator": ">", "value": filter_val}] if filter_field and filter_val else [],
            "_connectedSourceHandleIds": [],
            "_connectedTargetHandleIds": ["target"],
        },
    })
    edges.append({
        "id": f"{reader_id}-source-{transform_id}-target",
        "source": reader_id,
        "target": transform_id,
        "sourceHandle": "source",
        "targetHandle": "target",
        "type": "custom",
        "data": {
            "sourceType": "data-reader",
            "targetType": "data-transform",
            "_hovering": False,
            "_connectedNodeIsHovering": False,
            "_connectedNodeIsSelected": False,
        },
    })

    return {"nodes": nodes, "edges": edges}


# ── API endpoints ─────────────────────────────────────────────────────

@router.get("/examples")
def list_examples():
    """List all available example workflows."""
    return {"examples": EXAMPLES}


@router.get("/examples/{example_id}")
def get_example(example_id: str):
    """Get a specific example with its full workflow definition."""
    example = next((e for e in EXAMPLES if e["id"] == example_id), None)
    if not example:
        return {"error": f"Example '{example_id}' not found"}, 404
    workflow = _build_workflow(example)
    return {
        "example": example,
        "workflow": workflow,
    }


@router.get("/examples/{example_id}/data")
def get_example_data(example_id: str):
    """Get the raw JSONL data for an example."""
    example = next((e for e in EXAMPLES if e["id"] == example_id), None)
    if not example:
        return {"error": f"Example '{example_id}' not found"}, 404
    data = _load_jsonl(example["dataFile"])
    return {"data": data, "rowCount": len(data)}
