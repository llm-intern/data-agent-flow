"""Pandas node executors: 30 DataFrame operations as registered nodes."""

from __future__ import annotations

import io
import json
from typing import Any

import pandas as pd

from .schemas import PortSchema, ParamSchema, register_schema
from .node_executors import register_node, _first_input, _df_from_input


# ── Input ──────────────────────────────────────────────────────────────

@register_node("pandas-read-csv",
    category="pandas", sub_category="Input",
    label="Read CSV",
    inputs=[],
    outputs=[PortSchema(name="data", data_type="dataframe", description="CSV data as DataFrame")],
    params=[
        ParamSchema(name="path", type="text", description="CSV file path or URL"),
        ParamSchema(name="delimiter", type="text", default=",", description="Column delimiter"),
        ParamSchema(name="encoding", type="text", default="utf-8", description="File encoding"),
        ParamSchema(name="nrows", type="number", description="Max rows to read (empty = all)"),
    ],
)
def execute_pd_read_csv(params: dict, inputs: list[dict]) -> dict:
    path = params.get("path", "")
    if not path:
        return {"output": [], "error": "No file path provided"}
    try:
        kwargs: dict[str, Any] = {"delimiter": params.get("delimiter", ","), "encoding": params.get("encoding", "utf-8")}
        nrows = params.get("nrows")
        if nrows:
            kwargs["nrows"] = int(nrows)
        df = pd.read_csv(path, **kwargs)
        return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("pandas-read-json",
    category="pandas", sub_category="Input",
    label="Read JSON",
    inputs=[],
    outputs=[PortSchema(name="data", data_type="dataframe", description="JSON data as DataFrame")],
    params=[
        ParamSchema(name="path", type="text", description="JSON file path or URL"),
        ParamSchema(name="orient", type="select", options=["records", "columns", "index", "values"], default="records", description="JSON orientation"),
    ],
)
def execute_pd_read_json(params: dict, inputs: list[dict]) -> dict:
    path = params.get("path", "")
    if not path:
        return {"output": [], "error": "No file path provided"}
    try:
        df = pd.read_json(path, orient=params.get("orient", "records"))
        return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("pandas-read-parquet",
    category="pandas", sub_category="Input",
    label="Read Parquet",
    inputs=[],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Parquet data as DataFrame")],
    params=[
        ParamSchema(name="path", type="text", description="Parquet file path"),
        ParamSchema(name="columns", type="text", description="Columns to read (comma-separated, empty = all)"),
    ],
)
def execute_pd_read_parquet(params: dict, inputs: list[dict]) -> dict:
    path = params.get("path", "")
    if not path:
        return {"output": [], "error": "No file path provided"}
    try:
        cols = None
        cols_str = params.get("columns", "")
        if cols_str:
            cols = [c.strip() for c in cols_str.split(",") if c.strip()]
        df = pd.read_parquet(path, columns=cols)
        return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("pandas-read-excel",
    category="pandas", sub_category="Input",
    label="Read Excel",
    inputs=[],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Excel data as DataFrame")],
    params=[
        ParamSchema(name="path", type="text", description="Excel file path"),
        ParamSchema(name="sheetName", type="text", default="", description="Sheet name (empty = first)"),
    ],
)
def execute_pd_read_excel(params: dict, inputs: list[dict]) -> dict:
    path = params.get("path", "")
    if not path:
        return {"output": [], "error": "No file path provided"}
    try:
        sheet = params.get("sheetName", "") or 0
        df = pd.read_excel(path, sheet_name=sheet)
        return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}
    except Exception as e:
        return {"output": [], "error": str(e)}


# ── Column Ops ─────────────────────────────────────────────────────────

@register_node("pandas-select-columns",
    category="pandas", sub_category="Column Ops",
    label="Select Columns",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="DataFrame with selected columns")],
    params=[
        ParamSchema(name="columns", type="text", description="Comma-separated column names"),
    ],
)
def execute_pd_select_columns(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    cols_str = params.get("columns", "")
    if cols_str:
        cols = [c.strip() for c in cols_str.split(",") if c.strip()]
        available = [c for c in cols if c in df.columns]
        if available:
            df = df[available]
    return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}


@register_node("pandas-rename-columns",
    category="pandas", sub_category="Column Ops",
    label="Rename Columns",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="DataFrame with renamed columns")],
    params=[
        ParamSchema(name="mapping", type="textarea", description="Rename mapping (old:new per line)"),
    ],
)
def execute_pd_rename_columns(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    mapping_str = params.get("mapping", "")
    if mapping_str:
        mapping = {}
        for line in mapping_str.strip().split("\n"):
            if ":" in line:
                old, new = line.split(":", 1)
                mapping[old.strip()] = new.strip()
        df = df.rename(columns=mapping)
    return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}


@register_node("pandas-drop-columns",
    category="pandas", sub_category="Column Ops",
    label="Drop Columns",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="DataFrame without dropped columns")],
    params=[
        ParamSchema(name="columns", type="text", description="Comma-separated column names to drop"),
    ],
)
def execute_pd_drop_columns(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    cols_str = params.get("columns", "")
    if cols_str:
        cols = [c.strip() for c in cols_str.split(",") if c.strip()]
        available = [c for c in cols if c in df.columns]
        if available:
            df = df.drop(columns=available)
    return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}


@register_node("pandas-filter-rows",
    category="pandas", sub_category="Column Ops",
    label="Filter Rows",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Filtered DataFrame")],
    params=[
        ParamSchema(name="field", type="text", description="Column to filter on"),
        ParamSchema(name="operator", type="select", options=["==", "!=", ">", "<", ">=", "<=", "contains", "startswith", "endswith"], description="Comparison operator"),
        ParamSchema(name="value", type="text", description="Filter value"),
    ],
)
def execute_pd_filter_rows(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    field = params.get("field", "")
    operator = params.get("operator", "==")
    value = params.get("value", "")
    if field and field in df.columns:
        if operator == "contains":
            df = df[df[field].astype(str).str.contains(str(value))]
        elif operator == "startswith":
            df = df[df[field].astype(str).str.startswith(str(value))]
        elif operator == "endswith":
            df = df[df[field].astype(str).str.endswith(str(value))]
        else:
            try:
                numeric_val = float(value)
                col_vals = pd.to_numeric(df[field], errors="coerce")
                ops = {"==": "__eq__", "!=": "__ne__", ">": "__gt__", "<": "__lt__", ">=": "__ge__", "<=": "__le__"}
                if operator in ops:
                    df = df[getattr(col_vals, ops[operator])(numeric_val)]
            except (ValueError, TypeError):
                ops = {"==": "__eq__", "!=": "__ne__"}
                if operator in ops:
                    df = df[getattr(df[field], ops[operator])(value)]
    return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}


@register_node("pandas-query",
    category="pandas", sub_category="Column Ops",
    label="Query",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Queried DataFrame")],
    params=[
        ParamSchema(name="expr", type="textarea", description="Query expression (e.g. age > 30 & city == 'NYC')"),
    ],
)
def execute_pd_query(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    expr = params.get("expr", "")
    if expr:
        try:
            df = df.query(expr)
        except Exception as e:
            return {"output": [], "error": str(e)}
    return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}


# ── Transform ──────────────────────────────────────────────────────────

@register_node("pandas-assign",
    category="pandas", sub_category="Transform",
    label="Assign",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="DataFrame with new columns")],
    params=[
        ParamSchema(name="assignments", type="textarea", description="New columns (name=expression per line, e.g. total=price*qty)"),
    ],
)
def execute_pd_assign(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    assignments_str = params.get("assignments", "")
    if assignments_str:
        try:
            for line in assignments_str.strip().split("\n"):
                if "=" in line:
                    name, expr = line.split("=", 1)
                    name = name.strip()
                    df[name] = df.eval(expr.strip())
        except Exception as e:
            return {"output": [], "error": str(e)}
    return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}


@register_node("pandas-astype",
    category="pandas", sub_category="Transform",
    label="Astype",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="DataFrame with cast types")],
    params=[
        ParamSchema(name="mapping", type="textarea", description="Type mapping (column:dtype per line, e.g. age:int64)"),
    ],
)
def execute_pd_astype(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    mapping_str = params.get("mapping", "")
    if mapping_str:
        try:
            mapping = {}
            for line in mapping_str.strip().split("\n"):
                if ":" in line:
                    col, dtype = line.split(":", 1)
                    mapping[col.strip()] = dtype.strip()
            df = df.astype(mapping)
        except Exception as e:
            return {"output": [], "error": str(e)}
    return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}


# ── Cleaning ───────────────────────────────────────────────────────────

@register_node("pandas-fillna",
    category="pandas", sub_category="Cleaning",
    label="Fill NA",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="DataFrame with filled NAs")],
    params=[
        ParamSchema(name="value", type="text", description="Fill value (or column:value per line)"),
        ParamSchema(name="method", type="select", options=["none", "ffill", "bfill"], default="none", description="Fill method"),
    ],
)
def execute_pd_fillna(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    value_str = str(params.get("value", ""))
    method = params.get("method", "none")
    try:
        if method != "none":
            df = df.fillna(method=method)
        elif ":" in value_str:
            fill_map = {}
            for line in value_str.strip().split("\n"):
                if ":" in line:
                    col, val = line.split(":", 1)
                    try:
                        fill_map[col.strip()] = float(val.strip())
                    except ValueError:
                        fill_map[col.strip()] = val.strip()
            df = df.fillna(fill_map)
        elif value_str:
            try:
                df = df.fillna(float(value_str))
            except ValueError:
                df = df.fillna(value_str)
    except Exception as e:
        return {"output": [], "error": str(e)}
    return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}


@register_node("pandas-dropna",
    category="pandas", sub_category="Cleaning",
    label="Drop NA",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="DataFrame without NA rows")],
    params=[
        ParamSchema(name="subset", type="text", description="Columns to check (comma-separated, empty = all)"),
        ParamSchema(name="how", type="select", options=["any", "all"], default="any", description="Drop if any or all NA"),
    ],
)
def execute_pd_dropna(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    subset_str = params.get("subset", "")
    how = params.get("how", "any")
    subset = None
    if subset_str:
        cols = [c.strip() for c in subset_str.split(",") if c.strip()]
        subset = [c for c in cols if c in df.columns]
    df = df.dropna(subset=subset or None, how=how)
    return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}


@register_node("pandas-drop-duplicates",
    category="pandas", sub_category="Cleaning",
    label="Drop Duplicates",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="DataFrame without duplicates")],
    params=[
        ParamSchema(name="subset", type="text", description="Columns to check (comma-separated, empty = all)"),
        ParamSchema(name="keep", type="select", options=["first", "last", "false"], default="first", description="Which duplicate to keep"),
    ],
)
def execute_pd_drop_duplicates(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    subset_str = params.get("subset", "")
    keep = params.get("keep", "first")
    if keep == "false":
        keep = False
    subset = None
    if subset_str:
        cols = [c.strip() for c in subset_str.split(",") if c.strip()]
        subset = [c for c in cols if c in df.columns]
    df = df.drop_duplicates(subset=subset or None, keep=keep)
    return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}


@register_node("pandas-sort-values",
    category="pandas", sub_category="Cleaning",
    label="Sort Values",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Sorted DataFrame")],
    params=[
        ParamSchema(name="sortBy", type="text", description="Column(s) to sort by (comma-separated)"),
        ParamSchema(name="ascending", type="select", options=["true", "false"], default="true", description="Sort order"),
    ],
)
def execute_pd_sort_values(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    sort_by = params.get("sortBy", "")
    ascending = params.get("ascending", "true") == "true"
    if sort_by:
        cols = [c.strip() for c in sort_by.split(",") if c.strip()]
        available = [c for c in cols if c in df.columns]
        if available:
            df = df.sort_values(by=available, ascending=ascending)
    return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}


# ── Combine ────────────────────────────────────────────────────────────

@register_node("pandas-merge",
    category="pandas", sub_category="Combine",
    label="Merge",
    inputs=[
        PortSchema(name="left", data_type="dataframe", description="Left DataFrame"),
        PortSchema(name="right", data_type="dataframe", description="Right DataFrame"),
    ],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Merged DataFrame")],
    params=[
        ParamSchema(name="on", type="text", description="Column(s) to merge on (comma-separated)"),
        ParamSchema(name="how", type="select", options=["inner", "left", "right", "outer", "cross"], default="inner", description="Merge type"),
    ],
)
def execute_pd_merge(params: dict, inputs: list[dict]) -> dict:
    if len(inputs) < 2:
        return {"output": [], "error": "Merge requires 2 inputs (left and right)"}
    left_df = _df_from_input(inputs[0])
    right_df = _df_from_input(inputs[1])
    on_cols = params.get("on", "")
    how = params.get("how", "inner")
    try:
        if on_cols:
            cols = [c.strip() for c in on_cols.split(",") if c.strip()]
            if any(c not in left_df.columns or c not in right_df.columns for c in cols):
                left_df = left_df.reset_index(drop=True).copy()
                right_df = right_df.reset_index(drop=True).copy()
                left_df["__example_join_key"] = left_df.index
                right_df["__example_join_key"] = right_df.index
                cols = ["__example_join_key"]
            merged = pd.merge(left_df, right_df, on=cols, how=how)
            if "__example_join_key" in merged.columns:
                merged = merged.drop(columns=["__example_join_key"])
        else:
            merged = pd.merge(left_df, right_df, how=how)
        return {"output": merged.to_dict(orient="records"), "preview": merged.head(20).to_dict(orient="records"), "rowCount": len(merged), "columns": list(merged.columns)}
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("pandas-concat",
    category="pandas", sub_category="Combine",
    label="Concat",
    inputs=[
        PortSchema(name="a", data_type="dataframe", description="First DataFrame"),
        PortSchema(name="b", data_type="dataframe", description="Second DataFrame"),
    ],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Concatenated DataFrame")],
    params=[
        ParamSchema(name="axis", type="select", options=["0", "1"], default="0", description="Concatenation axis (0=rows, 1=columns)"),
        ParamSchema(name="ignoreIndex", type="select", options=["true", "false"], default="true", description="Reset index"),
    ],
)
def execute_pd_concat(params: dict, inputs: list[dict]) -> dict:
    if len(inputs) < 2:
        df = _df_from_input(_first_input(inputs))
        return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}
    dfs = [_df_from_input(inp) for inp in inputs]
    axis = int(params.get("axis", "0"))
    ignore_index = params.get("ignoreIndex", "true") == "true"
    try:
        result = pd.concat(dfs, axis=axis, ignore_index=ignore_index)
        return {"output": result.to_dict(orient="records"), "preview": result.head(20).to_dict(orient="records"), "rowCount": len(result), "columns": list(result.columns)}
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("pandas-groupby-agg",
    category="pandas", sub_category="Combine",
    label="GroupBy Agg",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Aggregated DataFrame")],
    params=[
        ParamSchema(name="groupBy", type="text", description="Column(s) to group by (comma-separated)"),
        ParamSchema(name="aggColumn", type="text", description="Column to aggregate"),
        ParamSchema(name="aggFunc", type="select", options=["sum", "mean", "count", "min", "max", "std", "var", "first", "last", "nunique"], default="mean", description="Aggregation function"),
    ],
)
def execute_pd_groupby_agg(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    group_by = params.get("groupBy", "")
    agg_col = params.get("aggColumn", "")
    agg_func = params.get("aggFunc", "mean")
    if group_by and agg_col:
        group_cols = [c.strip() for c in group_by.split(",") if c.strip()]
        available_groups = [c for c in group_cols if c in df.columns]
        if available_groups and agg_col in df.columns:
            try:
                grouped = df.groupby(available_groups)[agg_col].agg(agg_func).reset_index()
                df = grouped
            except Exception as e:
                return {"output": [], "error": str(e)}
    return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}


@register_node("pandas-pivot-table",
    category="pandas", sub_category="Combine",
    label="Pivot Table",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Pivoted DataFrame")],
    params=[
        ParamSchema(name="index", type="text", description="Column for row index"),
        ParamSchema(name="columns", type="text", description="Column for column headers"),
        ParamSchema(name="values", type="text", description="Column(s) for values (comma-separated)"),
        ParamSchema(name="aggFunc", type="select", options=["mean", "sum", "count", "min", "max"], default="mean", description="Aggregation function"),
    ],
)
def execute_pd_pivot_table(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    index = params.get("index", "")
    columns = params.get("columns", "")
    values_str = params.get("values", "")
    agg_func = params.get("aggFunc", "mean")
    if index and columns:
        values = [v.strip() for v in values_str.split(",") if v.strip()] if values_str else None
        try:
            pivoted = pd.pivot_table(df, index=index, columns=columns, values=values or None, aggfunc=agg_func)
            pivoted = pivoted.reset_index()
            df = pivoted
        except Exception as e:
            return {"output": [], "error": str(e)}
    return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}


@register_node("pandas-melt",
    category="pandas", sub_category="Combine",
    label="Melt",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Melted DataFrame")],
    params=[
        ParamSchema(name="idVars", type="text", description="ID columns (comma-separated)"),
        ParamSchema(name="valueVars", type="text", description="Value columns (comma-separated, empty = all non-ID)"),
    ],
)
def execute_pd_melt(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    id_str = params.get("idVars", "")
    value_str = params.get("valueVars", "")
    id_vars = [c.strip() for c in id_str.split(",") if c.strip()] if id_str else None
    value_vars = [c.strip() for c in value_str.split(",") if c.strip()] if value_str else None
    if id_vars is not None:
        id_vars = [c for c in id_vars if c in df.columns]
    if value_vars is not None:
        value_vars = [c for c in value_vars if c in df.columns]
        if not value_vars:
            value_vars = None
    try:
        melted = pd.melt(df, id_vars=id_vars, value_vars=value_vars)
        df = melted
    except Exception as e:
        return {"output": [], "error": str(e)}
    return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}


@register_node("pandas-explode",
    category="pandas", sub_category="Combine",
    label="Explode",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Exploded DataFrame")],
    params=[
        ParamSchema(name="column", type="text", description="Column with list-like values to explode"),
    ],
)
def execute_pd_explode(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    column = params.get("column", "")
    if column and column in df.columns:
        try:
            df = df.explode(column)
        except Exception as e:
            return {"output": [], "error": str(e)}
    return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}


# ── Inspect ────────────────────────────────────────────────────────────

@register_node("pandas-head",
    category="pandas", sub_category="Inspect",
    label="Head",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="First N rows")],
    params=[
        ParamSchema(name="n", type="number", default=5, description="Number of rows"),
    ],
)
def execute_pd_head(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    n = int(params.get("n", 5))
    df = df.head(n)
    return {"output": df.to_dict(orient="records"), "preview": df.to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}


@register_node("pandas-sample",
    category="pandas", sub_category="Inspect",
    label="Sample",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Sampled DataFrame")],
    params=[
        ParamSchema(name="n", type="number", default=5, description="Number of rows to sample"),
        ParamSchema(name="frac", type="text", default="", description="Fraction of rows (overrides n)"),
        ParamSchema(name="randomState", type="number", description="Random seed"),
    ],
)
def execute_pd_sample(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    frac_str = params.get("frac", "")
    random_state = params.get("randomState")
    try:
        if frac_str:
            df = df.sample(frac=float(frac_str), random_state=random_state or None)
        else:
            n = min(int(params.get("n", 5)), len(df))
            df = df.sample(n=n, random_state=random_state or None)
    except Exception as e:
        return {"output": [], "error": str(e)}
    return {"output": df.to_dict(orient="records"), "preview": df.to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}


@register_node("pandas-describe",
    category="pandas", sub_category="Inspect",
    label="Describe",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="stats", data_type="dataframe", description="Descriptive statistics")],
    params=[
        ParamSchema(name="include", type="select", options=["all", "number", "object"], default="all", description="Column types to include"),
    ],
)
def execute_pd_describe(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    if df.empty and len(df.columns) == 0:
        return {"output": [], "preview": [], "rowCount": 0, "columns": [], "isDescribe": True}
    include = params.get("include", "all")
    try:
        if include == "all":
            desc = df.describe(include="all")
        elif include == "number":
            desc = df.describe(include=[pd.np.number]) if hasattr(pd, "np") else df.describe(include="number")
        else:
            desc = df.describe(include=[object])
    except Exception:
        desc = df.describe()
    return {"output": desc.to_dict(orient="records"), "preview": desc.to_dict(orient="records"), "rowCount": len(desc), "columns": list(desc.columns), "isDescribe": True}


@register_node("pandas-value-counts",
    category="pandas", sub_category="Inspect",
    label="Value Counts",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Value counts")],
    params=[
        ParamSchema(name="column", type="text", description="Column to count values in"),
        ParamSchema(name="normalize", type="select", options=["false", "true"], default="false", description="Return proportions"),
        ParamSchema(name="sort", type="select", options=["true", "false"], default="true", description="Sort by count"),
    ],
)
def execute_pd_value_counts(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    column = params.get("column", "")
    normalize = params.get("normalize", "false") == "true"
    sort = params.get("sort", "true") == "true"
    if column and column in df.columns:
        counts = df[column].value_counts(normalize=normalize, sort=sort).reset_index()
        counts.columns = [column, "proportion" if normalize else "count"]
        df = counts
    return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}


# ── Output ─────────────────────────────────────────────────────────────

@register_node("pandas-to-csv",
    category="pandas", sub_category="Output",
    label="To CSV",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="result", data_type="text", description="CSV string")],
    params=[
        ParamSchema(name="path", type="text", description="Output file path (empty = return string)"),
        ParamSchema(name="index", type="select", options=["false", "true"], default="false", description="Include index"),
        ParamSchema(name="encoding", type="text", default="utf-8", description="File encoding"),
    ],
)
def execute_pd_to_csv(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    path = params.get("path", "")
    index = params.get("index", "false") == "true"
    try:
        csv_str = df.to_csv(index=index)
        if path:
            df.to_csv(path, index=index, encoding=params.get("encoding", "utf-8"))
            return {"output": csv_str, "filePath": path, "savedMessage": f"Saved to {path}", "rowCount": len(df)}
        return {"output": csv_str, "rowCount": len(df)}
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("pandas-to-json",
    category="pandas", sub_category="Output",
    label="To JSON",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="result", data_type="text", description="JSON string")],
    params=[
        ParamSchema(name="path", type="text", description="Output file path (empty = return string)"),
        ParamSchema(name="orient", type="select", options=["records", "columns", "index", "values"], default="records", description="JSON orientation"),
    ],
)
def execute_pd_to_json(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    path = params.get("path", "")
    orient = params.get("orient", "records")
    try:
        if path:
            df.to_json(path, orient=orient)
            return {"output": f"Saved to {path}", "rowCount": len(df)}
        else:
            json_str = df.to_json(orient=orient)
            return {"output": json_str, "rowCount": len(df)}
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("pandas-to-parquet",
    category="pandas", sub_category="Output",
    label="To Parquet",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="result", data_type="text", description="Save result")],
    params=[
        ParamSchema(name="path", type="text", description="Output file path"),
        ParamSchema(name="index", type="select", options=["false", "true"], default="false", description="Include index"),
    ],
)
def execute_pd_to_parquet(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    path = params.get("path", "")
    if not path:
        return {"output": [], "error": "No output path provided"}
    try:
        df.to_parquet(path, index=params.get("index", "false") == "true")
        return {"output": f"Saved to {path}", "rowCount": len(df)}
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("pandas-to-excel",
    category="pandas", sub_category="Output",
    label="To Excel",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="result", data_type="text", description="Save result")],
    params=[
        ParamSchema(name="path", type="text", description="Output file path"),
        ParamSchema(name="sheetName", type="text", default="Sheet1", description="Sheet name"),
        ParamSchema(name="index", type="select", options=["false", "true"], default="false", description="Include index"),
    ],
)
def execute_pd_to_excel(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    path = params.get("path", "")
    if not path:
        return {"output": [], "error": "No output path provided"}
    try:
        df.to_excel(path, sheet_name=params.get("sheetName", "Sheet1"), index=params.get("index", "false") == "true")
        return {"output": f"Saved to {path}", "rowCount": len(df)}
    except Exception as e:
        return {"output": [], "error": str(e)}
