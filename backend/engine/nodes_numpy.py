"""NumPy node executors: common array operations as registered nodes."""

from __future__ import annotations

import json
from typing import Any

import numpy as np
import pandas as pd

from .schemas import PortSchema, ParamSchema, register_schema
from .node_executors import register_node, _first_input, _df_from_input


def _ndarray_from_input(inp: dict | None) -> np.ndarray:
    if inp is None:
        return np.array([])
    data = inp.get("output", inp)
    if isinstance(data, np.ndarray):
        return data
    if isinstance(data, list):
        return np.array(data)
    if isinstance(data, dict):
        if "records" in data:
            return np.array(data["records"])
        return np.array([data])
    return np.array(data)


@register_node("np-array",
    category="numpy",
    label="NP Array",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input data to convert")],
    outputs=[PortSchema(name="array", data_type="ndarray", description="NumPy array")],
    params=[
        ParamSchema(name="dtype", type="select", options=["float64", "int64", "str", "auto"], default="auto", description="Data type"),
        ParamSchema(name="columns", type="text", description="Columns to include (comma-separated, empty = all numeric)"),
    ],
)
def execute_np_array(params: dict, inputs: list[dict]) -> dict:
    """Convert DataFrame data to a NumPy array."""
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    dtype_str = params.get("dtype", "auto")
    cols_str = params.get("columns", "")

    if cols_str:
        cols = [c.strip() for c in cols_str.split(",") if c.strip()]
        available = [c for c in cols if c in df.columns]
        if available:
            df = df[available]

    numeric_df = df.select_dtypes(include=[np.number])
    if numeric_df.empty:
        numeric_df = df

    dtype = None
    if dtype_str != "auto":
        dtype = dtype_str

    arr = numeric_df.to_numpy(dtype=dtype)

    return {
        "output": arr.tolist(),
        "shape": list(arr.shape),
        "dtype": str(arr.dtype),
        "size": int(arr.size),
    }


@register_node("np-reshape",
    category="numpy",
    label="NP Reshape",
    inputs=[PortSchema(name="array", data_type="ndarray", description="Input array")],
    outputs=[PortSchema(name="array", data_type="ndarray", description="Reshaped array")],
    params=[
        ParamSchema(name="shape", type="text", description="New shape (comma-separated, e.g. 3,4 or -1,2)"),
    ],
)
def execute_np_reshape(params: dict, inputs: list[dict]) -> dict:
    """Reshape a NumPy array to new dimensions."""
    inp = _first_input(inputs)
    arr = _ndarray_from_input(inp)
    shape_str = params.get("shape", "")

    if not shape_str:
        return {"output": arr.tolist(), "shape": list(arr.shape), "error": "No shape specified"}

    try:
        new_shape = tuple(int(s.strip()) for s in shape_str.split(",") if s.strip())
        reshaped = arr.reshape(new_shape)
        return {
            "output": reshaped.tolist(),
            "shape": list(reshaped.shape),
            "dtype": str(reshaped.dtype),
            "size": int(reshaped.size),
        }
    except Exception as e:
        return {"output": arr.tolist(), "shape": list(arr.shape), "error": str(e)}


@register_node("np-stats",
    category="numpy",
    label="NP Statistics",
    inputs=[PortSchema(name="array", data_type="ndarray", description="Input array")],
    outputs=[PortSchema(name="stats", data_type="dict", description="Statistics dictionary")],
    params=[
        ParamSchema(name="axis", type="select", options=["none", "0", "1"], default="none", description="Axis for computation"),
    ],
)
def execute_np_stats(params: dict, inputs: list[dict]) -> dict:
    """Compute statistics: mean, std, min, max, median."""
    inp = _first_input(inputs)
    arr = _ndarray_from_input(inp)
    axis_str = params.get("axis", "none")
    axis = None if axis_str == "none" else int(axis_str)

    try:
        stats = {
            "mean": float(np.mean(arr, axis=axis)) if axis is None else np.mean(arr, axis=axis).tolist(),
            "std": float(np.std(arr, axis=axis)) if axis is None else np.std(arr, axis=axis).tolist(),
            "min": float(np.min(arr, axis=axis)) if axis is None else np.min(arr, axis=axis).tolist(),
            "max": float(np.max(arr, axis=axis)) if axis is None else np.max(arr, axis=axis).tolist(),
            "median": float(np.median(arr, axis=axis)) if axis is None else np.median(arr, axis=axis).tolist(),
            "sum": float(np.sum(arr, axis=axis)) if axis is None else np.sum(arr, axis=axis).tolist(),
            "shape": list(arr.shape),
            "size": int(arr.size),
        }
        return {"output": stats, "stats": stats}
    except Exception as e:
        return {"output": {}, "error": str(e)}


@register_node("np-arithmetic",
    category="numpy",
    label="NP Arithmetic",
    inputs=[
        PortSchema(name="a", data_type="ndarray", description="First array"),
        PortSchema(name="b", data_type="ndarray", description="Second array"),
    ],
    outputs=[PortSchema(name="result", data_type="ndarray", description="Result array")],
    params=[
        ParamSchema(name="operation", type="select", options=["add", "subtract", "multiply", "divide", "power"], default="add", description="Arithmetic operation"),
    ],
)
def execute_np_arithmetic(params: dict, inputs: list[dict]) -> dict:
    """Perform element-wise arithmetic on two arrays."""
    if len(inputs) < 2:
        return {"output": [], "error": "NP Arithmetic requires 2 inputs"}

    a = _ndarray_from_input(inputs[0])
    b = _ndarray_from_input(inputs[1])
    operation = params.get("operation", "add")

    ops = {
        "add": np.add,
        "subtract": np.subtract,
        "multiply": np.multiply,
        "divide": np.divide,
        "power": np.power,
    }

    fn = ops.get(operation, np.add)
    try:
        result = fn(a, b)
        return {
            "output": result.tolist(),
            "shape": list(result.shape),
            "dtype": str(result.dtype),
        }
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("np-concat",
    category="numpy",
    label="NP Concat",
    inputs=[
        PortSchema(name="a", data_type="ndarray", description="First array"),
        PortSchema(name="b", data_type="ndarray", description="Second array"),
    ],
    outputs=[PortSchema(name="result", data_type="ndarray", description="Concatenated array")],
    params=[
        ParamSchema(name="axis", type="select", options=["0", "1"], default="0", description="Concatenation axis"),
    ],
)
def execute_np_concat(params: dict, inputs: list[dict]) -> dict:
    """Concatenate two NumPy arrays along an axis."""
    if len(inputs) < 2:
        return {"output": [], "error": "NP Concat requires 2 inputs"}

    a = _ndarray_from_input(inputs[0])
    b = _ndarray_from_input(inputs[1])
    axis = int(params.get("axis", "0"))

    try:
        result = np.concatenate([a, b], axis=axis)
        return {
            "output": result.tolist(),
            "shape": list(result.shape),
            "dtype": str(result.dtype),
        }
    except Exception as e:
        return {"output": [], "error": str(e)}
