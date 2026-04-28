"""
Comprehensive test suite for Data Agent Flow node executors.
Tests all categories: IO, Pandas, NumPy, Streamlit, OpenAI, Polars, Datasets.
Focuses on data flow correctness and Streamlit visualization output.

Executor API:
  - executor(params: dict, inputs: list[dict]) -> dict
  - params = node's own configuration (from the right panel)
  - inputs = list of upstream node result dicts
  - result dict has at least {"output": ...} for downstream consumption
  - _df_from_input(inp) extracts DataFrame from inp["output"] or inp itself
"""

import sys
import os
import json
import traceback
import tempfile
import shutil
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import all node modules to trigger registration
import engine.node_executors  # IO nodes registered here
import engine.nodes_pandas
import engine.nodes_numpy
import engine.nodes_streamlit
import engine.nodes_openai
import engine.nodes_polars
import engine.nodes_datasets

from engine.node_executors import _NODE_REGISTRY as EXECUTORS, _df_from_input
from engine.schemas import _SCHEMA_REGISTRY as SCHEMAS

import pandas as pd
import numpy as np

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

def run_node(node_type: str, inputs: list, params: dict) -> dict:
    """Execute a node. inputs is a list of upstream result dicts."""
    executor = EXECUTORS.get(node_type)
    if executor is None:
        raise ValueError(f"No executor for node type: {node_type}")
    return executor(params, inputs)

def df_result(result: dict) -> pd.DataFrame:
    """Extract DataFrame from a node result dict using the standard helper."""
    return _df_from_input(result)

def make_input(df: pd.DataFrame) -> dict:
    """Create an upstream input dict from a DataFrame (matching executor output format)."""
    return {"output": df.to_dict(orient="records")}

# ── Section 1: Schema & Registration ────────────────────────────────────

print("\n" + "="*70)
print("SECTION 1: Schema & Registration")
print("="*70)

test("All schemas registered", len(SCHEMAS) >= 140, f"got {len(SCHEMAS)}")
test("All executors registered", len(EXECUTORS) >= 140, f"got {len(EXECUTORS)}")

schema_without_executor = [k for k in SCHEMAS if k not in EXECUTORS]
test("Every schema has executor", len(schema_without_executor) == 0,
     f"missing: {schema_without_executor[:5]}")

executor_without_schema = [k for k in EXECUTORS if k not in SCHEMAS]
test("Every executor has schema", len(executor_without_schema) == 0,
     f"missing: {executor_without_schema[:5]}")

from collections import Counter
cat_counts = Counter(s.category for s in SCHEMAS.values())
print(f"\n  Node counts by category:")
for cat, count in sorted(cat_counts.items()):
    print(f"    {cat}: {count}")

# ── Section 2: IO Nodes ─────────────────────────────────────────────────

print("\n" + "="*70)
print("SECTION 2: IO Nodes (data-reader, json-viewer, data-viz, etc.)")
print("="*70)

# 2a: data-reader
sample_json = json.dumps([
    {"name": "Alice", "age": 30, "city": "Beijing", "salary": 50000},
    {"name": "Bob", "age": 25, "city": "Shanghai", "salary": 60000},
    {"name": "Charlie", "age": 35, "city": "Guangzhou", "salary": 75000},
    {"name": "Diana", "age": 28, "city": "Shenzhen", "salary": 55000},
    {"name": "Eve", "age": 42, "city": "Beijing", "salary": 90000},
])

try:
    r = run_node("data-reader", [], {"sourceType": "inline", "inlineJson": sample_json})
    test("data-reader runs", "output" in r, f"keys: {list(r.keys())}")
    test("data-reader has preview", "preview" in r, f"keys: {list(r.keys())}")
    test("data-reader rowCount", r.get("rowCount") == 5, f"got {r.get('rowCount')}")
    test("data-reader columns", r.get("columns") == ["name", "age", "city", "salary"],
         f"got {r.get('columns')}")
    df_reader = df_result(r)
    test("data-reader df extraction", len(df_reader) == 5, f"got {len(df_reader)} rows")
except Exception as e:
    test("data-reader", False, str(e))
    traceback.print_exc()

# 2b: json-viewer
try:
    reader_result = run_node("data-reader", [], {"sourceType": "inline", "inlineJson": sample_json})
    r = run_node("json-viewer", [reader_result], {})
    test("json-viewer runs", "output" in r, f"keys: {list(r.keys())}")
    test("json-viewer has json", "json" in r, f"keys: {list(r.keys())}")
    test("json-viewer rowCount", r.get("rowCount") == 5, f"got {r.get('rowCount')}")
except Exception as e:
    test("json-viewer", False, str(e))

# 2c: data-viz (Chart)
try:
    reader_result = run_node("data-reader", [], {"sourceType": "inline", "inlineJson": sample_json})
    r = run_node("data-viz", [reader_result], {"chartType": "Bar", "xField": "name", "yField": "salary"})
    test("data-viz runs", "output" in r, f"keys: {list(r.keys())}")
    test("data-viz has echartOption", "echartOption" in r, f"keys: {list(r.keys())}")
    if "echartOption" in r:
        opt = r["echartOption"]
        test("data-viz echart has series", len(opt.get("series", [])) > 0,
             f"series length: {len(opt.get('series', []))}")
        test("data-viz echart has xAxis", "xAxis" in opt, f"keys: {list(opt.keys())}")
except Exception as e:
    test("data-viz", False, str(e))

# 2d: schema-extractor
try:
    reader_result = run_node("data-reader", [], {"sourceType": "inline", "inlineJson": sample_json})
    r = run_node("schema-extractor", [reader_result], {})
    test("schema-extractor runs", "output" in r, f"keys: {list(r.keys())}")
    test("schema-extractor has schema", "schema" in r, f"keys: {list(r.keys())}")
    test("schema-extractor columnCount", r.get("columnCount") == 4, f"got {r.get('columnCount')}")
except Exception as e:
    test("schema-extractor", False, str(e))

# ── Section 3: Pandas Nodes ─────────────────────────────────────────────

print("\n" + "="*70)
print("SECTION 3: Pandas Nodes")
print("="*70)

# Create temp files for read tests
tmpdir = tempfile.mkdtemp()
csv_path = os.path.join(tmpdir, "test.csv")
json_path = os.path.join(tmpdir, "test.json")
parquet_path = os.path.join(tmpdir, "test.parquet")

sample_df = pd.DataFrame({
    "name": ["Alice", "Bob", "Charlie", "Diana", "Eve"],
    "age": [25, 30, 35, 28, 42],
    "salary": [50000, 60000, 75000, 55000, 90000],
    "dept": ["Eng", "Sales", "Eng", "HR", "Eng"],
})
sample_df.to_csv(csv_path, index=False)
sample_df.to_json(json_path, orient="records")
sample_df.to_parquet(parquet_path, index=False)

# Standard input for downstream nodes
base_input = make_input(sample_df)

# 3a: Input nodes
print("\n  --- Pandas Input ---")
try:
    r = run_node("pandas-read-csv", [], {"path": csv_path})
    df = df_result(r)
    test("pandas-read-csv", len(df) == 5, f"got {len(df)} rows, error: {r.get('error')}")
    test("pandas-read-csv cols", list(df.columns) == ["name", "age", "salary", "dept"],
         f"got {list(df.columns)}")
except Exception as e:
    test("pandas-read-csv", False, str(e))

try:
    r = run_node("pandas-read-json", [], {"path": json_path})
    df = df_result(r)
    test("pandas-read-json", len(df) == 5, f"got {len(df)} rows, error: {r.get('error')}")
except Exception as e:
    test("pandas-read-json", False, str(e))

try:
    r = run_node("pandas-read-parquet", [], {"path": parquet_path})
    df = df_result(r)
    test("pandas-read-parquet", len(df) == 5, f"got {len(df)} rows, error: {r.get('error')}")
except Exception as e:
    test("pandas-read-parquet", False, str(e))

# 3b: Column operations
print("\n  --- Pandas Column Ops ---")
try:
    r = run_node("pandas-select-columns", [base_input], {"columns": "name,age"})
    df = df_result(r)
    test("pandas-select-columns", list(df.columns) == ["name", "age"],
         f"got {list(df.columns)}")
except Exception as e:
    test("pandas-select-columns", False, str(e))

try:
    r = run_node("pandas-rename-columns", [base_input], {"mapping": "name:full_name\nage:years"})
    df = df_result(r)
    test("pandas-rename-columns", "full_name" in df.columns,
         f"got {list(df.columns)}")
except Exception as e:
    test("pandas-rename-columns", False, str(e))

try:
    r = run_node("pandas-drop-columns", [base_input], {"columns": "dept"})
    df = df_result(r)
    test("pandas-drop-columns", "dept" not in df.columns,
         f"got {list(df.columns)}")
except Exception as e:
    test("pandas-drop-columns", False, str(e))

try:
    r = run_node("pandas-filter-rows", [base_input], {"field": "age", "operator": ">", "value": "30"})
    df = df_result(r)
    test("pandas-filter-rows", len(df) == 2,
         f"got {len(df)} rows")
except Exception as e:
    test("pandas-filter-rows", False, str(e))

try:
    r = run_node("pandas-query", [base_input], {"expr": "dept == 'Eng' and age > 30"})
    df = df_result(r)
    test("pandas-query", len(df) == 2,
         f"got {len(df)} rows, error: {r.get('error')}")
except Exception as e:
    test("pandas-query", False, str(e))

# 3c: Transform
print("\n  --- Pandas Transform ---")
try:
    r = run_node("pandas-assign", [base_input], {"assignments": "bonus=salary*0.1"})
    df = df_result(r)
    test("pandas-assign", "bonus" in df.columns,
         f"got {list(df.columns)}, error: {r.get('error')}")
except Exception as e:
    test("pandas-assign", False, str(e))

try:
    r = run_node("pandas-astype", [base_input], {"mapping": "age:float"})
    df = df_result(r)
    test("pandas-astype", df["age"].dtype == float,
         f"got {df['age'].dtype}, error: {r.get('error')}")
except Exception as e:
    test("pandas-astype", False, str(e))

# 3d: Cleaning
print("\n  --- Pandas Cleaning ---")
df_with_na = pd.DataFrame({"a": [1, None, 3, None, 5], "b": ["x", "y", None, "z", "w"]})
na_input = make_input(df_with_na)

try:
    r = run_node("pandas-fillna", [na_input], {"value": "0"})
    df = df_result(r)
    test("pandas-fillna", df.isna().sum().sum() == 0,
         f"still has {df.isna().sum().sum()} NAs, error: {r.get('error')}")
except Exception as e:
    test("pandas-fillna", False, str(e))

try:
    r = run_node("pandas-dropna", [na_input], {})
    df = df_result(r)
    test("pandas-dropna", len(df) == 2,
         f"got {len(df)} rows")
except Exception as e:
    test("pandas-dropna", False, str(e))

try:
    df_dups = pd.DataFrame({"a": [1, 1, 2, 3, 3], "b": [10, 10, 20, 30, 30]})
    r = run_node("pandas-drop-duplicates", [make_input(df_dups)], {})
    df = df_result(r)
    test("pandas-drop-duplicates", len(df) == 3,
         f"got {len(df)} rows")
except Exception as e:
    test("pandas-drop-duplicates", False, str(e))

try:
    r = run_node("pandas-sort-values", [base_input], {"sortBy": "age", "ascending": "false"})
    df = df_result(r)
    test("pandas-sort-values", df["age"].iloc[0] == 42,
         f"first age is {df['age'].iloc[0]}")
except Exception as e:
    test("pandas-sort-values", False, str(e))

# 3e: Combine
print("\n  --- Pandas Combine ---")
try:
    r = run_node("pandas-groupby-agg", [base_input], {"groupBy": "dept", "aggColumn": "salary", "aggFunc": "mean"})
    df = df_result(r)
    test("pandas-groupby-agg", len(df) == 3,
         f"got {len(df)} groups, error: {r.get('error')}")
except Exception as e:
    test("pandas-groupby-agg", False, str(e))

try:
    df1 = pd.DataFrame({"key": [1, 2], "val1": ["a", "b"]})
    df2 = pd.DataFrame({"key": [1, 2], "val2": ["x", "y"]})
    r = run_node("pandas-merge", [make_input(df1), make_input(df2)], {"on": "key", "how": "inner"})
    df = df_result(r)
    test("pandas-merge", "val1" in df.columns and "val2" in df.columns,
         f"got {list(df.columns)}, error: {r.get('error')}")
except Exception as e:
    test("pandas-merge", False, str(e))

try:
    df1 = pd.DataFrame({"a": [1, 2]})
    df2 = pd.DataFrame({"a": [3, 4]})
    r = run_node("pandas-concat", [make_input(df1), make_input(df2)], {"axis": "0"})
    df = df_result(r)
    test("pandas-concat", len(df) == 4,
         f"got {len(df)} rows, error: {r.get('error')}")
except Exception as e:
    test("pandas-concat", False, str(e))

try:
    r = run_node("pandas-pivot-table", [base_input],
                 {"index": "dept", "columns": "name", "values": "salary", "aggFunc": "sum"})
    df = df_result(r)
    test("pandas-pivot-table", len(df) > 0,
         f"got {len(df)} rows, error: {r.get('error')}")
except Exception as e:
    test("pandas-pivot-table", False, str(e))

try:
    wide_df = pd.DataFrame({"id": [1, 2], "type": ["A", "B"], "Jan": [10, 20], "Feb": [30, 40]})
    r = run_node("pandas-melt", [make_input(wide_df)], {"idVars": "id,type", "valueVars": "Jan,Feb"})
    df = df_result(r)
    test("pandas-melt", len(df) == 4,
         f"got {len(df)} rows, error: {r.get('error')}")
except Exception as e:
    test("pandas-melt", False, str(e))

try:
    df_lists = pd.DataFrame({"a": [[1, 2], [3, 4, 5]]})
    r = run_node("pandas-explode", [make_input(df_lists)], {"column": "a"})
    df = df_result(r)
    test("pandas-explode", len(df) == 5,
         f"got {len(df)} rows, error: {r.get('error')}")
except Exception as e:
    test("pandas-explode", False, str(e))

# 3f: Inspect
print("\n  --- Pandas Inspect ---")
try:
    r = run_node("pandas-head", [base_input], {"n": 3})
    df = df_result(r)
    test("pandas-head", len(df) == 3, f"got {len(df)} rows")
except Exception as e:
    test("pandas-head", False, str(e))

try:
    r = run_node("pandas-sample", [base_input], {"n": 2, "randomState": 42})
    df = df_result(r)
    test("pandas-sample", len(df) == 2, f"got {len(df)} rows, error: {r.get('error')}")
except Exception as e:
    test("pandas-sample", False, str(e))

try:
    r = run_node("pandas-describe", [base_input], {})
    test("pandas-describe runs", "output" in r, f"keys: {list(r.keys())}, error: {r.get('error')}")
except Exception as e:
    test("pandas-describe", False, str(e))

try:
    r = run_node("pandas-value-counts", [base_input], {"column": "dept"})
    test("pandas-value-counts runs", "output" in r, f"keys: {list(r.keys())}, error: {r.get('error')}")
except Exception as e:
    test("pandas-value-counts", False, str(e))

# 3g: Output
print("\n  --- Pandas Output ---")
try:
    out_csv = os.path.join(tmpdir, "out.csv")
    r = run_node("pandas-to-csv", [base_input], {"path": out_csv})
    test("pandas-to-csv", os.path.exists(out_csv), f"error: {r.get('error')}")
except Exception as e:
    test("pandas-to-csv", False, str(e))

try:
    out_json = os.path.join(tmpdir, "out.json")
    r = run_node("pandas-to-json", [base_input], {"path": out_json})
    test("pandas-to-json", os.path.exists(out_json), f"error: {r.get('error')}")
except Exception as e:
    test("pandas-to-json", False, str(e))

try:
    out_parquet = os.path.join(tmpdir, "out.parquet")
    r = run_node("pandas-to-parquet", [base_input], {"path": out_parquet})
    test("pandas-to-parquet", os.path.exists(out_parquet), f"error: {r.get('error')}")
except Exception as e:
    test("pandas-to-parquet", False, str(e))

# ── Section 4: NumPy Nodes ──────────────────────────────────────────────

print("\n" + "="*70)
print("SECTION 4: NumPy Nodes")
print("="*70)

try:
    r = run_node("np-array", [], {"data": "[1, 2, 3, 4, 5]"})
    test("np-array runs", "output" in r, f"keys: {list(r.keys())}")
except Exception as e:
    test("np-array", False, str(e))

try:
    arr = np.array([[1,2,3],[4,5,6]])
    r = run_node("np-reshape", [{"output": arr}], {"shape": "3,2"})
    test("np-reshape runs", "output" in r, f"keys: {list(r.keys())}")
except Exception as e:
    test("np-reshape", False, str(e))

try:
    arr = np.array([10, 20, 30, 40, 50])
    r = run_node("np-stats", [{"output": arr}], {})
    test("np-stats runs", "output" in r, f"keys: {list(r.keys())}")
except Exception as e:
    test("np-stats", False, str(e))

try:
    a = np.array([1, 2, 3])
    b = np.array([4, 5, 6])
    r = run_node("np-arithmetic", [{"output": a}, {"output": b}], {"operation": "add"})
    test("np-arithmetic runs", "output" in r, f"keys: {list(r.keys())}")
except Exception as e:
    test("np-arithmetic", False, str(e))

try:
    a = np.array([1, 2, 3])
    b = np.array([4, 5, 6])
    r = run_node("np-concat", [{"output": a}, {"output": b}], {})
    test("np-concat runs", "output" in r, f"keys: {list(r.keys())}")
except Exception as e:
    test("np-concat", False, str(e))

# ── Section 5: Streamlit Visualization Nodes (CRITICAL) ─────────────────

print("\n" + "="*70)
print("SECTION 5: Streamlit Visualization Nodes (CRITICAL)")
print("="*70)

# Build a dataframe for visualization tests
viz_df = pd.DataFrame({
    "month": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
    "revenue": [100, 150, 130, 170, 200, 220],
    "cost": [60, 80, 75, 90, 110, 120],
    "profit": [40, 70, 55, 80, 90, 100],
})
viz_input = make_input(viz_df)

# 5a: Display nodes
print("\n  --- Streamlit Display ---")

display_tests = [
    ("streamlit-write", {"text": "Sales Report"}),
    ("streamlit-markdown", {"body": "# Report\n## Summary"}),
    ("streamlit-code", {"code": "print('hello')", "language": "python"}),
    ("streamlit-json", {}),
    ("streamlit-dataframe", {}),
    ("streamlit-data-editor", {}),
    ("streamlit-table", {}),
]

for node_type, params in display_tests:
    try:
        r = run_node(node_type, [viz_input], params)
        test(f"{node_type} runs", "output" in r, f"keys: {list(r.keys())}")
    except Exception as e:
        test(f"{node_type}", False, str(e))

# 5b: Chart nodes — THIS IS THE CRITICAL SECTION
print("\n  --- Streamlit Charts (CRITICAL) ---")

# Test each chart type with proper params matching the ParamSchema
chart_tests = [
    ("streamlit-line-chart", {"xField": "month", "yField": "revenue"}),
    ("streamlit-bar-chart", {"xField": "month", "yField": "revenue"}),
    ("streamlit-area-chart", {"xField": "month", "yField": "revenue"}),
    ("streamlit-scatter-chart", {"xField": "revenue", "yField": "profit"}),
]

for node_type, chart_params in chart_tests:
    try:
        r = run_node(node_type, [viz_input], chart_params)
        has_echart = r.get("echartOption") is not None
        test(f"{node_type} produces echartOption", has_echart,
             f"keys: {list(r.keys())}")

        if has_echart:
            opt = r["echartOption"]
            test(f"{node_type} has series", "series" in opt and len(opt["series"]) > 0,
                 f"series length: {len(opt.get('series', []))}")
            test(f"{node_type} has xAxis", "xAxis" in opt,
                 f"keys: {list(opt.keys())}")
            test(f"{node_type} has yAxis", "yAxis" in opt,
                 f"keys: {list(opt.keys())}")
            test(f"{node_type} has tooltip", "tooltip" in opt,
                 f"keys: {list(opt.keys())}")

            # Validate series data
            for i, s in enumerate(opt.get("series", [])):
                test(f"{node_type} series[{i}] has data", "data" in s,
                     f"keys: {list(s.keys())}")
                if "data" in s:
                    test(f"{node_type} series[{i}] data non-empty", len(s["data"]) > 0,
                         f"length: {len(s['data'])}")
    except Exception as e:
        test(f"{node_type}", False, str(e))
        traceback.print_exc()

# Test chart with color/group field
print("\n  --- Streamlit Charts with grouping ---")
grouped_df = pd.DataFrame({
    "month": ["Jan", "Jan", "Feb", "Feb", "Mar", "Mar"],
    "type": ["A", "B", "A", "B", "A", "B"],
    "value": [10, 20, 30, 40, 50, 60],
})
grouped_input = make_input(grouped_df)

for chart_type in ["streamlit-line-chart", "streamlit-bar-chart", "streamlit-area-chart"]:
    try:
        r = run_node(chart_type, [grouped_input],
                     {"xField": "month", "yField": "value", "colorField": "type"})
        has_echart = r.get("echartOption") is not None
        test(f"{chart_type} grouped produces echartOption", has_echart,
             f"keys: {list(r.keys())}")
        if has_echart:
            opt = r["echartOption"]
            test(f"{chart_type} grouped has multiple series",
                 len(opt.get("series", [])) == 2,
                 f"series count: {len(opt.get('series', []))}")
            test(f"{chart_type} grouped has legend",
                 "legend" in opt,
                 f"keys: {list(opt.keys())}")
    except Exception as e:
        test(f"{chart_type} grouped", False, str(e))

# 5c: Metric node
print("\n  --- Streamlit Metric ---")
try:
    r = run_node("streamlit-metric", [viz_input],
                 {"label": "Total Revenue", "valueField": "revenue", "aggFunc": "sum"})
    test("streamlit-metric has isMetric", r.get("isMetric") == True,
         f"got {r.get('isMetric')}")
    test("streamlit-metric has metric", r.get("metric") is not None,
         f"keys: {list(r.keys())}")
    if r.get("metric"):
        test("streamlit-metric label", r["metric"].get("label") == "Total Revenue",
             f"got: {r['metric'].get('label')}")
        test("streamlit-metric value", r["metric"].get("value") is not None,
             f"got: {r['metric'].get('value')}")
        expected_sum = viz_df["revenue"].sum()
        test("streamlit-metric sum correct",
             r["metric"].get("value") == expected_sum,
             f"expected {expected_sum}, got {r['metric'].get('value')}")
except Exception as e:
    test("streamlit-metric", False, str(e))
    traceback.print_exc()

# 5d: Input widgets (no inputs, just params)
print("\n  --- Streamlit Input Widgets ---")

widget_tests = [
    ("streamlit-text-input", {"label": "Name", "value": "Hello"}),
    ("streamlit-text-area", {"label": "Desc", "value": "Long text"}),
    ("streamlit-number-input", {"label": "Count", "value": 10}),
    ("streamlit-selectbox", {"label": "Choice", "options": "A\nB\nC"}),
    ("streamlit-multiselect", {"label": "Choices", "options": "A\nB\nC"}),
    ("streamlit-slider", {"label": "Range", "value": 50}),
    ("streamlit-checkbox", {"label": "Enable", "value": "true"}),
    ("streamlit-button", {"label": "Submit"}),
    ("streamlit-file-uploader", {"label": "Upload", "fileType": "csv"}),
]

for node_type, params in widget_tests:
    try:
        r = run_node(node_type, [], params)
        test(f"{node_type} runs", "output" in r, f"keys: {list(r.keys())}")
    except Exception as e:
        test(f"{node_type}", False, str(e))

# 5e: Media & Layout
print("\n  --- Streamlit Media & Layout ---")

media_layout_tests = [
    ("streamlit-image", {}, {"url": "https://example.com/img.png"}),
    ("streamlit-audio", {}, {"url": "https://example.com/audio.mp3"}),
    ("streamlit-video", {}, {"url": "https://example.com/video.mp4"}),
    ("streamlit-download-button", [viz_input], {"label": "Download", "fileName": "data.csv"}),
    ("streamlit-columns", [viz_input], {"spec": "1,1,1"}),
    ("streamlit-tabs", [viz_input], {"labels": "Tab1\nTab2\nTab3"}),
    ("streamlit-expander", [viz_input], {"label": "Details", "expanded": "true"}),
]

for item in media_layout_tests:
    node_type = item[0]
    inputs = item[1] if isinstance(item[1], list) else []
    params = item[2] if len(item) > 2 else item[1] if isinstance(item[1], dict) else {}
    try:
        r = run_node(node_type, inputs, params)
        test(f"{node_type} runs", "output" in r, f"keys: {list(r.keys())}")
    except Exception as e:
        test(f"{node_type}", False, str(e))

# ── Section 6: Polars Nodes ─────────────────────────────────────────────

print("\n" + "="*70)
print("SECTION 6: Polars Nodes")
print("="*70)

try:
    import polars as pl
    has_polars = True
except ImportError:
    has_polars = False
    print("  (polars not installed, skipping)")

if has_polars:
    try:
        r = run_node("polars-read-csv", [], {"path": csv_path})
        test("polars-read-csv runs", "output" in r, f"keys: {list(r.keys())}, error: {r.get('error')}")
    except Exception as e:
        test("polars-read-csv", False, str(e))

    try:
        pl_df = pl.read_csv(csv_path)
        pl_input = {"output": pl_df.to_pandas().to_dict(orient="records")}  # polars nodes use _df_from_input
        r = run_node("polars-select-columns", [pl_input], {"columns": "name,age"})
        test("polars-select-columns runs", "output" in r, f"keys: {list(r.keys())}, error: {r.get('error')}")
    except Exception as e:
        test("polars-select-columns", False, str(e))

    try:
        pl_df = pl.read_csv(csv_path)
        pl_input = {"output": pl_df.to_pandas().to_dict(orient="records")}
        r = run_node("polars-filter-rows", [pl_input], {"condition": 'pl.col("age") > 30'})
        test("polars-filter-rows runs", "output" in r, f"keys: {list(r.keys())}, error: {r.get('error')}")
    except Exception as e:
        test("polars-filter-rows", False, str(e))

    try:
        pl_df = pl.read_csv(csv_path)
        pl_input = {"output": pl_df.to_pandas().to_dict(orient="records")}
        r = run_node("polars-sort", [pl_input], {"by": "age", "descending": "True"})
        test("polars-sort runs", "output" in r, f"keys: {list(r.keys())}, error: {r.get('error')}")
    except Exception as e:
        test("polars-sort", False, str(e))

    try:
        pl_df = pl.read_csv(csv_path)
        pl_input = {"output": pl_df.to_pandas().to_dict(orient="records")}
        r = run_node("polars-group-by-agg", [pl_input], {"groupBy": "dept", "aggExpr": 'pl.col("salary").mean()'})
        test("polars-group-by-agg runs", "output" in r, f"keys: {list(r.keys())}, error: {r.get('error')}")
    except Exception as e:
        test("polars-group-by-agg", False, str(e))

    try:
        pl_df = pl.read_csv(csv_path)
        pl_input = {"output": pl_df.to_pandas().to_dict(orient="records")}
        r = run_node("polars-to-pandas", [pl_input], {})
        test("polars-to-pandas runs", "output" in r, f"keys: {list(r.keys())}, error: {r.get('error')}")
    except Exception as e:
        test("polars-to-pandas", False, str(e))

    try:
        pl_df = pl.read_csv(csv_path)
        pl_input = {"output": pl_df.to_pandas().to_dict(orient="records")}
        r = run_node("polars-head", [pl_input], {"n": 3})
        test("polars-head runs", "output" in r, f"keys: {list(r.keys())}, error: {r.get('error')}")
    except Exception as e:
        test("polars-head", False, str(e))

    try:
        pl_df = pl.read_csv(csv_path)
        pl_input = {"output": pl_df.to_pandas().to_dict(orient="records")}
        r = run_node("polars-describe", [pl_input], {})
        test("polars-describe runs", "output" in r, f"keys: {list(r.keys())}, error: {r.get('error')}")
    except Exception as e:
        test("polars-describe", False, str(e))

# ── Section 7: Datasets Nodes ───────────────────────────────────────────

print("\n" + "="*70)
print("SECTION 7: Datasets Nodes")
print("="*70)

try:
    from datasets import Dataset as HFDataset
    has_datasets = True
except ImportError:
    has_datasets = False
    print("  (datasets not installed, skipping)")

if has_datasets:
    try:
        ds = HFDataset.from_dict({"text": ["hello", "world", "test"], "label": [0, 1, 0]})
        ds_input = {"output": ds.to_pandas().to_dict(orient="records")}
        r = run_node("datasets-select", [ds_input], {"columns": "text"})
        test("datasets-select runs", "output" in r, f"keys: {list(r.keys())}, error: {r.get('error')}")
    except Exception as e:
        test("datasets-select", False, str(e))

    try:
        ds = HFDataset.from_dict({"text": ["hello", "world", "test"], "label": [0, 1, 0]})
        ds_input = {"output": ds.to_pandas().to_dict(orient="records")}
        r = run_node("datasets-shuffle", [ds_input], {"seed": 42})
        test("datasets-shuffle runs", "output" in r, f"keys: {list(r.keys())}, error: {r.get('error')}")
    except Exception as e:
        test("datasets-shuffle", False, str(e))

    try:
        ds = HFDataset.from_dict({"text": ["hello", "world", "test"], "label": [0, 1, 0]})
        ds_input = {"output": ds.to_pandas().to_dict(orient="records")}
        r = run_node("datasets-rename-column", [ds_input], {"original": "text", "new_name": "sentence"})
        test("datasets-rename-column runs", "output" in r, f"keys: {list(r.keys())}, error: {r.get('error')}")
    except Exception as e:
        test("datasets-rename-column", False, str(e))

    try:
        ds = HFDataset.from_dict({"text": ["hello", "world", "test"], "label": [0, 1, 0]})
        ds_input = {"output": ds.to_pandas().to_dict(orient="records")}
        r = run_node("datasets-to-pandas", [ds_input], {})
        test("datasets-to-pandas runs", "output" in r, f"keys: {list(r.keys())}, error: {r.get('error')}")
    except Exception as e:
        test("datasets-to-pandas", False, str(e))

# ── Section 8: Cross-Category Data Flow Pipelines ──────────────────────

print("\n" + "="*70)
print("SECTION 8: Cross-Category Data Flow Pipelines")
print("="*70)

# Pipeline 1: data-reader → Pandas filter → Pandas groupby → Streamlit line chart
print("\n  --- Pipeline: IO → Pandas → Streamlit Chart ---")
try:
    # Step 1: Read data
    r1 = run_node("data-reader", [], {"sourceType": "inline", "inlineJson": sample_json})
    test("Pipeline1 step 1: data-reader", r1.get("rowCount") == 5)

    # Step 2: Filter with Pandas
    r2 = run_node("pandas-filter-rows", [r1], {"field": "age", "operator": ">=", "value": "28"})
    df2 = df_result(r2)
    test("Pipeline1 step 2: pandas filter", len(df2) == 4,
         f"got {len(df2)} rows")

    # Step 3: Groupby
    r3 = run_node("pandas-groupby-agg", [r2], {"groupBy": "city", "aggColumn": "salary", "aggFunc": "mean"})
    df3 = df_result(r3)
    test("Pipeline1 step 3: groupby", len(df3) >= 2,
         f"got {len(df3)} groups, error: {r3.get('error')}")

    # Step 4: Line chart
    r4 = run_node("streamlit-line-chart", [r3], {"xField": "city", "yField": "salary"})
    has_echart = r4.get("echartOption") is not None
    test("Pipeline1 step 4: line chart", has_echart,
         f"keys: {list(r4.keys())}")
    if has_echart:
        opt = r4["echartOption"]
        test("Pipeline1 chart has series", len(opt.get("series", [])) > 0,
             f"series: {len(opt.get('series', []))}")
        test("Pipeline1 chart has xAxis", "xAxis" in opt)
        test("Pipeline1 chart has tooltip", "tooltip" in opt)
except Exception as e:
    test("Pipeline IO→Pandas→Streamlit", False, str(e))
    traceback.print_exc()

# Pipeline 2: Pandas → Streamlit bar chart
print("\n  --- Pipeline: Pandas Read → Transform → Bar Chart ---")
try:
    r1 = run_node("pandas-read-csv", [], {"path": csv_path})
    test("Pipeline2 step 1: read", r1.get("error") is None, f"error: {r1.get('error')}")

    r2 = run_node("pandas-sort-values", [r1], {"sortBy": "salary", "ascending": "false"})
    df2 = df_result(r2)
    test("Pipeline2 step 2: sort", df2["salary"].iloc[0] == 90000,
         f"top salary: {df2['salary'].iloc[0]}")

    r3 = run_node("streamlit-bar-chart", [r2], {"xField": "name", "yField": "salary"})
    has_echart = r3.get("echartOption") is not None
    test("Pipeline2 step 3: bar chart", has_echart,
         f"keys: {list(r3.keys())}")
    if has_echart:
        opt = r3["echartOption"]
        test("Pipeline2 bar chart series non-empty", len(opt.get("series", [])) > 0)
        test("Pipeline2 bar chart has xAxis data", len(opt.get("xAxis", {}).get("data", [])) > 0)
except Exception as e:
    test("Pipeline Pandas→Streamlit", False, str(e))
    traceback.print_exc()

# Pipeline 3: Pandas → Polars → Pandas → Streamlit
print("\n  --- Pipeline: Pandas → Polars → Pandas → Streamlit ---")
if has_polars:
    try:
        r1 = run_node("pandas-read-csv", [], {"path": csv_path})

        # Polars nodes use _df_from_input which reads from output key
        r2 = run_node("polars-sort", [r1], {"by": "salary", "descending": "True"})
        test("Pipeline3 step 2: polars sort", r2.get("error") is None, f"error: {r2.get('error')}")

        r3 = run_node("polars-to-pandas", [r2], {})
        test("Pipeline3 step 3: polars to_pandas", r3.get("error") is None, f"error: {r3.get('error')}")

        r4 = run_node("streamlit-bar-chart", [r3], {"xField": "name", "yField": "salary"})
        has_echart = r4.get("echartOption") is not None
        test("Pipeline3 step 4: bar chart", has_echart,
             f"keys: {list(r4.keys())}")
    except Exception as e:
        test("Pipeline Pandas→Polars→Streamlit", False, str(e))
        traceback.print_exc()

# ── Section 9: Full E2E Sales Analytics Pipeline ────────────────────────

print("\n" + "="*70)
print("SECTION 9: Full E2E Sales Analytics Pipeline")
print("="*70)

try:
    # Create realistic sales data with NAs
    sales_csv = os.path.join(tmpdir, "sales.csv")
    n = 100
    sales_data = pd.DataFrame({
        "date": pd.date_range("2024-01-01", periods=n, freq="D").strftime("%Y-%m-%d"),
        "product": [f"P{i%5}" for i in range(n)],
        "region": [f"R{i%3}" for i in range(n)],
        "units": [10 + (i * 7 % 50) for i in range(n)],
        "price": [100 + (i * 13 % 200) for i in range(n)],
    })
    sales_data.loc[5, "units"] = None
    sales_data.loc[15, "price"] = None
    sales_data.loc[25, "units"] = None
    sales_data.to_csv(sales_csv, index=False)

    # Step 1: Load
    r1 = run_node("pandas-read-csv", [], {"path": sales_csv})
    test("E2E step 1: load", r1.get("rowCount") == 100, f"got {r1.get('rowCount')}")

    # Step 2: Fillna
    r2 = run_node("pandas-fillna", [r1], {"value": "0"})
    df2 = df_result(r2)
    test("E2E step 2: fillna", df2.isna().sum().sum() == 0,
         f"still {df2.isna().sum().sum()} NAs")

    # Step 3: Ensure numeric types and assign revenue
    df2["units"] = pd.to_numeric(df2["units"], errors="coerce").fillna(0)
    df2["price"] = pd.to_numeric(df2["price"], errors="coerce").fillna(0)
    r3 = run_node("pandas-assign", [make_input(df2)], {"assignments": "revenue=units*price"})
    df3 = df_result(r3)
    test("E2E step 3: assign revenue", "revenue" in df3.columns,
         f"columns: {list(df3.columns)}, error: {r3.get('error')}")

    # Step 4: Groupby product
    r4 = run_node("pandas-groupby-agg", [r3], {"groupBy": "product", "aggColumn": "revenue", "aggFunc": "sum"})
    df4 = df_result(r4)
    test("E2E step 4: groupby", len(df4) == 5,
         f"got {len(df4)} products, error: {r4.get('error')}")

    # Step 5: Sort by revenue
    r5 = run_node("pandas-sort-values", [r4], {"sortBy": "revenue", "ascending": "false"})
    df5 = df_result(r5)
    test("E2E step 5: sort", df5["revenue"].iloc[0] >= df5["revenue"].iloc[-1],
         "not sorted descending")

    # Step 6: Bar chart
    r6 = run_node("streamlit-bar-chart", [r5], {"xField": "product", "yField": "revenue"})
    test("E2E step 6: bar chart", r6.get("echartOption") is not None,
         f"keys: {list(r6.keys())}")
    if r6.get("echartOption"):
        opt = r6["echartOption"]
        test("E2E bar chart has series", len(opt.get("series", [])) > 0)
        test("E2E bar chart has xAxis", "xAxis" in opt)

    # Step 7: Metric
    r7 = run_node("streamlit-metric", [r5],
                  {"label": "Total Revenue", "valueField": "revenue", "aggFunc": "sum"})
    test("E2E step 7: metric", r7.get("isMetric") == True,
         f"got {r7.get('isMetric')}")

    # Step 8: Table display
    r8 = run_node("streamlit-table", [r5], {})
    test("E2E step 8: table", "output" in r8, f"keys: {list(r8.keys())}")

    # Step 9: Export
    out_path = os.path.join(tmpdir, "final_report.csv")
    r9 = run_node("pandas-to-csv", [r5], {"path": out_path})
    test("E2E step 9: export", os.path.exists(out_path))

except Exception as e:
    test("E2E Sales Pipeline", False, str(e))
    traceback.print_exc()

# ── Section 10: ECharts Deep Validation ─────────────────────────────────

print("\n" + "="*70)
print("SECTION 10: ECharts Deep Validation")
print("="*70)

def validate_echart(name, option, expected_series_count=None):
    """Thoroughly validate an ECharts option object."""
    if option is None:
        test(f"{name}: option is None", False)
        return
    test(f"{name}: has series", "series" in option)
    if "series" not in option:
        return
    test(f"{name}: series is list", isinstance(option["series"], list))
    if not isinstance(option["series"], list):
        return
    if expected_series_count:
        test(f"{name}: series count", len(option["series"]) == expected_series_count,
             f"expected {expected_series_count}, got {len(option['series'])}")
    for i, s in enumerate(option["series"]):
        test(f"{name}: series[{i}] has type", "type" in s, f"keys: {list(s.keys())}")
        test(f"{name}: series[{i}] has data", "data" in s, f"keys: {list(s.keys())}")
        if "data" in s:
            test(f"{name}: series[{i}] data non-empty", len(s["data"]) > 0,
                 f"length: {len(s['data'])}")
    if "xAxis" in option and isinstance(option["xAxis"], dict):
        if "data" in option["xAxis"]:
            test(f"{name}: xAxis data non-empty", len(option["xAxis"]["data"]) > 0)
    test(f"{name}: has yAxis", "yAxis" in option)
    test(f"{name}: has tooltip", "tooltip" in option)
    if len(option["series"]) > 1:
        test(f"{name}: has legend", "legend" in option)

# Test all chart types with complex grouped data
complex_df = pd.DataFrame({
    "category": ["A", "A", "B", "B", "C", "C"],
    "subcategory": ["X", "Y", "X", "Y", "X", "Y"],
    "value1": [10, 20, 30, 40, 50, 60],
    "value2": [5, 15, 25, 35, 45, 55],
})
complex_input = make_input(complex_df)

print("\n  --- Multi-series charts ---")
try:
    r = run_node("streamlit-line-chart", [complex_input],
                 {"xField": "category", "yField": "value1", "colorField": "subcategory"})
    validate_echart("line-grouped", r.get("echartOption"), expected_series_count=2)
except Exception as e:
    test("line-grouped", False, str(e))

try:
    r = run_node("streamlit-bar-chart", [complex_input],
                 {"xField": "category", "yField": "value1", "colorField": "subcategory"})
    validate_echart("bar-grouped", r.get("echartOption"), expected_series_count=2)
except Exception as e:
    test("bar-grouped", False, str(e))

try:
    r = run_node("streamlit-area-chart", [complex_input],
                 {"xField": "category", "yField": "value1", "colorField": "subcategory"})
    validate_echart("area-grouped", r.get("echartOption"), expected_series_count=2)
except Exception as e:
    test("area-grouped", False, str(e))

try:
    r = run_node("streamlit-scatter-chart", [complex_input],
                 {"xField": "value1", "yField": "value2", "colorField": "subcategory"})
    validate_echart("scatter-grouped", r.get("echartOption"), expected_series_count=2)
except Exception as e:
    test("scatter-grouped", False, str(e))

# ── Section 11: OpenAI Nodes (structure only) ───────────────────────────

print("\n" + "="*70)
print("SECTION 11: OpenAI Nodes (structure check)")
print("="*70)

openai_nodes = [k for k in SCHEMAS if k.startswith("openai-")]
test("OpenAI nodes registered", len(openai_nodes) >= 15, f"got {len(openai_nodes)}")
for node_type in sorted(openai_nodes):
    schema = SCHEMAS[node_type]
    test(f"{node_type} has params", len(schema.params) > 0, f"params: {len(schema.params)}")
    test(f"{node_type} category", schema.category == "openai", f"got {schema.category}")

# ── Section 12: Edge Cases ──────────────────────────────────────────────

print("\n" + "="*70)
print("SECTION 12: Edge Cases")
print("="*70)

# Empty DataFrame
empty_df = pd.DataFrame()
empty_input = make_input(empty_df)

try:
    r = run_node("streamlit-line-chart", [empty_input], {"xField": "x", "yField": "y"})
    test("empty df line chart", r.get("echartOption") is not None,
         f"keys: {list(r.keys())}")
    if r.get("echartOption"):
        test("empty df echart empty series", len(r["echartOption"].get("series", [])) == 0)
except Exception as e:
    test("empty df line chart", False, str(e))

try:
    r = run_node("streamlit-bar-chart", [empty_input], {"xField": "x", "yField": "y"})
    test("empty df bar chart", r.get("echartOption") is not None)
except Exception as e:
    test("empty df bar chart", False, str(e))

try:
    r = run_node("pandas-head", [empty_input], {"n": 5})
    df = df_result(r)
    test("empty df head", len(df) == 0)
except Exception as e:
    test("empty df head", False, str(e))

# Single row DataFrame
single_df = pd.DataFrame({"x": [1], "y": [10]})
single_input = make_input(single_df)

try:
    r = run_node("streamlit-bar-chart", [single_input], {"xField": "x", "yField": "y"})
    test("single row bar chart", r.get("echartOption") is not None)
    if r.get("echartOption"):
        test("single row bar chart series", len(r["echartOption"]["series"]) > 0)
except Exception as e:
    test("single row bar chart", False, str(e))

# No input (orphan node)
try:
    r = run_node("streamlit-line-chart", [], {"xField": "x", "yField": "y"})
    test("no input line chart", r.get("echartOption") is not None,
         f"keys: {list(r.keys())}")
except Exception as e:
    test("no input line chart", False, str(e))

# ── Cleanup ─────────────────────────────────────────────────────────────

try:
    shutil.rmtree(tmpdir)
except:
    pass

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
