"""Node execution engine: each node type maps to a Python function.

To add a new node type:
1. Add a function decorated with @register_node in this file (or a new module)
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

from .schemas import (
    PortSchema,
    ParamSchema,
    NodeIOSchema,
    register_schema,
)

# ── Registry ──────────────────────────────────────────────────────────

_NODE_REGISTRY: dict[str, callable] = {}

def register_node(
    node_type: str,
    category: str = "io",
    sub_category: str = "",
    label: str = "",
    inputs: list[PortSchema] | None = None,
    outputs: list[PortSchema] | None = None,
    params: list[ParamSchema] | None = None,
):
    """Decorator to register a node executor with its I/O schema."""
    def decorator(fn):
        _NODE_REGISTRY[node_type] = fn
        register_schema(NodeIOSchema(
            node_type=node_type,
            category=category,
            sub_category=sub_category,
            label=label or (fn.__doc__.strip().split('\n')[0] if fn.__doc__ else node_type),
            inputs=inputs or [],
            outputs=outputs or [],
            params=params or [],
        ))
        return fn
    return decorator

def get_executor(node_type: str) -> callable | None:
    return _NODE_REGISTRY.get(node_type)

def normalize_node_params(data: dict) -> dict:
    """Merge UI paramValues into executor params and tolerate older example keys."""
    params = copy.deepcopy(data) if isinstance(data, dict) else {}
    param_values = params.pop("paramValues", None)
    if isinstance(param_values, dict):
        params.update(param_values)

    aliases = {
        "filepath": "path",
        "file_path": "path",
        "output_path": "path",
        "test_size": "testSize",
        "new_name": "newName",
        "repo_id": "repoId",
        "filename": "fileName",
        "file_name": "fileName",
        "mime_type": "mimeType",
        "sheet_name": "sheetName",
        "n_rows": "nRows",
        "batch_size": "batchSize",
        "num_shards": "numShards",
        "id_vars": "idVars",
        "value_vars": "valueVars",
        "group_by": "groupBy",
        "agg_column": "aggColumn",
        "agg_func": "aggFunc",
        "sort_by": "sortBy",
        "random_state": "randomState",
        "mapper": "mapping",
        "x": "xField",
        "y": "yField",
        "value_key": "valueField",
    }
    for old_key, new_key in aliases.items():
        if old_key in params and new_key not in params:
            params[new_key] = params[old_key]
    if "format" not in params and "type" in params and params.get("type") != data.get("type"):
        params["format"] = params["type"]

    return params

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

@register_node("data-reader",
    category="io",
    label="Data Reader",
    inputs=[],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Loaded data")],
    params=[
        ParamSchema(name="sourceType", type="select", options=["inline", "csv", "json", "excel"], description="Source type"),
        ParamSchema(name="path", type="text", description="File path"),
        ParamSchema(name="inlineJson", type="textarea", description="Inline JSON data"),
    ],
)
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


@register_node("json-viewer",
    category="io",
    label="JSON Viewer",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Data to view")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Pass-through data")],
)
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


@register_node("data-viz",
    category="io",
    label="Chart",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Data to visualize")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Pass-through data")],
    params=[
        ParamSchema(name="chartType", type="select", options=["Bar", "Line", "Pie", "Scatter"], description="Chart type"),
        ParamSchema(name="xField", type="text", description="X axis field"),
        ParamSchema(name="yField", type="text", description="Y axis field"),
        ParamSchema(name="colorField", type="text", description="Color/group field"),
    ],
)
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


@register_node("schema-extractor",
    category="io",
    label="Schema",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Data to extract schema from")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Pass-through data")],
)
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


@register_node("data-transform",
    category="io",
    label="Transform",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Data to transform")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Transformed data")],
    params=[
        ParamSchema(name="operations", type="textarea", description="List of operations"),
    ],
)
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


@register_node("sub-flow",
    category="io",
    label="Sub-flow",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input data")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Output data")],
)
def execute_sub_flow(params: dict, inputs: list[dict]) -> dict:
    """Execute a sub-pipeline defined by nested nodes and edges.

    The params contain 'subNodes' and 'subEdges' which define the inner graph.
    We topologically sort and execute them sequentially, with support for
    nested sub-flows (recursive execution).
    """
    sub_nodes = params.get("subNodes", [])
    sub_edges = params.get("subEdges", [])

    if not sub_nodes:
        inp = _first_input(inputs)
        return inp if inp else {"output": []}

    # Normalize sub-nodes: handle both {id, data: {type, ...}} and {id, type, position, data} formats
    normalized_nodes = []
    for n in sub_nodes:
        node_data = n.get("data", {})
        # If the node has a proper structure with type in data, use it
        if node_data.get("type"):
            normalized_nodes.append(n)
        else:
            # Legacy format: type might be at top level
            normalized_nodes.append({
                "id": n.get("id", f"sub-{id(n)}"),
                "data": {
                    "type": n.get("type", ""),
                    "title": node_data.get("title", n.get("type", "")),
                    **node_data,
                },
            })

    sub_nodes = normalized_nodes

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

    # Execute in order with hierarchical support
    results: dict[str, dict] = {}
    # Feed external inputs to entry nodes (nodes with no incoming sub-edges)
    entry_node_ids = set()
    for n in sub_nodes:
        nid = n["id"]
        has_incoming = any(e.get("target") == nid for e in sub_edges)
        if not has_incoming:
            entry_node_ids.add(nid)

    for nid in entry_node_ids:
        if inputs:
            results[nid] = inputs[0] if len(inputs) == 1 else {"output": [i.get("output", {}) for i in inputs]}

    for nid in order:
        node = node_map[nid]
        node_type = node.get("data", {}).get("type", "")
        node_params = normalize_node_params(node.get("data", {}))
        # Collect inputs from upstream results
        upstream = []
        for edge in sub_edges:
            if edge.get("target") == nid and edge.get("source") in results:
                upstream.append(results[edge["source"]])

        # Recursive sub-flow support: if this inner node is also a sub-flow,
        # it will be handled by its own executor which recursively processes
        # its own subNodes/subEdges
        executor = get_executor(node_type)
        if executor:
            try:
                results[nid] = executor(node_params, upstream)
            except Exception as e:
                results[nid] = {"output": [], "error": str(e)}
        else:
            results[nid] = upstream[0] if upstream else {"output": []}

    # Find exit nodes (nodes with no outgoing edges) and return their output
    exit_nodes = []
    for n in sub_nodes:
        nid = n["id"]
        has_outgoing = any(e.get("source") == nid for e in sub_edges)
        if not has_outgoing:
            exit_nodes.append(nid)

    # Return the output of the last exit node, or last node in topological order
    if exit_nodes:
        last_id = exit_nodes[-1]
    else:
        last_id = order[-1] if order else None

    result = results.get(last_id, {"output": []})

    # Add execution summary
    result["_subFlowSummary"] = {
        "nodeCount": len(sub_nodes),
        "edgeCount": len(sub_edges),
        "executedNodes": len(results),
        "entryNodes": list(entry_node_ids),
        "exitNodes": exit_nodes,
    }

    return result


@register_node("compile-export",
    category="io",
    label="Compile",
    inputs=[],
    outputs=[PortSchema(name="script", data_type="text", description="Generated Python script")],
)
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


# ── Custom Python Node ─────────────────────────────────────────────────

@register_node(
    node_type="custom-python",
    category="io",
    sub_category="Transform",
    label="Custom Python",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Output DataFrame")],
    params=[
        ParamSchema(name="code", type="textarea", description="Python code to execute"),
    ],
)
def custom_python_node(params: dict, inputs: list[dict]) -> dict:
    """Execute custom Python code."""
    import pandas as pd
    code = params.get("code", "")
    if not code:
        df = inputs[0]["output"] if inputs else pd.DataFrame()
        return {"output": df}

    # Get input dataframe
    df = inputs[0]["output"] if inputs else pd.DataFrame()
    local_vars = {"df": df, "pd": pd}
    try:
        exec(code, {"pd": pd, "__builtins__": __builtins__}, local_vars)
        result = local_vars.get("df", df)
        return {"output": result}
    except Exception as e:
        return {"output": df, "error": str(e)}
