"""Node execution engine: each node type maps to a Python function.

To add a new node type:
1. Add a function decorated with @register_node in this file
2. The function receives (params: dict, inputs: list[dict]) and returns dict
3. The frontend will call POST /api/execute with the node's config

Convention:
- params: the node's own configuration (from the right panel)
- inputs: list of upstream node outputs (one dict per connected upstream node)
- return: a dict with at least { "output": ... } for downstream consumption
"""

from __future__ import annotations
import json
import io
import os
import copy
from typing import Any

import pandas as pd

# ── Registry ──────────────────────────────────────────────────────────

_NODE_REGISTRY: dict[str, callable] = {}

def register_node(node_type: str):
    """Decorator to register a node executor."""
    def decorator(fn):
        _NODE_REGISTRY[node_type] = fn
        return fn
    return decorator

def get_executor(node_type: str) -> callable | None:
    return _NODE_REGISTRY.get(node_type)

def list_nodes() -> list[dict]:
    """Return metadata for all registered nodes (for frontend discovery)."""
    result = []
    for ntype, fn in _NODE_REGISTRY.items():
        result.append({
            "type": ntype,
            "name": fn.__doc__.strip().split('\n')[0] if fn.__doc__ else ntype,
            "description": fn.__doc__.strip() if fn.__doc__ else "",
        })
    return result

# ── Helper ────────────────────────────────────────────────────────────

def _first_input(inputs: list[dict]) -> dict | None:
    return inputs[0] if inputs else None

def _df_from_input(inp: dict | None) -> pd.DataFrame:
    if inp is None:
        return pd.DataFrame()
    data = inp.get("output", inp)
    if isinstance(data, pd.DataFrame):
        return data
    if isinstance(data, list):
        return pd.DataFrame(data)
    if isinstance(data, dict):
        if "records" in data:
            return pd.DataFrame(data["records"])
        return pd.DataFrame([data])
    return pd.DataFrame()

# ── Node Implementations ──────────────────────────────────────────────

@register_node("data-reader")
def execute_data_reader(params: dict, inputs: list[dict]) -> dict:
    """Read data from JSON/CSV/Excel file or inline JSON text."""
    source_type = params.get("sourceType", "json")
    path = params.get("path", "")
    inline = params.get("inlineJson", "")

    if source_type == "inline":
        records = json.loads(inline) if inline.strip() else []
        if isinstance(records, dict):
            records = [records]
        df = pd.DataFrame(records)
    elif source_type == "csv" and path:
        df = pd.read_csv(path)
    elif source_type == "json" and path:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            df = pd.DataFrame(data)
        elif isinstance(data, dict):
            df = pd.DataFrame([data])
        else:
            df = pd.DataFrame()
    elif source_type == "excel" and path:
        df = pd.read_excel(path)
    else:
        df = pd.DataFrame()

    return {
        "output": df.to_dict(orient="records"),
        "preview": df.head(20).to_dict(orient="records"),
        "rowCount": len(df),
        "columns": list(df.columns),
    }


@register_node("json-viewer")
def execute_json_viewer(params: dict, inputs: list[dict]) -> dict:
    """View data as a JSON tree / table."""
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    data = df.to_dict(orient="records")
    return {
        "output": data,
        "json": json.dumps(data, indent=2, ensure_ascii=False, default=str),
        "rowCount": len(df),
        "columns": list(df.columns),
    }


@register_node("data-viz")
def execute_data_viz(params: dict, inputs: list[dict]) -> dict:
    """Visualize data with ECharts-compatible chart config."""
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    chart_type = params.get("chartType", "Bar")
    x_field = params.get("xField", "")
    y_field = params.get("yField", "")
    color_field = params.get("colorField", "")

    if df.empty or not x_field or not y_field:
        return {"output": {}, "echartOption": {}}

    # Build ECharts option
    if chart_type in ("Bar", "Line"):
        x_data = df[x_field].astype(str).tolist()
        y_data = df[y_field].tolist() if y_field in df.columns else []
        option = {
            "xAxis": {"type": "category", "data": x_data},
            "yAxis": {"type": "value"},
            "series": [{"type": chart_type.lower(), "data": y_data}],
            "tooltip": {"trigger": "axis"},
        }
        if color_field and color_field in df.columns:
            groups = df.groupby(color_field)
            option["series"] = []
            for name, group in groups:
                option["series"].append({
                    "type": chart_type.lower(),
                    "name": str(name),
                    "data": group[y_field].tolist(),
                })
            option["legend"] = {"data": [str(g) for g in df[color_field].unique()]}
    elif chart_type == "Pie":
        data_pairs = list(zip(df[x_field].astype(str), df[y_field].tolist()))
        option = {
            "series": [{
                "type": "pie",
                "radius": "60%",
                "data": [{"name": n, "value": v} for n, v in data_pairs],
            }],
            "tooltip": {"trigger": "item"},
        }
    elif chart_type == "Scatter":
        x_data = df[x_field].tolist()
        y_data = df[y_field].tolist()
        option = {
            "xAxis": {"type": "value"},
            "yAxis": {"type": "value"},
            "series": [{"type": "scatter", "data": list(zip(x_data, y_data))}],
            "tooltip": {"trigger": "item"},
        }
    else:
        option = {}

    return {
        "output": df.to_dict(orient="records"),
        "echartOption": option,
    }


@register_node("schema-extractor")
def execute_schema_extractor(params: dict, inputs: list[dict]) -> dict:
    """Extract schema (column names, types, sample values) from data."""
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    schema = []
    for col in df.columns:
        dtype = str(df[col].dtype)
        sample = df[col].dropna().head(3).tolist()
        null_count = int(df[col].isnull().sum())
        unique_count = int(df[col].nunique())
        schema.append({
            "name": col,
            "dtype": dtype,
            "sample": sample,
            "nullCount": null_count,
            "uniqueCount": unique_count,
        })
    return {
        "output": df.to_dict(orient="records"),
        "schema": schema,
        "rowCount": len(df),
        "columnCount": len(df.columns),
    }


@register_node("data-transform")
def execute_data_transform(params: dict, inputs: list[dict]) -> dict:
    """Transform data: drop/rename columns, filter rows, modify values."""
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    operations = params.get("operations", [])

    for op in operations:
        op_type = op.get("type")
        if op_type == "drop_column":
            cols = op.get("columns", [])
            df = df.drop(columns=[c for c in cols if c in df.columns], errors="ignore")
        elif op_type == "rename_column":
            mapping = op.get("mapping", {})
            df = df.rename(columns=mapping)
        elif op_type == "filter":
            field = op.get("field", "")
            operator = op.get("operator", "==")
            value = op.get("value", "")
            if field and field in df.columns:
                if operator == "contains":
                    df = df[df[field].astype(str).str.contains(str(value))]
                else:
                    # Try numeric comparison first, fall back to string
                    try:
                        numeric_val = float(value)
                        col_vals = pd.to_numeric(df[field], errors="coerce")
                        if operator == "==":
                            df = df[col_vals == numeric_val]
                        elif operator == "!=":
                            df = df[col_vals != numeric_val]
                        elif operator == ">":
                            df = df[col_vals > numeric_val]
                        elif operator == "<":
                            df = df[col_vals < numeric_val]
                        elif operator == ">=":
                            df = df[col_vals >= numeric_val]
                        elif operator == "<=":
                            df = df[col_vals <= numeric_val]
                    except (ValueError, TypeError):
                        if operator == "==":
                            df = df[df[field] == value]
                        elif operator == "!=":
                            df = df[df[field] != value]
                        elif operator == ">":
                            df = df[df[field] > value]
                        elif operator == "<":
                            df = df[df[field] < value]
                        elif operator == ">=":
                            df = df[df[field] >= value]
                        elif operator == "<=":
                            df = df[df[field] <= value]
        elif op_type == "modify_value":
            field = op.get("field", "")
            expr = op.get("expression", "")
            if field and field in df.columns and expr:
                try:
                    df[field] = df[field].apply(lambda x: eval(expr, {"x": x, "__builtins__": {}}))
                except Exception:
                    pass
        elif op_type == "fill_na":
            field = op.get("field", "")
            fill_value = op.get("value", "")
            if field and field in df.columns:
                df[field] = df[field].fillna(fill_value)
        elif op_type == "cast_type":
            field = op.get("field", "")
            target_type = op.get("targetType", "str")
            if field and field in df.columns:
                try:
                    if target_type == "int":
                        df[field] = df[field].astype(int)
                    elif target_type == "float":
                        df[field] = df[field].astype(float)
                    elif target_type == "str":
                        df[field] = df[field].astype(str)
                except Exception:
                    pass

    return {
        "output": df.to_dict(orient="records"),
        "preview": df.head(20).to_dict(orient="records"),
        "rowCount": len(df),
        "columns": list(df.columns),
    }


@register_node("sub-flow")
def execute_sub_flow(params: dict, inputs: list[dict]) -> dict:
    """Execute a sub-pipeline defined by nested nodes and edges.

    The params contain 'subNodes' and 'subEdges' which define the inner graph.
    We topologically sort and execute them sequentially.
    """
    sub_nodes = params.get("subNodes", [])
    sub_edges = params.get("subEdges", [])

    if not sub_nodes:
        inp = _first_input(inputs)
        return inp if inp else {"output": []}

    # Build adjacency
    node_map = {n["id"]: n for n in sub_nodes}
    in_degree = {n["id"]: 0 for n in sub_nodes}
    children = {n["id"]: [] for n in sub_nodes}
    for edge in sub_edges:
        src, tgt = edge.get("source"), edge.get("target")
        if src in in_degree and tgt in in_degree:
            in_degree[tgt] += 1
            children[src].append(tgt)

    # Topological sort (Kahn's algorithm)
    queue = [nid for nid, deg in in_degree.items() if deg == 0]
    order = []
    while queue:
        nid = queue.pop(0)
        order.append(nid)
        for child in children[nid]:
            in_degree[child] -= 1
            if in_degree[child] == 0:
                queue.append(child)

    # Execute in order
    results: dict[str, dict] = {}
    # Feed external inputs to entry nodes (nodes with no incoming sub-edges)
    entry_nodes = [n["id"] for n in sub_nodes if in_degree.get(n["id"], 0) == 0]
    for nid in entry_nodes:
        if inputs:
            results[nid] = inputs[0] if len(inputs) == 1 else {"output": [i.get("output", {}) for i in inputs]}

    for nid in order:
        node = node_map[nid]
        node_type = node.get("data", {}).get("type", "")
        node_params = node.get("data", {})
        # Collect inputs from upstream results
        upstream = []
        for edge in sub_edges:
            if edge.get("target") == nid and edge.get("source") in results:
                upstream.append(results[edge["source"]])
        executor = get_executor(node_type)
        if executor:
            try:
                results[nid] = executor(node_params, upstream)
            except Exception as e:
                results[nid] = {"output": [], "error": str(e)}
        else:
            results[nid] = upstream[0] if upstream else {"output": []}

    # Return the output of the last node in topological order
    last_id = order[-1] if order else None
    return results.get(last_id, {"output": []})


@register_node("compile-export")
def execute_compile_export(params: dict, inputs: list[dict]) -> dict:
    """Compile the entire flow into a standalone Python script.

    This does NOT execute the flow — it generates a .py script that
    reproduces the same data pipeline without the UI.
    """
    nodes = params.get("nodes", [])
    edges = params.get("edges", [])

    lines = [
        '"""Auto-generated Data Agent Flow script."""',
        "import json",
        "import pandas as pd",
        "",
        "",
    ]

    # Topological sort
    node_map = {n["id"]: n for n in nodes}
    in_degree = {n["id"]: 0 for n in nodes}
    children = {n["id"]: [] for n in nodes}
    for edge in edges:
        src, tgt = edge.get("source"), edge.get("target")
        if src in in_degree and tgt in in_degree:
            in_degree[tgt] += 1
            children[src].append(tgt)

    queue = [nid for nid, deg in in_degree.items() if deg == 0]
    order = []
    while queue:
        nid = queue.pop(0)
        order.append(nid)
        for child in children[nid]:
            in_degree[child] -= 1
            if in_degree[child] == 0:
                queue.append(child)

    var_map: dict[str, str] = {}

    for nid in order:
        node = node_map[nid]
        data = node.get("data", {})
        ntype = data.get("type", "")
        safe_name = data.get("title", nid).replace(" ", "_").lower()
        var_name = f"df_{safe_name}"
        var_map[nid] = var_name

        # Find upstream variable
        upstream_vars = []
        for edge in edges:
            if edge.get("target") == nid and edge.get("source") in var_map:
                upstream_vars.append(var_map[edge["source"]])
        upstream_arg = upstream_vars[0] if upstream_vars else "None"

        if ntype == "data-reader":
            source_type = data.get("sourceType", "json")
            path = data.get("path", "")
            inline = data.get("inlineJson", "[]")
            if source_type == "inline":
                lines.append(f"# Read inline JSON data")
                lines.append(f"{var_name} = pd.DataFrame({inline})")
            elif source_type == "csv":
                lines.append(f"# Read CSV file")
                lines.append(f'{var_name} = pd.read_csv("{path}")')
            elif source_type == "json":
                lines.append(f"# Read JSON file")
                lines.append(f'with open("{path}", "r", encoding="utf-8") as _f:')
                lines.append(f"    _data = json.load(_f)")
                lines.append(f"{var_name} = pd.DataFrame(_data if isinstance(_data, list) else [_data])")
            elif source_type == "excel":
                lines.append(f"# Read Excel file")
                lines.append(f'{var_name} = pd.read_excel("{path}")')
            else:
                lines.append(f"{var_name} = pd.DataFrame()")
        elif ntype == "data-transform":
            ops = data.get("operations", [])
            lines.append(f"# Transform: {data.get('title', nid)}")
            lines.append(f"{var_name} = {upstream_arg}.copy()")
            for op in ops:
                op_type = op.get("type")
                if op_type == "drop_column":
                    cols = op.get("columns", [])
                    lines.append(f'{var_name}.drop(columns={cols}, inplace=True, errors="ignore")')
                elif op_type == "rename_column":
                    mapping = op.get("mapping", {})
                    lines.append(f"{var_name}.rename(columns={mapping}, inplace=True)")
                elif op_type == "filter":
                    field = op.get("field", "")
                    operator = op.get("operator", "==")
                    value = op.get("value", "")
                    # Try numeric comparison
                    try:
                        float(value)
                        lines.append(f'{var_name} = {var_name}[{var_name}["{field}"].astype(float) {operator} {value}]')
                    except (ValueError, TypeError):
                        lines.append(f'{var_name} = {var_name}[{var_name}["{field}"] {operator} {repr(value)}]')
                elif op_type == "modify_value":
                    field = op.get("field", "")
                    expr = op.get("expression", "")
                    lines.append(f'{var_name}["{field}"] = {var_name}["{field}"].apply(lambda x: {expr})')
                elif op_type == "fill_na":
                    field = op.get("field", "")
                    fill_val = op.get("value", "")
                    lines.append(f'{var_name}["{field}"] = {var_name}["{field}"].fillna({repr(fill_val)})')
                elif op_type == "cast_type":
                    field = op.get("field", "")
                    target = op.get("targetType", "str")
                    lines.append(f'{var_name}["{field}"] = {var_name}["{field}"].astype({target})')
        elif ntype == "json-viewer":
            lines.append(f"# View JSON: {data.get('title', nid)}")
            lines.append(f"{var_name} = {upstream_arg}")
            lines.append(f"print({var_name}.to_json(orient='records', indent=2, force_ascii=False))")
        elif ntype == "schema-extractor":
            lines.append(f"# Schema: {data.get('title', nid)}")
            lines.append(f"{var_name} = {upstream_arg}")
            lines.append(f"print({var_name}.dtypes)")
            lines.append(f"print({var_name}.describe())")
        elif ntype == "data-viz":
            lines.append(f"# Viz: {data.get('title', nid)}")
            lines.append(f"{var_name} = {upstream_arg}")
            lines.append(f"# Chart type: {data.get('chartType', 'Bar')}")
            lines.append(f"print({var_name}.to_string())")
        else:
            lines.append(f"# {ntype}: pass-through")
            lines.append(f"{var_name} = {upstream_arg}")

        lines.append("")

    # Final output
    if order:
        last_var = var_map[order[-1]]
        lines.append("")
        lines.append("# Final output")
        lines.append(f"print({last_var}.to_json(orient='records', indent=2, force_ascii=False))")

    script = "\n".join(lines)
    return {"output": script, "script": script, "filename": "data_agent_flow.py"}
