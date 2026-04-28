"""Streamlit-style node executors: 30 visualization and widget nodes.

Input widgets generate parameter values. Display/chart nodes consume dataframe
input and produce ECharts-compatible configs or rendered output.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pandas as pd

from .schemas import PortSchema, ParamSchema, register_schema
from .node_executors import register_node, _first_input, _df_from_input


# ── Input Widgets ──────────────────────────────────────────────────────

@register_node("streamlit-file-uploader",
    category="streamlit", sub_category="Input Widgets",
    label="File Uploader",
    inputs=[],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Uploaded file data")],
    params=[
        ParamSchema(name="label", type="text", default="Upload file", description="Upload label"),
        ParamSchema(name="fileType", type="select", options=["csv", "json", "excel", "parquet"], default="csv", description="Expected file type"),
    ],
)
def execute_st_file_uploader(params: dict, inputs: list[dict]) -> dict:
    file_type = params.get("fileType", "csv")
    return {"output": [], "widget": {"type": "file_uploader", "label": params.get("label", "Upload file"), "fileType": file_type}}


@register_node("streamlit-text-input",
    category="streamlit", sub_category="Input Widgets",
    label="Text Input",
    inputs=[],
    outputs=[PortSchema(name="value", data_type="text", description="Input text value")],
    params=[
        ParamSchema(name="label", type="text", default="Enter text", description="Input label"),
        ParamSchema(name="value", type="text", description="Default value"),
        ParamSchema(name="placeholder", type="text", description="Placeholder text"),
    ],
)
def execute_st_text_input(params: dict, inputs: list[dict]) -> dict:
    return {"output": params.get("value", ""), "widget": {"type": "text_input", "label": params.get("label", "Enter text"), "value": params.get("value", "")}}


@register_node("streamlit-text-area",
    category="streamlit", sub_category="Input Widgets",
    label="Text Area",
    inputs=[],
    outputs=[PortSchema(name="value", data_type="text", description="Text area value")],
    params=[
        ParamSchema(name="label", type="text", default="Enter text", description="Area label"),
        ParamSchema(name="value", type="textarea", description="Default value"),
        ParamSchema(name="height", type="number", default=150, description="Height in pixels"),
    ],
)
def execute_st_text_area(params: dict, inputs: list[dict]) -> dict:
    return {"output": params.get("value", ""), "widget": {"type": "text_area", "label": params.get("label", "Enter text"), "value": params.get("value", "")}}


@register_node("streamlit-number-input",
    category="streamlit", sub_category="Input Widgets",
    label="Number Input",
    inputs=[],
    outputs=[PortSchema(name="value", data_type="scalar", description="Numeric value")],
    params=[
        ParamSchema(name="label", type="text", default="Number", description="Input label"),
        ParamSchema(name="value", type="number", default=0, description="Default value"),
        ParamSchema(name="minValue", type="number", description="Minimum value"),
        ParamSchema(name="maxValue", type="number", description="Maximum value"),
        ParamSchema(name="step", type="number", default=1, description="Step size"),
    ],
)
def execute_st_number_input(params: dict, inputs: list[dict]) -> dict:
    return {"output": params.get("value", 0), "widget": {"type": "number_input", "label": params.get("label", "Number"), "value": params.get("value", 0)}}


@register_node("streamlit-selectbox",
    category="streamlit", sub_category="Input Widgets",
    label="Selectbox",
    inputs=[],
    outputs=[PortSchema(name="value", data_type="text", description="Selected value")],
    params=[
        ParamSchema(name="label", type="text", default="Select", description="Select label"),
        ParamSchema(name="options", type="textarea", description="Options (one per line)"),
        ParamSchema(name="index", type="number", default=0, description="Default option index"),
    ],
)
def execute_st_selectbox(params: dict, inputs: list[dict]) -> dict:
    options = [o.strip() for o in params.get("options", "").split("\n") if o.strip()]
    idx = int(params.get("index", 0))
    value = options[idx] if options and idx < len(options) else ""
    return {"output": value, "widget": {"type": "selectbox", "label": params.get("label", "Select"), "options": options, "value": value}}


@register_node("streamlit-multiselect",
    category="streamlit", sub_category="Input Widgets",
    label="Multiselect",
    inputs=[],
    outputs=[PortSchema(name="value", data_type="text", description="Selected values (comma-separated)")],
    params=[
        ParamSchema(name="label", type="text", default="Select multiple", description="Select label"),
        ParamSchema(name="options", type="textarea", description="Options (one per line)"),
        ParamSchema(name="default", type="text", description="Default selections (comma-separated)"),
    ],
)
def execute_st_multiselect(params: dict, inputs: list[dict]) -> dict:
    options = [o.strip() for o in params.get("options", "").split("\n") if o.strip()]
    default = [d.strip() for d in params.get("default", "").split(",") if d.strip()]
    return {"output": ",".join(default), "widget": {"type": "multiselect", "label": params.get("label", "Select multiple"), "options": options, "default": default}}


@register_node("streamlit-slider",
    category="streamlit", sub_category="Input Widgets",
    label="Slider",
    inputs=[],
    outputs=[PortSchema(name="value", data_type="scalar", description="Slider value")],
    params=[
        ParamSchema(name="label", type="text", default="Value", description="Slider label"),
        ParamSchema(name="minValue", type="number", default=0, description="Minimum value"),
        ParamSchema(name="maxValue", type="number", default=100, description="Maximum value"),
        ParamSchema(name="value", type="number", default=50, description="Default value"),
        ParamSchema(name="step", type="number", default=1, description="Step size"),
    ],
)
def execute_st_slider(params: dict, inputs: list[dict]) -> dict:
    return {"output": params.get("value", 50), "widget": {"type": "slider", "label": params.get("label", "Value"), "value": params.get("value", 50)}}


@register_node("streamlit-checkbox",
    category="streamlit", sub_category="Input Widgets",
    label="Checkbox",
    inputs=[],
    outputs=[PortSchema(name="value", data_type="scalar", description="Boolean value")],
    params=[
        ParamSchema(name="label", type="text", default="Enable", description="Checkbox label"),
        ParamSchema(name="value", type="select", options=["false", "true"], default="false", description="Default state"),
    ],
)
def execute_st_checkbox(params: dict, inputs: list[dict]) -> dict:
    value = params.get("value", "false") == "true"
    return {"output": value, "widget": {"type": "checkbox", "label": params.get("label", "Enable"), "value": value}}


@register_node("streamlit-button",
    category="streamlit", sub_category="Input Widgets",
    label="Button",
    inputs=[],
    outputs=[PortSchema(name="clicked", data_type="scalar", description="Button click state")],
    params=[
        ParamSchema(name="label", type="text", default="Click me", description="Button label"),
    ],
)
def execute_st_button(params: dict, inputs: list[dict]) -> dict:
    return {"output": False, "widget": {"type": "button", "label": params.get("label", "Click me")}}


# ── Display ────────────────────────────────────────────────────────────

@register_node("streamlit-write",
    category="streamlit", sub_category="Display",
    label="Write",
    inputs=[PortSchema(name="data", data_type="any", description="Data to display")],
    outputs=[PortSchema(name="data", data_type="any", description="Pass-through data")],
    params=[
        ParamSchema(name="text", type="textarea", description="Text to write (supports markdown)"),
    ],
)
def execute_st_write(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    text = params.get("text", "")
    if inp:
        data = inp.get("output", inp)
        display_text = text or (str(data) if data else "")
        return {"output": data, "display": {"type": "write", "text": display_text, "data": data}, "markdown": display_text}
    return {"output": text, "display": {"type": "write", "text": text}, "markdown": text}


@register_node("streamlit-markdown",
    category="streamlit", sub_category="Display",
    label="Markdown",
    inputs=[PortSchema(name="data", data_type="any", description="Optional data to format")],
    outputs=[PortSchema(name="data", data_type="any", description="Pass-through data")],
    params=[
        ParamSchema(name="body", type="textarea", description="Markdown content"),
    ],
)
def execute_st_markdown(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    body = params.get("body", "")
    data = inp.get("output", inp) if inp else None
    # Use upstream text as markdown content if no body is set
    display_body = body or (str(data) if data else "")
    return {"output": data or body, "display": {"type": "markdown", "body": display_body}, "markdown": display_body}


@register_node("streamlit-code",
    category="streamlit", sub_category="Display",
    label="Code",
    inputs=[PortSchema(name="data", data_type="any", description="Data to display as code")],
    outputs=[PortSchema(name="data", data_type="any", description="Pass-through data")],
    params=[
        ParamSchema(name="code", type="textarea", description="Code to display"),
        ParamSchema(name="language", type="text", default="python", description="Programming language"),
    ],
)
def execute_st_code(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    code = params.get("code", "")
    if inp and not code:
        code = json.dumps(inp.get("output", inp), indent=2, default=str)
    return {"output": code, "display": {"type": "code", "code": code, "language": params.get("language", "python")}}


@register_node("streamlit-json",
    category="streamlit", sub_category="Display",
    label="JSON",
    inputs=[PortSchema(name="data", data_type="any", description="Data to display as JSON")],
    outputs=[PortSchema(name="data", data_type="any", description="Pass-through data")],
    params=[],
)
def execute_st_json(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    data = inp.get("output", inp) if inp else {}
    json_str = json.dumps(data, indent=2, default=str) if not isinstance(data, str) else data
    return {"output": data, "display": {"type": "json", "body": json_str}}


@register_node("streamlit-dataframe",
    category="streamlit", sub_category="Display",
    label="Dataframe",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Pass-through DataFrame")],
    params=[
        ParamSchema(name="maxRows", type="number", default=100, description="Maximum rows to display"),
    ],
)
def execute_st_dataframe(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    max_rows = int(params.get("maxRows", 100))
    df_display = df.head(max_rows)
    return {
        "output": df.to_dict(orient="records"),
        "preview": df_display.to_dict(orient="records"),
        "rowCount": len(df),
        "columns": list(df.columns),
        "isTable": True,
    }


@register_node("streamlit-data-editor",
    category="streamlit", sub_category="Display",
    label="Data Editor",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Edited DataFrame")],
    params=[
        ParamSchema(name="maxRows", type="number", default=100, description="Maximum rows to display"),
    ],
)
def execute_st_data_editor(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    max_rows = int(params.get("maxRows", 100))
    df_display = df.head(max_rows)
    return {
        "output": df.to_dict(orient="records"),
        "preview": df_display.to_dict(orient="records"),
        "rowCount": len(df),
        "columns": list(df.columns),
        "isTable": True,
        "isEditable": True,
    }


@register_node("streamlit-table",
    category="streamlit", sub_category="Display",
    label="Table",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input DataFrame")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Pass-through DataFrame")],
    params=[
        ParamSchema(name="maxRows", type="number", default=50, description="Maximum rows to display"),
    ],
)
def execute_st_table(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    max_rows = int(params.get("maxRows", 50))
    df_display = df.head(max_rows)
    return {
        "output": df.to_dict(orient="records"),
        "preview": df_display.to_dict(orient="records"),
        "rowCount": len(df),
        "columns": list(df.columns),
        "isTable": True,
    }


# ── Charts ─────────────────────────────────────────────────────────────

def _auto_detect_fields(df: pd.DataFrame, x_field: str, y_field: str):
    if not x_field:
        x_field = df.columns[0]
    if not y_field:
        numeric_cols = df.select_dtypes(include="number").columns.tolist()
        y_field = numeric_cols[0] if numeric_cols else (df.columns[1] if len(df.columns) > 1 else "")
    return x_field, y_field


@register_node("streamlit-metric",
    category="streamlit", sub_category="Charts",
    label="Metric",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input data")],
    outputs=[PortSchema(name="chart", data_type="html", description="Metric display")],
    params=[
        ParamSchema(name="label", type="text", description="Metric label"),
        ParamSchema(name="valueField", type="text", description="Field for metric value"),
        ParamSchema(name="aggFunc", type="select", options=["sum", "mean", "count", "min", "max", "last"], default="sum", description="Aggregation"),
        ParamSchema(name="deltaField", type="text", description="Field for delta (optional)"),
    ],
)
def execute_st_metric(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    label = params.get("label", "Metric")
    value_field = params.get("valueField", "")
    agg_func = params.get("aggFunc", "sum")
    delta_field = params.get("deltaField", "")
    if not value_field:
        numeric_cols = df.select_dtypes(include="number").columns.tolist()
        value_field = numeric_cols[0] if numeric_cols else ""
    value = None
    if value_field and value_field in df.columns:
        agg_map = {"sum": df[value_field].sum, "mean": df[value_field].mean, "count": df[value_field].count, "min": df[value_field].min, "max": df[value_field].max}
        fn = agg_map.get(agg_func, df[value_field].sum)
        value = float(fn()) if len(df) > 0 else 0
    delta = None
    if delta_field and delta_field in df.columns and len(df) > 1:
        delta = float(df[delta_field].iloc[-1] - df[delta_field].iloc[0])
    return {"output": {"label": label, "value": value, "delta": delta}, "metric": {"label": label, "value": value, "delta": delta}, "isMetric": True}


@register_node("streamlit-line-chart",
    category="streamlit", sub_category="Charts",
    label="Line Chart",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input data")],
    outputs=[PortSchema(name="chart", data_type="html", description="Line chart config")],
    params=[
        ParamSchema(name="xField", type="text", description="X axis field"),
        ParamSchema(name="yField", type="text", description="Y axis field"),
        ParamSchema(name="colorField", type="text", description="Color/group field"),
        ParamSchema(name="smooth", type="select", options=["true", "false"], default="true", description="Smooth line"),
    ],
)
def execute_st_line_chart(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    if df.empty:
        return {"output": {}, "echartOption": {}}
    x_field, y_field = _auto_detect_fields(df, params.get("xField", ""), params.get("yField", ""))
    color_field = params.get("colorField", "")
    smooth = params.get("smooth", "true") == "true"
    x_data = df[x_field].astype(str).tolist() if x_field in df.columns else []
    option: dict[str, Any] = {"xAxis": {"type": "category", "data": x_data}, "yAxis": {"type": "value"}, "tooltip": {"trigger": "axis"}, "series": []}
    if color_field and color_field in df.columns:
        for name, group in df.groupby(color_field):
            option["series"].append({"type": "line", "name": str(name), "smooth": smooth, "data": group[y_field].tolist() if y_field in group.columns else []})
        option["legend"] = {"data": [str(g) for g in df[color_field].unique()]}
    else:
        option["series"] = [{"type": "line", "smooth": smooth, "data": df[y_field].tolist() if y_field in df.columns else []}]
    return {"output": df.to_dict(orient="records"), "echartOption": option}


@register_node("streamlit-bar-chart",
    category="streamlit", sub_category="Charts",
    label="Bar Chart",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input data")],
    outputs=[PortSchema(name="chart", data_type="html", description="Bar chart config")],
    params=[
        ParamSchema(name="xField", type="text", description="X axis field"),
        ParamSchema(name="yField", type="text", description="Y axis field"),
        ParamSchema(name="colorField", type="text", description="Color/group field"),
        ParamSchema(name="stacked", type="select", options=["false", "true"], default="false", description="Stack bars"),
    ],
)
def execute_st_bar_chart(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    if df.empty:
        return {"output": {}, "echartOption": {}}
    x_field, y_field = _auto_detect_fields(df, params.get("xField", ""), params.get("yField", ""))
    color_field = params.get("colorField", "")
    stacked = params.get("stacked", "false") == "true"
    x_data = df[x_field].astype(str).tolist() if x_field in df.columns else []
    option: dict[str, Any] = {"xAxis": {"type": "category", "data": x_data}, "yAxis": {"type": "value"}, "tooltip": {"trigger": "axis"}, "series": []}
    if color_field and color_field in df.columns:
        for name, group in df.groupby(color_field):
            option["series"].append({"type": "bar", "name": str(name), "stack": "total" if stacked else None, "data": group[y_field].tolist() if y_field in group.columns else []})
        option["legend"] = {"data": [str(g) for g in df[color_field].unique()]}
    else:
        option["series"] = [{"type": "bar", "data": df[y_field].tolist() if y_field in df.columns else []}]
    return {"output": df.to_dict(orient="records"), "echartOption": option}


@register_node("streamlit-area-chart",
    category="streamlit", sub_category="Charts",
    label="Area Chart",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input data")],
    outputs=[PortSchema(name="chart", data_type="html", description="Area chart config")],
    params=[
        ParamSchema(name="xField", type="text", description="X axis field"),
        ParamSchema(name="yField", type="text", description="Y axis field"),
        ParamSchema(name="colorField", type="text", description="Color/group field"),
        ParamSchema(name="stacked", type="select", options=["true", "false"], default="true", description="Stack areas"),
    ],
)
def execute_st_area_chart(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    if df.empty:
        return {"output": {}, "echartOption": {}}
    x_field, y_field = _auto_detect_fields(df, params.get("xField", ""), params.get("yField", ""))
    color_field = params.get("colorField", "")
    stacked = params.get("stacked", "true") == "true"
    x_data = df[x_field].astype(str).tolist() if x_field in df.columns else []
    option: dict[str, Any] = {"xAxis": {"type": "category", "data": x_data}, "yAxis": {"type": "value"}, "tooltip": {"trigger": "axis"}, "series": []}
    if color_field and color_field in df.columns:
        for name, group in df.groupby(color_field):
            option["series"].append({"type": "line", "name": str(name), "areaStyle": {}, "stack": "total" if stacked else None, "data": group[y_field].tolist() if y_field in group.columns else []})
        option["legend"] = {"data": [str(g) for g in df[color_field].unique()]}
    else:
        option["series"] = [{"type": "line", "areaStyle": {}, "stack": "total" if stacked else None, "data": df[y_field].tolist() if y_field in df.columns else []}]
    return {"output": df.to_dict(orient="records"), "echartOption": option}


@register_node("streamlit-scatter-chart",
    category="streamlit", sub_category="Charts",
    label="Scatter Chart",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input data")],
    outputs=[PortSchema(name="chart", data_type="html", description="Scatter chart config")],
    params=[
        ParamSchema(name="xField", type="text", description="X axis field"),
        ParamSchema(name="yField", type="text", description="Y axis field"),
        ParamSchema(name="sizeField", type="text", description="Point size field"),
        ParamSchema(name="colorField", type="text", description="Color/group field"),
    ],
)
def execute_st_scatter_chart(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    if df.empty:
        return {"output": {}, "echartOption": {}}
    x_field, y_field = _auto_detect_fields(df, params.get("xField", ""), params.get("yField", ""))
    size_field = params.get("sizeField", "")
    color_field = params.get("colorField", "")
    option: dict[str, Any] = {"xAxis": {"type": "value"}, "yAxis": {"type": "value"}, "tooltip": {"trigger": "item"}, "series": []}
    if color_field and color_field in df.columns:
        for name, group in df.groupby(color_field):
            scatter_data = [[float(r[x_field]), float(r[y_field])] for _, r in group.iterrows() if x_field in group.columns and y_field in group.columns]
            option["series"].append({"type": "scatter", "name": str(name), "data": scatter_data, "symbolSize": 8})
        option["legend"] = {"data": [str(g) for g in df[color_field].unique()]}
    else:
        scatter_data = [[float(r[x_field]), float(r[y_field])] for _, r in df.iterrows() if x_field in df.columns and y_field in df.columns]
        option["series"] = [{"type": "scatter", "data": scatter_data, "symbolSize": 8}]
    return {"output": df.to_dict(orient="records"), "echartOption": option}


@register_node("streamlit-map",
    category="streamlit", sub_category="Charts",
    label="Map",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input data with lat/lon")],
    outputs=[PortSchema(name="chart", data_type="html", description="Map config")],
    params=[
        ParamSchema(name="latitude", type="text", description="Latitude column name"),
        ParamSchema(name="longitude", type="text", description="Longitude column name"),
        ParamSchema(name="size", type="text", description="Point size column"),
    ],
)
def execute_st_map(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    lat_col = params.get("latitude", "")
    lon_col = params.get("longitude", "")
    size_col = params.get("size", "")
    if not lat_col:
        lat_col = next((c for c in df.columns if "lat" in c.lower()), "")
    if not lon_col:
        lon_col = next((c for c in df.columns if "lon" in c.lower() or "lng" in c.lower()), "")
    scatter_data = []
    if lat_col and lon_col and lat_col in df.columns and lon_col in df.columns:
        for _, r in df.iterrows():
            point = {"value": [float(r[lon_col]), float(r[lat_col])]}
            if size_col and size_col in df.columns:
                point["symbolSize"] = max(4, float(r[size_col]) / 10)
            scatter_data.append(point)
    # Use cartesian scatter instead of geo — geo requires GeoJSON data which may not be loaded
    option: dict[str, Any] = {
        "xAxis": {"type": "value", "name": lon_col or "longitude"},
        "yAxis": {"type": "value", "name": lat_col or "latitude"},
        "tooltip": {"trigger": "item"},
        "series": [{"type": "scatter", "data": scatter_data, "symbolSize": 10}],
    }
    return {"output": df.to_dict(orient="records"), "echartOption": option}


# ── Media ──────────────────────────────────────────────────────────────

@register_node("streamlit-image",
    category="streamlit", sub_category="Media",
    label="Image",
    inputs=[PortSchema(name="data", data_type="image", description="Image data or URL")],
    outputs=[PortSchema(name="data", data_type="image", description="Pass-through image")],
    params=[
        ParamSchema(name="url", type="text", description="Image URL"),
        ParamSchema(name="caption", type="text", description="Image caption"),
    ],
)
def execute_st_image(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    url = params.get("url", "") or (inp.get("output", "") if inp else "")
    return {"output": url, "display": {"type": "image", "url": url, "caption": params.get("caption", "")}}


@register_node("streamlit-audio",
    category="streamlit", sub_category="Media",
    label="Audio",
    inputs=[PortSchema(name="data", data_type="audio", description="Audio data or URL")],
    outputs=[PortSchema(name="data", data_type="audio", description="Pass-through audio")],
    params=[
        ParamSchema(name="url", type="text", description="Audio URL"),
        ParamSchema(name="format", type="select", options=["mp3", "wav", "ogg"], default="mp3", description="Audio format"),
    ],
)
def execute_st_audio(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    url = params.get("url", "") or (inp.get("output", "") if inp else "")
    return {"output": url, "display": {"type": "audio", "url": url, "format": params.get("format", "mp3")}}


@register_node("streamlit-video",
    category="streamlit", sub_category="Media",
    label="Video",
    inputs=[PortSchema(name="data", data_type="any", description="Video data or URL")],
    outputs=[PortSchema(name="data", data_type="any", description="Pass-through data")],
    params=[
        ParamSchema(name="url", type="text", description="Video URL"),
    ],
)
def execute_st_video(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    url = params.get("url", "") or (inp.get("output", "") if inp else "")
    return {"output": url, "display": {"type": "video", "url": url}}


# ── Layout / Action ───────────────────────────────────────────────────

@register_node("streamlit-download-button",
    category="streamlit", sub_category="Layout / Action",
    label="Download Button",
    inputs=[PortSchema(name="data", data_type="any", description="Data to download")],
    outputs=[PortSchema(name="data", data_type="any", description="Pass-through data")],
    params=[
        ParamSchema(name="label", type="text", default="Download", description="Button label"),
        ParamSchema(name="fileName", type="text", default="data.csv", description="Download file name"),
        ParamSchema(name="mimeType", type="select", options=["text/csv", "application/json", "text/plain", "application/octet-stream"], default="text/csv", description="MIME type"),
    ],
)
def execute_st_download_button(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    data = inp.get("output", inp) if inp else ""
    file_name = params.get("fileName", "data.csv")
    mime_type = params.get("mimeType", "text/csv")

    source_path = ""
    if isinstance(data, str):
        match = re.match(r"^Saved to\s+(.+)$", data.strip())
        source_path = match.group(1) if match else data.strip()

    if source_path:
        path = Path(source_path)
        if path.exists() and path.is_file():
            if not file_name or file_name == "data.csv":
                file_name = path.name
            try:
                data = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                data = path.read_text(encoding="utf-8", errors="replace")

    return {
        "output": data,
        "widget": {
            "type": "download_button",
            "label": params.get("label", "Download"),
            "fileName": file_name,
            "mimeType": mime_type,
        },
    }


@register_node("streamlit-columns",
    category="streamlit", sub_category="Layout / Action",
    label="Columns",
    inputs=[PortSchema(name="data", data_type="any", description="Input data")],
    outputs=[PortSchema(name="data", data_type="any", description="Pass-through data")],
    params=[
        ParamSchema(name="spec", type="text", default="1,1", description="Column widths (comma-separated ratios)"),
    ],
)
def execute_st_columns(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    data = inp.get("output", inp) if inp else None
    spec = [float(s.strip()) for s in params.get("spec", "1,1").split(",") if s.strip()]
    return {"output": data, "display": {"type": "columns", "spec": spec}}


@register_node("streamlit-tabs",
    category="streamlit", sub_category="Layout / Action",
    label="Tabs",
    inputs=[PortSchema(name="data", data_type="any", description="Input data")],
    outputs=[PortSchema(name="data", data_type="any", description="Pass-through data")],
    params=[
        ParamSchema(name="labels", type="textarea", description="Tab labels (one per line)"),
    ],
)
def execute_st_tabs(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    data = inp.get("output", inp) if inp else None
    labels = [l.strip() for l in params.get("labels", "Tab 1\nTab 2").split("\n") if l.strip()]
    return {"output": data, "display": {"type": "tabs", "labels": labels}}


@register_node("streamlit-expander",
    category="streamlit", sub_category="Layout / Action",
    label="Expander",
    inputs=[PortSchema(name="data", data_type="any", description="Input data")],
    outputs=[PortSchema(name="data", data_type="any", description="Pass-through data")],
    params=[
        ParamSchema(name="label", type="text", default="Details", description="Expander label"),
        ParamSchema(name="expanded", type="select", options=["false", "true"], default="false", description="Start expanded"),
    ],
)
def execute_st_expander(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    data = inp.get("output", inp) if inp else None
    return {"output": data, "display": {"type": "expander", "label": params.get("label", "Details"), "expanded": params.get("expanded", "false") == "true"}}
