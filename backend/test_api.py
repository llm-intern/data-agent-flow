"""
API-level integration test: starts the FastAPI server and tests
the actual HTTP endpoints for workflow execution.
This simulates what the frontend does.
"""

import sys
import os
import json
import time
import subprocess
import signal
import traceback
import tempfile
import shutil

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import requests
import pandas as pd

# ── Helpers ──────────────────────────────────────────────────────────────

passed = 0
failed = 0
errors = []

def test(name, condition, detail=""):
    global passed, failed
    if condition:
        passed += 1
        print(f"  [PASS] {name}")
    else:
        failed += 1
        msg = f"  [FAIL] {name}" + (f" -- {detail}" if detail else "")
        print(msg)
        errors.append(msg)

API = "http://localhost:8000/api"

# ── Start server ─────────────────────────────────────────────────────────

print("Starting backend server...")
proc = subprocess.Popen(
    [sys.executable, "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"],
    cwd=os.path.dirname(os.path.abspath(__file__)),
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
)

# Wait for server to be ready
ready = False
for _ in range(30):
    try:
        r = requests.get(f"{API}/health", timeout=2)
        if r.status_code == 200:
            ready = True
            break
    except:
        pass
    time.sleep(1)

if not ready:
    print("Server failed to start!")
    proc.kill()
    sys.exit(1)

print("Server ready!\n")

try:
    # ── Section 1: Schema endpoint ───────────────────────────────────────

    print("="*70)
    print("SECTION 1: Schema API")
    print("="*70)

    r = requests.get(f"{API}/nodes/schema")
    data = r.json()
    schemas = data.get("schemas", [])
    test("Schema endpoint returns schemas", len(schemas) >= 140, f"got {len(schemas)}")

    # Check sub_category is present
    with_sub = [s for s in schemas if s.get("sub_category")]
    test("Schemas have sub_category", len(with_sub) > 0, f"got {len(with_sub)}")

    # ── Section 2: Single node execution ─────────────────────────────────

    print("\n" + "="*70)
    print("SECTION 2: Single Node Execution API")
    print("="*70)

    # 2a: data-reader
    sample_json = json.dumps([
        {"name": "Alice", "age": 30, "city": "Beijing", "salary": 50000},
        {"name": "Bob", "age": 25, "city": "Shanghai", "salary": 60000},
        {"name": "Charlie", "age": 35, "city": "Guangzhou", "salary": 75000},
        {"name": "Diana", "age": 28, "city": "Shenzhen", "salary": 55000},
        {"name": "Eve", "age": 42, "city": "Beijing", "salary": 90000},
    ])

    r = requests.post(f"{API}/execute/node", json={
        "nodeType": "data-reader",
        "params": {"sourceType": "inline", "inlineJson": sample_json},
        "inputs": [],
    })
    reader_result = r.json()
    test("data-reader via API", reader_result.get("rowCount") == 5,
         f"got {reader_result.get('rowCount')}, error: {reader_result.get('error')}")

    # 2b: json-viewer (needs upstream input)
    r = requests.post(f"{API}/execute/node", json={
        "nodeType": "json-viewer",
        "params": {},
        "inputs": [reader_result],
    })
    viewer_result = r.json()
    test("json-viewer via API", viewer_result.get("rowCount") == 5,
         f"got {viewer_result.get('rowCount')}")

    # 2c: data-viz (Chart)
    r = requests.post(f"{API}/execute/node", json={
        "nodeType": "data-viz",
        "params": {"chartType": "Bar", "xField": "name", "yField": "salary"},
        "inputs": [reader_result],
    })
    viz_result = r.json()
    test("data-viz via API", viz_result.get("echartOption") is not None,
         f"keys: {list(viz_result.keys())}")
    if viz_result.get("echartOption"):
        opt = viz_result["echartOption"]
        test("data-viz echart has series", len(opt.get("series", [])) > 0)

    # ── Section 3: Pandas nodes via API ──────────────────────────────────

    print("\n" + "="*70)
    print("SECTION 3: Pandas Nodes via API")
    print("="*70)

    # Pandas filter
    r = requests.post(f"{API}/execute/node", json={
        "nodeType": "pandas-filter-rows",
        "params": {"field": "age", "operator": ">", "value": "30"},
        "inputs": [reader_result],
    })
    filter_result = r.json()
    test("pandas-filter-rows via API", filter_result.get("rowCount") == 2,
         f"got {filter_result.get('rowCount')}, error: {filter_result.get('error')}")

    # Pandas groupby
    r = requests.post(f"{API}/execute/node", json={
        "nodeType": "pandas-groupby-agg",
        "params": {"groupBy": "city", "aggColumn": "salary", "aggFunc": "mean"},
        "inputs": [reader_result],
    })
    groupby_result = r.json()
    test("pandas-groupby-agg via API", groupby_result.get("rowCount") >= 2,
         f"got {groupby_result.get('rowCount')}, error: {groupby_result.get('error')}")

    # ── Section 4: Streamlit Charts via API (CRITICAL) ───────────────────

    print("\n" + "="*70)
    print("SECTION 4: Streamlit Charts via API (CRITICAL)")
    print("="*70)

    chart_tests = [
        ("streamlit-line-chart", {"xField": "month", "yField": "revenue"}),
        ("streamlit-bar-chart", {"xField": "month", "yField": "revenue"}),
        ("streamlit-area-chart", {"xField": "month", "yField": "revenue"}),
        ("streamlit-scatter-chart", {"xField": "revenue", "yField": "profit"}),
    ]

    # Create viz data
    viz_data = [
        {"month": "Jan", "revenue": 100, "cost": 60, "profit": 40},
        {"month": "Feb", "revenue": 150, "cost": 80, "profit": 70},
        {"month": "Mar", "revenue": 130, "cost": 75, "profit": 55},
        {"month": "Apr", "revenue": 170, "cost": 90, "profit": 80},
        {"month": "May", "revenue": 200, "cost": 110, "profit": 90},
        {"month": "Jun", "revenue": 220, "cost": 120, "profit": 100},
    ]
    viz_input = {"output": viz_data, "rowCount": 6, "columns": ["month", "revenue", "cost", "profit"]}

    for node_type, params in chart_tests:
        try:
            r = requests.post(f"{API}/execute/node", json={
                "nodeType": node_type,
                "params": params,
                "inputs": [viz_input],
            })
            result = r.json()
            has_echart = result.get("echartOption") is not None
            test(f"{node_type} via API produces echartOption", has_echart,
                 f"keys: {list(result.keys())}")
            if has_echart:
                opt = result["echartOption"]
                test(f"{node_type} has series", len(opt.get("series", [])) > 0)
                test(f"{node_type} has xAxis", "xAxis" in opt)
                test(f"{node_type} has yAxis", "yAxis" in opt)
                test(f"{node_type} has tooltip", "tooltip" in opt)
        except Exception as e:
            test(f"{node_type} via API", False, str(e))

    # Metric
    r = requests.post(f"{API}/execute/node", json={
        "nodeType": "streamlit-metric",
        "params": {"label": "Total Revenue", "valueField": "revenue", "aggFunc": "sum"},
        "inputs": [viz_input],
    })
    metric_result = r.json()
    test("streamlit-metric via API", metric_result.get("isMetric") == True,
         f"got {metric_result.get('isMetric')}")
    test("streamlit-metric value", metric_result.get("metric", {}).get("value") == 970,
         f"got {metric_result.get('metric', {}).get('value')}")

    # ── Section 5: Full Workflow Execution ───────────────────────────────

    print("\n" + "="*70)
    print("SECTION 5: Full Workflow Execution")
    print("="*70)

    # Build a workflow: data-reader → pandas-filter → streamlit-bar-chart
    workflow = {
        "nodes": [
            {
                "id": "n1",
                "type": "custom",
                "position": {"x": 0, "y": 0},
                "data": {
                    "type": "data-reader",
                    "title": "Data Reader",
                    "desc": "",
                    "sourceType": "inline",
                    "inlineJson": sample_json,
                },
            },
            {
                "id": "n2",
                "type": "custom",
                "position": {"x": 300, "y": 0},
                "data": {
                    "type": "pandas-filter-rows",
                    "title": "Filter",
                    "desc": "",
                    "field": "age",
                    "operator": ">",
                    "value": "28",
                },
            },
            {
                "id": "n3",
                "type": "custom",
                "position": {"x": 600, "y": 0},
                "data": {
                    "type": "streamlit-bar-chart",
                    "title": "Bar Chart",
                    "desc": "",
                    "xField": "name",
                    "yField": "salary",
                },
            },
        ],
        "edges": [
            {"id": "e1", "source": "n1", "target": "n2"},
            {"id": "e2", "source": "n2", "target": "n3"},
        ],
    }

    r = requests.post(f"{API}/execute/workflow", json=workflow)
    wf_result = r.json()
    test("Workflow execution", wf_result.get("error") is None,
         f"error: {wf_result.get('error')}")

    results = wf_result.get("results", {})
    test("Workflow has 3 results", len(results) == 3, f"got {len(results)}")

    # Check n1 (data-reader)
    n1_result = results.get("n1", {})
    test("Workflow n1 (data-reader)", n1_result.get("rowCount") == 5,
         f"got {n1_result.get('rowCount')}")

    # Check n2 (filter)
    n2_result = results.get("n2", {})
    test("Workflow n2 (filter)", n2_result.get("rowCount") == 3,
         f"got {n2_result.get('rowCount')}, error: {n2_result.get('error')}")

    # Check n3 (bar chart) — THIS IS THE CRITICAL TEST
    n3_result = results.get("n3", {})
    has_echart = n3_result.get("echartOption") is not None
    test("Workflow n3 (bar chart) has echartOption", has_echart,
         f"keys: {list(n3_result.keys())}")
    if has_echart:
        opt = n3_result["echartOption"]
        test("Workflow bar chart has series", len(opt.get("series", [])) > 0)
        test("Workflow bar chart has xAxis", "xAxis" in opt)
        test("Workflow bar chart has yAxis", "yAxis" in opt)
        test("Workflow bar chart has tooltip", "tooltip" in opt)
        # Validate data
        if opt.get("series") and len(opt["series"]) > 0:
            series_data = opt["series"][0].get("data", [])
            test("Workflow bar chart series data non-empty", len(series_data) > 0,
                 f"length: {len(series_data)}")

    # ── Section 6: Complex Workflow with Multiple Charts ─────────────────

    print("\n" + "="*70)
    print("SECTION 6: Complex Multi-Chart Workflow")
    print("="*70)

    # data-reader → pandas-groupby-agg → [streamlit-bar-chart, streamlit-line-chart, streamlit-metric]
    complex_wf = {
        "nodes": [
            {
                "id": "src",
                "type": "custom",
                "position": {"x": 0, "y": 0},
                "data": {
                    "type": "data-reader",
                    "title": "Data",
                    "desc": "",
                    "sourceType": "inline",
                    "inlineJson": sample_json,
                },
            },
            {
                "id": "grp",
                "type": "custom",
                "position": {"x": 300, "y": 0},
                "data": {
                    "type": "pandas-groupby-agg",
                    "title": "GroupBy City",
                    "desc": "",
                    "groupBy": "city",
                    "aggColumn": "salary",
                    "aggFunc": "mean",
                },
            },
            {
                "id": "bar",
                "type": "custom",
                "position": {"x": 600, "y": -100},
                "data": {
                    "type": "streamlit-bar-chart",
                    "title": "Bar Chart",
                    "desc": "",
                    "xField": "city",
                    "yField": "salary",
                },
            },
            {
                "id": "line",
                "type": "custom",
                "position": {"x": 600, "y": 0},
                "data": {
                    "type": "streamlit-line-chart",
                    "title": "Line Chart",
                    "desc": "",
                    "xField": "city",
                    "yField": "salary",
                },
            },
            {
                "id": "metric",
                "type": "custom",
                "position": {"x": 600, "y": 100},
                "data": {
                    "type": "streamlit-metric",
                    "title": "Metric",
                    "desc": "",
                    "label": "Avg Salary",
                    "valueField": "salary",
                    "aggFunc": "mean",
                },
            },
        ],
        "edges": [
            {"id": "e1", "source": "src", "target": "grp"},
            {"id": "e2", "source": "grp", "target": "bar"},
            {"id": "e3", "source": "grp", "target": "line"},
            {"id": "e4", "source": "grp", "target": "metric"},
        ],
    }

    r = requests.post(f"{API}/execute/workflow", json=complex_wf)
    cwf_result = r.json()
    test("Complex workflow execution", cwf_result.get("error") is None,
         f"error: {cwf_result.get('error')}")

    cresults = cwf_result.get("results", {})

    # Bar chart
    bar_result = cresults.get("bar", {})
    test("Complex wf bar chart has echartOption", bar_result.get("echartOption") is not None,
         f"keys: {list(bar_result.keys())}")

    # Line chart
    line_result = cresults.get("line", {})
    test("Complex wf line chart has echartOption", line_result.get("echartOption") is not None,
         f"keys: {list(line_result.keys())}")

    # Metric
    metric_result = cresults.get("metric", {})
    test("Complex wf metric has isMetric", metric_result.get("isMetric") == True,
         f"got {metric_result.get('isMetric')}")

    # ── Section 7: Pandas Pipeline → Streamlit Chart ─────────────────────

    print("\n" + "="*70)
    print("SECTION 7: Pandas Pipeline → Streamlit Chart")
    print("="*70)

    # Create temp CSV
    tmpdir = tempfile.mkdtemp()
    csv_path = os.path.join(tmpdir, "sales.csv")
    pd.DataFrame({
        "product": ["A", "B", "C", "D", "E"],
        "sales": [100, 200, 150, 300, 250],
        "region": ["East", "West", "East", "West", "East"],
    }).to_csv(csv_path, index=False)

    pipeline_wf = {
        "nodes": [
            {
                "id": "read",
                "type": "custom",
                "position": {"x": 0, "y": 0},
                "data": {
                    "type": "pandas-read-csv",
                    "title": "Read CSV",
                    "desc": "",
                    "path": csv_path,
                },
            },
            {
                "id": "sort",
                "type": "custom",
                "position": {"x": 300, "y": 0},
                "data": {
                    "type": "pandas-sort-values",
                    "title": "Sort",
                    "desc": "",
                    "sortBy": "sales",
                    "ascending": "false",
                },
            },
            {
                "id": "chart",
                "type": "custom",
                "position": {"x": 600, "y": 0},
                "data": {
                    "type": "streamlit-bar-chart",
                    "title": "Sales Bar Chart",
                    "desc": "",
                    "xField": "product",
                    "yField": "sales",
                },
            },
        ],
        "edges": [
            {"id": "e1", "source": "read", "target": "sort"},
            {"id": "e2", "source": "sort", "target": "chart"},
        ],
    }

    r = requests.post(f"{API}/execute/workflow", json=pipeline_wf)
    pl_result = r.json()
    test("Pandas pipeline workflow", pl_result.get("error") is None,
         f"error: {pl_result.get('error')}")

    pl_results = pl_result.get("results", {})
    chart_result = pl_results.get("chart", {})
    test("Pandas pipeline bar chart has echartOption",
         chart_result.get("echartOption") is not None,
         f"keys: {list(chart_result.keys())}")
    if chart_result.get("echartOption"):
        opt = chart_result["echartOption"]
        test("Pandas pipeline bar chart has series", len(opt.get("series", [])) > 0)
        test("Pandas pipeline bar chart has xAxis", "xAxis" in opt)

    # Cleanup
    shutil.rmtree(tmpdir, ignore_errors=True)

finally:
    # Kill server
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except:
        proc.kill()

# ── Summary ─────────────────────────────────────────────────────────────

print("\n" + "="*70)
print("SUMMARY")
print("="*70)
print(f"  Passed: {passed}")
print(f"  Failed: {failed}")
print(f"  Total:  {passed + failed}")

if errors:
    print(f"\n  Failed tests ({len(errors)}):")
    for e in errors:
        print(f"    {e}")

sys.exit(1 if failed > 0 else 0)
