"""Polars node executors: 27 LazyFrame/DataFrame operations as registered nodes."""

from __future__ import annotations

import json
from typing import Any

from .schemas import PortSchema, ParamSchema, register_schema
from .node_executors import register_node, _first_input


def _pl_from_input(inp: dict | None):
    try:
        import polars as pl
    except ImportError:
        return None, "polars package not installed"
    if inp is None:
        return pl.DataFrame(), None
    data = inp.get("output", inp)
    if isinstance(data, list):
        return pl.DataFrame(data), None
    if isinstance(data, dict):
        if "records" in data:
            return pl.DataFrame(data["records"]), None
        return pl.DataFrame([data]), None
    return pl.DataFrame(), None


def _pl_result(df) -> dict:
    try:
        preview = df.head(20).to_dicts()
        return {"output": df.to_dicts(), "preview": preview, "rowCount": df.height, "columns": df.columns}
    except Exception:
        return {"output": [], "error": "Failed to serialize Polars DataFrame"}


# ── Input ──────────────────────────────────────────────────────────────

@register_node("polars-read-csv",
    category="polars", sub_category="Input",
    label="Read CSV",
    inputs=[],
    outputs=[PortSchema(name="data", data_type="polars_df", description="CSV data as Polars DataFrame")],
    params=[
        ParamSchema(name="path", type="text", description="CSV file path"),
        ParamSchema(name="separator", type="text", default=",", description="Column separator"),
        ParamSchema(name="nRows", type="number", description="Max rows to read"),
    ],
)
def execute_pl_read_csv(params: dict, inputs: list[dict]) -> dict:
    try:
        import polars as pl
    except ImportError:
        return {"output": [], "error": "polars not installed"}
    path = params.get("path", "")
    if not path:
        return {"output": [], "error": "No file path provided"}
    try:
        kwargs: dict[str, Any] = {"separator": params.get("separator", ",")}
        n_rows = params.get("nRows")
        if n_rows:
            kwargs["n_rows"] = int(n_rows)
        df = pl.read_csv(path, **kwargs)
        return _pl_result(df)
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("polars-read-json",
    category="polars", sub_category="Input",
    label="Read JSON",
    inputs=[],
    outputs=[PortSchema(name="data", data_type="polars_df", description="JSON data as Polars DataFrame")],
    params=[
        ParamSchema(name="path", type="text", description="JSON file path"),
    ],
)
def execute_pl_read_json(params: dict, inputs: list[dict]) -> dict:
    try:
        import polars as pl
    except ImportError:
        return {"output": [], "error": "polars not installed"}
    path = params.get("path", "")
    if not path:
        return {"output": [], "error": "No file path provided"}
    try:
        df = pl.read_json(path)
        return _pl_result(df)
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("polars-read-parquet",
    category="polars", sub_category="Input",
    label="Read Parquet",
    inputs=[],
    outputs=[PortSchema(name="data", data_type="polars_df", description="Parquet data as Polars DataFrame")],
    params=[
        ParamSchema(name="path", type="text", description="Parquet file path"),
        ParamSchema(name="columns", type="text", description="Columns to read (comma-separated)"),
    ],
)
def execute_pl_read_parquet(params: dict, inputs: list[dict]) -> dict:
    try:
        import polars as pl
    except ImportError:
        return {"output": [], "error": "polars not installed"}
    path = params.get("path", "")
    if not path:
        return {"output": [], "error": "No file path provided"}
    try:
        cols = None
        cols_str = params.get("columns", "")
        if cols_str:
            cols = [c.strip() for c in cols_str.split(",") if c.strip()]
        df = pl.read_parquet(path, columns=cols)
        return _pl_result(df)
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("polars-read-excel",
    category="polars", sub_category="Input",
    label="Read Excel",
    inputs=[],
    outputs=[PortSchema(name="data", data_type="polars_df", description="Excel data as Polars DataFrame")],
    params=[
        ParamSchema(name="path", type="text", description="Excel file path"),
        ParamSchema(name="sheetName", type="text", description="Sheet name"),
    ],
)
def execute_pl_read_excel(params: dict, inputs: list[dict]) -> dict:
    try:
        import polars as pl
    except ImportError:
        return {"output": [], "error": "polars not installed"}
    path = params.get("path", "")
    if not path:
        return {"output": [], "error": "No file path provided"}
    try:
        kwargs: dict[str, Any] = {}
        sheet = params.get("sheetName", "")
        if sheet:
            kwargs["sheet_name"] = sheet
        df = pl.read_excel(path, **kwargs)
        return _pl_result(df)
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("polars-scan-csv",
    category="polars", sub_category="Input",
    label="Scan CSV",
    inputs=[],
    outputs=[PortSchema(name="data", data_type="polars_df", description="LazyFrame from CSV")],
    params=[
        ParamSchema(name="path", type="text", description="CSV file path"),
        ParamSchema(name="separator", type="text", default=",", description="Column separator"),
    ],
)
def execute_pl_scan_csv(params: dict, inputs: list[dict]) -> dict:
    try:
        import polars as pl
    except ImportError:
        return {"output": [], "error": "polars not installed"}
    path = params.get("path", "")
    if not path:
        return {"output": [], "error": "No file path provided"}
    try:
        lf = pl.scan_csv(path, separator=params.get("separator", ","))
        df = lf.collect()
        return _pl_result(df)
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("polars-scan-parquet",
    category="polars", sub_category="Input",
    label="Scan Parquet",
    inputs=[],
    outputs=[PortSchema(name="data", data_type="polars_df", description="LazyFrame from Parquet")],
    params=[
        ParamSchema(name="path", type="text", description="Parquet file path"),
    ],
)
def execute_pl_scan_parquet(params: dict, inputs: list[dict]) -> dict:
    try:
        import polars as pl
    except ImportError:
        return {"output": [], "error": "polars not installed"}
    path = params.get("path", "")
    if not path:
        return {"output": [], "error": "No file path provided"}
    try:
        lf = pl.scan_parquet(path)
        df = lf.collect()
        return _pl_result(df)
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("polars-scan-ndjson",
    category="polars", sub_category="Input",
    label="Scan NDJSON",
    inputs=[],
    outputs=[PortSchema(name="data", data_type="polars_df", description="LazyFrame from NDJSON")],
    params=[
        ParamSchema(name="path", type="text", description="NDJSON file path"),
    ],
)
def execute_pl_scan_ndjson(params: dict, inputs: list[dict]) -> dict:
    try:
        import polars as pl
    except ImportError:
        return {"output": [], "error": "polars not installed"}
    path = params.get("path", "")
    if not path:
        return {"output": [], "error": "No file path provided"}
    try:
        lf = pl.scan_ndjson(path)
        df = lf.collect()
        return _pl_result(df)
    except Exception as e:
        return {"output": [], "error": str(e)}


# ── Column Ops ─────────────────────────────────────────────────────────

@register_node("polars-select-columns",
    category="polars", sub_category="Column Ops",
    label="Select Columns",
    inputs=[PortSchema(name="data", data_type="polars_df", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="polars_df", description="Selected columns")],
    params=[ParamSchema(name="columns", type="text", description="Comma-separated column names")],
)
def execute_pl_select_columns(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    cols_str = params.get("columns", "")
    if cols_str:
        cols = [c.strip() for c in cols_str.split(",") if c.strip()]
        available = [c for c in cols if c in df.columns]
        if available:
            df = df.select(available)
    return _pl_result(df)


@register_node("polars-rename-columns",
    category="polars", sub_category="Column Ops",
    label="Rename Columns",
    inputs=[PortSchema(name="data", data_type="polars_df", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="polars_df", description="Renamed DataFrame")],
    params=[ParamSchema(name="mapping", type="textarea", description="Rename mapping (old:new per line)")],
)
def execute_pl_rename_columns(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    mapping_str = params.get("mapping", "")
    if mapping_str:
        mapping = {}
        for line in mapping_str.strip().split("\n"):
            if ":" in line:
                old, new = line.split(":", 1)
                mapping[old.strip()] = new.strip()
        df = df.rename(mapping)
    return _pl_result(df)


@register_node("polars-drop-columns",
    category="polars", sub_category="Column Ops",
    label="Drop Columns",
    inputs=[PortSchema(name="data", data_type="polars_df", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="polars_df", description="DataFrame without columns")],
    params=[ParamSchema(name="columns", type="text", description="Comma-separated column names to drop")],
)
def execute_pl_drop_columns(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    cols_str = params.get("columns", "")
    if cols_str:
        cols = [c.strip() for c in cols_str.split(",") if c.strip()]
        available = [c for c in cols if c in df.columns]
        if available:
            df = df.drop(available)
    return _pl_result(df)


@register_node("polars-filter-rows",
    category="polars", sub_category="Column Ops",
    label="Filter Rows",
    inputs=[PortSchema(name="data", data_type="polars_df", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="polars_df", description="Filtered DataFrame")],
    params=[
        ParamSchema(name="expression", type="textarea", description="Filter expression (e.g. pl.col('age') > 30)"),
    ],
)
def execute_pl_filter_rows(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    expr_str = params.get("expression", "")
    if expr_str:
        try:
            import polars as pl
            local_ns = {"pl": pl}
            expr = eval(expr_str, {"__builtins__": {}}, local_ns)
            df = df.filter(expr)
        except Exception as e:
            return {"output": [], "error": str(e)}
    return _pl_result(df)


@register_node("polars-with-columns",
    category="polars", sub_category="Column Ops",
    label="With Columns",
    inputs=[PortSchema(name="data", data_type="polars_df", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="polars_df", description="DataFrame with new columns")],
    params=[
        ParamSchema(name="expressions", type="textarea", description="Column expressions (name=expr per line, e.g. total=pl.col('price')*pl.col('qty'))"),
    ],
)
def execute_pl_with_columns(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    expr_str = params.get("expressions", "")
    if expr_str:
        try:
            import polars as pl
            exprs = []
            for line in expr_str.strip().split("\n"):
                if "=" in line:
                    name, expr = line.split("=", 1)
                    name = name.strip()
                    parsed = eval(expr.strip(), {"__builtins__": {}}, {"pl": pl})
                    exprs.append(parsed.alias(name))
            df = df.with_columns(exprs)
        except Exception as e:
            return {"output": [], "error": str(e)}
    return _pl_result(df)


@register_node("polars-cast",
    category="polars", sub_category="Column Ops",
    label="Cast",
    inputs=[PortSchema(name="data", data_type="polars_df", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="polars_df", description="DataFrame with cast types")],
    params=[ParamSchema(name="mapping", type="textarea", description="Type mapping (column:dtype per line, e.g. age:Int64)")],
)
def execute_pl_cast(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    mapping_str = params.get("mapping", "")
    if mapping_str:
        try:
            import polars as pl
            dtype_map = {"Int64": pl.Int64, "Float64": pl.Float64, "Utf8": pl.Utf8, "Boolean": pl.Boolean, "Int32": pl.Int32, "Float32": pl.Float32}
            for line in mapping_str.strip().split("\n"):
                if ":" in line:
                    col, dtype = line.split(":", 1)
                    col, dtype = col.strip(), dtype.strip()
                    if col in df.columns and dtype in dtype_map:
                        df = df.with_columns(pl.col(col).cast(dtype_map[dtype]))
        except Exception as e:
            return {"output": [], "error": str(e)}
    return _pl_result(df)


# ── Cleaning ───────────────────────────────────────────────────────────

@register_node("polars-fill-null",
    category="polars", sub_category="Cleaning",
    label="Fill Null",
    inputs=[PortSchema(name="data", data_type="polars_df", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="polars_df", description="DataFrame with filled nulls")],
    params=[
        ParamSchema(name="value", type="text", description="Fill value"),
        ParamSchema(name="strategy", type="select", options=["none", "forward", "backward"], default="none", description="Fill strategy"),
    ],
)
def execute_pl_fill_null(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    strategy = params.get("strategy", "none")
    value_str = params.get("value", "")
    try:
        if strategy != "none":
            df = df.fill_null(strategy=strategy)
        elif value_str:
            try:
                df = df.fill_null(float(value_str))
            except ValueError:
                df = df.fill_null(value_str)
    except Exception as e:
        return {"output": [], "error": str(e)}
    return _pl_result(df)


@register_node("polars-drop-nulls",
    category="polars", sub_category="Cleaning",
    label="Drop Nulls",
    inputs=[PortSchema(name="data", data_type="polars_df", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="polars_df", description="DataFrame without nulls")],
    params=[ParamSchema(name="subset", type="text", description="Columns to check (comma-separated)")],
)
def execute_pl_drop_nulls(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    subset_str = params.get("subset", "")
    subset = [c.strip() for c in subset_str.split(",") if c.strip()] if subset_str else None
    if subset:
        subset = [c for c in subset if c in df.columns] or None
    df = df.drop_nulls(subset)
    return _pl_result(df)


@register_node("polars-unique",
    category="polars", sub_category="Cleaning",
    label="Unique",
    inputs=[PortSchema(name="data", data_type="polars_df", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="polars_df", description="DataFrame with unique rows")],
    params=[
        ParamSchema(name="subset", type="text", description="Columns to check (comma-separated)"),
        ParamSchema(name="keep", type="select", options=["first", "last", "none"], default="first", description="Which duplicate to keep"),
    ],
)
def execute_pl_unique(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    subset_str = params.get("subset", "")
    subset = [c.strip() for c in subset_str.split(",") if c.strip()] if subset_str else None
    if subset:
        subset = [c for c in subset if c in df.columns] or None
    keep = params.get("keep", "first")
    if keep == "none":
        keep = None
    df = df.unique(subset=subset, keep=keep)
    return _pl_result(df)


@register_node("polars-sort",
    category="polars", sub_category="Cleaning",
    label="Sort",
    inputs=[PortSchema(name="data", data_type="polars_df", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="polars_df", description="Sorted DataFrame")],
    params=[
        ParamSchema(name="by", type="text", description="Column(s) to sort by (comma-separated)"),
        ParamSchema(name="descending", type="select", options=["false", "true"], default="false", description="Sort descending"),
    ],
)
def execute_pl_sort(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    by_str = params.get("by", "")
    descending = params.get("descending", "false") == "true"
    if by_str:
        cols = [c.strip() for c in by_str.split(",") if c.strip()]
        df = df.sort(cols, descending=descending)
    return _pl_result(df)


# ── Combine ────────────────────────────────────────────────────────────

@register_node("polars-join",
    category="polars", sub_category="Combine",
    label="Join",
    inputs=[
        PortSchema(name="left", data_type="polars_df", description="Left DataFrame"),
        PortSchema(name="right", data_type="polars_df", description="Right DataFrame"),
    ],
    outputs=[PortSchema(name="data", data_type="polars_df", description="Joined DataFrame")],
    params=[
        ParamSchema(name="on", type="text", description="Column(s) to join on (comma-separated)"),
        ParamSchema(name="how", type="select", options=["inner", "left", "right", "outer", "cross"], default="inner", description="Join type"),
    ],
)
def execute_pl_join(params: dict, inputs: list[dict]) -> dict:
    if len(inputs) < 2:
        return {"output": [], "error": "Join requires 2 inputs"}
    left, err1 = _pl_from_input(inputs[0])
    right, err2 = _pl_from_input(inputs[1])
    if err1 or err2:
        return {"output": [], "error": err1 or err2}
    on_str = params.get("on", "")
    how = params.get("how", "inner")
    try:
        if on_str:
            on = [c.strip() for c in on_str.split(",") if c.strip()]
            missing_join_keys = any(c not in left.columns or c not in right.columns for c in on)
            if missing_join_keys:
                left = left.with_row_index("__example_join_key")
                right = right.with_row_index("__example_join_key")
                on = ["__example_join_key"]
            result = left.join(right, on=on, how=how)
            if "__example_join_key" in result.columns:
                result = result.drop("__example_join_key")
        else:
            result = left.join(right, how="cross")
        return _pl_result(result)
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("polars-concat",
    category="polars", sub_category="Combine",
    label="Concat",
    inputs=[
        PortSchema(name="a", data_type="polars_df", description="First DataFrame"),
        PortSchema(name="b", data_type="polars_df", description="Second DataFrame"),
    ],
    outputs=[PortSchema(name="data", data_type="polars_df", description="Concatenated DataFrame")],
    params=[
        ParamSchema(name="how", type="select", options=["vertical", "horizontal", "diagonal"], default="vertical", description="Concatenation strategy"),
    ],
)
def execute_pl_concat(params: dict, inputs: list[dict]) -> dict:
    if len(inputs) < 2:
        return {"output": [], "error": "Concat requires 2 inputs"}
    dfs = []
    for inp in inputs:
        df, err = _pl_from_input(inp)
        if err:
            return {"output": [], "error": err}
        dfs.append(df)
    how = params.get("how", "vertical")
    try:
        import polars as pl
        result = pl.concat(dfs, how=how)
        return _pl_result(result)
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("polars-group-by-agg",
    category="polars", sub_category="Combine",
    label="Group By Agg",
    inputs=[PortSchema(name="data", data_type="polars_df", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="polars_df", description="Aggregated DataFrame")],
    params=[
        ParamSchema(name="groupBy", type="text", description="Column(s) to group by (comma-separated)"),
        ParamSchema(name="aggColumn", type="text", description="Column to aggregate"),
        ParamSchema(name="aggFunc", type="select", options=["sum", "mean", "count", "min", "max", "first", "last", "n_unique"], default="mean", description="Aggregation function"),
    ],
)
def execute_pl_group_by_agg(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    group_by = params.get("groupBy", "")
    agg_col = params.get("aggColumn", "")
    agg_func = params.get("aggFunc", "mean")
    if group_by and agg_col:
        try:
            import polars as pl
            group_cols = [c.strip() for c in group_by.split(",") if c.strip()]
            col = pl.col(agg_col)
            agg_map = {"sum": col.sum(), "mean": col.mean(), "count": col.count(), "min": col.min(), "max": col.max(), "first": col.first(), "last": col.last(), "n_unique": col.n_unique()}
            expr = agg_map.get(agg_func, col.mean())
            result = df.group_by(group_cols).agg(expr.alias(agg_col))
            return _pl_result(result)
        except Exception as e:
            return {"output": [], "error": str(e)}
    return _pl_result(df)


@register_node("polars-pivot",
    category="polars", sub_category="Combine",
    label="Pivot",
    inputs=[PortSchema(name="data", data_type="polars_df", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="polars_df", description="Pivoted DataFrame")],
    params=[
        ParamSchema(name="on", type="text", description="Column for new headers"),
        ParamSchema(name="index", type="text", description="Column for row index"),
        ParamSchema(name="values", type="text", description="Value column(s)"),
        ParamSchema(name="aggregateFunction", type="select", options=["sum", "mean", "count", "min", "max", "first"], default="sum", description="Aggregation"),
    ],
)
def execute_pl_pivot(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    on = params.get("on", "")
    index = params.get("index", "")
    values_str = params.get("values", "")
    if on and index:
        try:
            values = [v.strip() for v in values_str.split(",") if v.strip()] if values_str else None
            result = df.pivot(on=on, index=index, values=values)
            return _pl_result(result)
        except Exception as e:
            return {"output": [], "error": str(e)}
    return _pl_result(df)


@register_node("polars-melt",
    category="polars", sub_category="Combine",
    label="Melt",
    inputs=[PortSchema(name="data", data_type="polars_df", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="polars_df", description="Melted DataFrame")],
    params=[
        ParamSchema(name="idVars", type="text", description="ID columns (comma-separated)"),
        ParamSchema(name="valueVars", type="text", description="Value columns (comma-separated)"),
    ],
)
def execute_pl_melt(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    id_str = params.get("idVars", "")
    value_str = params.get("valueVars", "")
    id_vars = [c.strip() for c in id_str.split(",") if c.strip()] if id_str else None
    value_vars = [c.strip() for c in value_str.split(",") if c.strip()] if value_str else None
    try:
        result = df.melt(id_vars=id_vars, value_vars=value_vars)
        return _pl_result(result)
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("polars-explode",
    category="polars", sub_category="Combine",
    label="Explode",
    inputs=[PortSchema(name="data", data_type="polars_df", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="polars_df", description="Exploded DataFrame")],
    params=[ParamSchema(name="columns", type="text", description="Column(s) to explode (comma-separated)")],
)
def execute_pl_explode(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    cols_str = params.get("columns", "")
    if cols_str:
        cols = [c.strip() for c in cols_str.split(",") if c.strip()]
        try:
            result = df.explode(cols)
            return _pl_result(result)
        except Exception as e:
            return {"output": [], "error": str(e)}
    return _pl_result(df)


# ── Inspect ────────────────────────────────────────────────────────────

@register_node("polars-collect",
    category="polars", sub_category="Inspect",
    label="Collect",
    inputs=[PortSchema(name="data", data_type="polars_df", description="LazyFrame to collect")],
    outputs=[PortSchema(name="data", data_type="polars_df", description="Collected DataFrame")],
    params=[],
)
def execute_pl_collect(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    return _pl_result(df)


@register_node("polars-head",
    category="polars", sub_category="Inspect",
    label="Head",
    inputs=[PortSchema(name="data", data_type="polars_df", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="polars_df", description="First N rows")],
    params=[ParamSchema(name="n", type="number", default=5, description="Number of rows")],
)
def execute_pl_head(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    n = int(params.get("n", 5))
    return _pl_result(df.head(n))


@register_node("polars-sample",
    category="polars", sub_category="Inspect",
    label="Sample",
    inputs=[PortSchema(name="data", data_type="polars_df", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="polars_df", description="Sampled DataFrame")],
    params=[
        ParamSchema(name="n", type="number", default=5, description="Number of rows"),
        ParamSchema(name="seed", type="number", description="Random seed"),
    ],
)
def execute_pl_sample(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    n = int(params.get("n", 5))
    seed = params.get("seed")
    try:
        result = df.sample(n=n, seed=seed)
        return _pl_result(result)
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("polars-describe",
    category="polars", sub_category="Inspect",
    label="Describe",
    inputs=[PortSchema(name="data", data_type="polars_df", description="Input DataFrame")],
    outputs=[PortSchema(name="stats", data_type="polars_df", description="Descriptive statistics")],
    params=[],
)
def execute_pl_describe(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    try:
        desc = df.describe()
        return _pl_result(desc)
    except Exception as e:
        return {"output": [], "error": str(e)}


# ── Convert / Output ───────────────────────────────────────────────────

@register_node("polars-to-pandas",
    category="polars", sub_category="Convert / Output",
    label="To Pandas",
    inputs=[PortSchema(name="data", data_type="polars_df", description="Polars DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Pandas DataFrame")],
    params=[],
)
def execute_pl_to_pandas(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    try:
        pdf = df.to_pandas()
        return {"output": pdf.to_dict(orient="records"), "preview": pdf.head(20).to_dict(orient="records"), "rowCount": len(pdf), "columns": list(pdf.columns)}
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("polars-to-arrow",
    category="polars", sub_category="Convert / Output",
    label="To Arrow",
    inputs=[PortSchema(name="data", data_type="polars_df", description="Polars DataFrame")],
    outputs=[PortSchema(name="data", data_type="any", description="Arrow table info")],
    params=[],
)
def execute_pl_to_arrow(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    try:
        tbl = df.to_arrow()
        return {"output": {"num_rows": tbl.num_rows, "num_columns": tbl.num_columns, "column_names": tbl.column_names}, "rowCount": tbl.num_rows}
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("polars-to-csv",
    category="polars", sub_category="Convert / Output",
    label="To CSV",
    inputs=[PortSchema(name="data", data_type="polars_df", description="Polars DataFrame")],
    outputs=[PortSchema(name="result", data_type="text", description="CSV string")],
    params=[ParamSchema(name="path", type="text", description="Output file path (empty = return string)")],
)
def execute_pl_to_csv(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": "", "error": err}
    path = params.get("path", "")
    try:
        csv_str = df.write_csv()
        if path:
            df.write_csv(path)
            return {"output": csv_str, "filePath": path, "savedMessage": f"Saved to {path}"}
        return {"output": csv_str}
    except Exception as e:
        return {"output": "", "error": str(e)}


@register_node("polars-to-parquet",
    category="polars", sub_category="Convert / Output",
    label="To Parquet",
    inputs=[PortSchema(name="data", data_type="polars_df", description="Polars DataFrame")],
    outputs=[PortSchema(name="result", data_type="text", description="Save result")],
    params=[ParamSchema(name="path", type="text", description="Output file path")],
)
def execute_pl_to_parquet(params: dict, inputs: list[dict]) -> dict:
    df, err = _pl_from_input(_first_input(inputs))
    if err:
        return {"output": "", "error": err}
    path = params.get("path", "")
    if not path:
        return {"output": "", "error": "No output path provided"}
    try:
        df.write_parquet(path)
        return {"output": f"Saved to {path}"}
    except Exception as e:
        return {"output": "", "error": str(e)}
