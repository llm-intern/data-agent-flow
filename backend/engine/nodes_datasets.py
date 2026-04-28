"""Hugging Face Datasets node executors: 32 dataset operations as registered nodes."""

from __future__ import annotations

import json
from typing import Any

from .schemas import PortSchema, ParamSchema, register_schema
from .node_executors import register_node, _first_input


def _ds_from_input(inp: dict | None):
    try:
        from datasets import Dataset
    except ImportError:
        return None, "datasets package not installed"
    if inp is None:
        return Dataset.from_dict({}), None
    data = inp.get("output", inp)
    if isinstance(data, dict):
        if "features" in data and "data" in data:
            return Dataset.from_dict(data["data"]), None
        return Dataset.from_dict(data), None
    if isinstance(data, list) and data:
        if isinstance(data[0], dict):
            return Dataset.from_list(data), None
    return Dataset.from_dict({}), None


def _ds_result(ds) -> dict:
    try:
        preview = ds.select(range(min(20, len(ds))))
        return {"output": preview.to_dict(), "rowCount": len(ds), "features": {k: str(v) for k, v in ds.features.items()}, "columns": list(ds.features.keys())}
    except Exception as e:
        return {"output": [], "error": f"Failed to serialize dataset: {e}"}


# ── Load ───────────────────────────────────────────────────────────────

@register_node("datasets-load-dataset",
    category="datasets", sub_category="Load",
    label="Load Dataset",
    inputs=[],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Loaded dataset")],
    params=[
        ParamSchema(name="path", type="text", description="Dataset path (e.g. 'imdb', 'squad')"),
        ParamSchema(name="split", type="text", default="train", description="Split name (train/test/validation)"),
        ParamSchema(name="subset", type="text", description="Subset/config name"),
    ],
)
def execute_ds_load_dataset(params: dict, inputs: list[dict]) -> dict:
    try:
        from datasets import load_dataset
    except ImportError:
        return {"output": [], "error": "datasets not installed"}
    path = params.get("path", "")
    if not path:
        return {"output": [], "error": "No dataset path provided"}
    try:
        kwargs: dict[str, Any] = {"split": params.get("split", "train")}
        subset = params.get("subset", "")
        if subset:
            kwargs["name"] = subset
        ds = load_dataset(path, **kwargs)
        return _ds_result(ds)
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("datasets-load-from-disk",
    category="datasets", sub_category="Load",
    label="Load From Disk",
    inputs=[],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Loaded dataset")],
    params=[ParamSchema(name="path", type="text", description="Disk path")],
)
def execute_ds_load_from_disk(params: dict, inputs: list[dict]) -> dict:
    try:
        from datasets import load_from_disk
    except ImportError:
        return {"output": [], "error": "datasets not installed"}
    path = params.get("path", "")
    if not path:
        return {"output": [], "error": "No path provided"}
    try:
        ds = load_from_disk(path)
        return _ds_result(ds)
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("datasets-save-to-disk",
    category="datasets", sub_category="Load",
    label="Save To Disk",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Dataset to save")],
    outputs=[PortSchema(name="result", data_type="text", description="Save result")],
    params=[ParamSchema(name="path", type="text", description="Output disk path")],
)
def execute_ds_save_to_disk(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": "", "error": err}
    path = params.get("path", "")
    if not path:
        return {"output": "", "error": "No path provided"}
    try:
        ds.save_to_disk(path)
        return {"output": f"Saved to {path}"}
    except Exception as e:
        return {"output": "", "error": str(e)}


# ── Convert ────────────────────────────────────────────────────────────

@register_node("datasets-from-pandas",
    category="datasets", sub_category="Convert",
    label="From Pandas",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Pandas DataFrame")],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Dataset")],
    params=[],
)
def execute_ds_from_pandas(params: dict, inputs: list[dict]) -> dict:
    try:
        from datasets import Dataset
        import pandas as pd
    except ImportError:
        return {"output": [], "error": "datasets/pandas not installed"}
    inp = _first_input(inputs)
    data = inp.get("output", inp) if inp else []
    try:
        df = pd.DataFrame(data) if isinstance(data, list) else pd.DataFrame([data])
        ds = Dataset.from_pandas(df)
        return _ds_result(ds)
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("datasets-to-pandas",
    category="datasets", sub_category="Convert",
    label="To Pandas",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Dataset")],
    outputs=[PortSchema(name="data", data_type="dataframe", description="Pandas DataFrame")],
    params=[],
)
def execute_ds_to_pandas(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    try:
        df = ds.to_pandas()
        return {"output": df.to_dict(orient="records"), "preview": df.head(20).to_dict(orient="records"), "rowCount": len(df), "columns": list(df.columns)}
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("datasets-from-dict",
    category="datasets", sub_category="Convert",
    label="From Dict",
    inputs=[],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Dataset")],
    params=[ParamSchema(name="data", type="textarea", description="Data as JSON dict")],
)
def execute_ds_from_dict(params: dict, inputs: list[dict]) -> dict:
    try:
        from datasets import Dataset
    except ImportError:
        return {"output": [], "error": "datasets not installed"}
    data_str = params.get("data", "")
    if not data_str:
        return {"output": [], "error": "No data provided"}
    try:
        data = json.loads(data_str)
        ds = Dataset.from_dict(data)
        return _ds_result(ds)
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("datasets-from-json",
    category="datasets", sub_category="Convert",
    label="From JSON",
    inputs=[],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Dataset")],
    params=[ParamSchema(name="path", type="text", description="JSON file path")],
)
def execute_ds_from_json(params: dict, inputs: list[dict]) -> dict:
    try:
        from datasets import Dataset
    except ImportError:
        return {"output": [], "error": "datasets not installed"}
    path = params.get("path", "")
    if not path:
        return {"output": [], "error": "No path provided"}
    try:
        ds = Dataset.from_json(path)
        return _ds_result(ds)
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("datasets-from-csv",
    category="datasets", sub_category="Convert",
    label="From CSV",
    inputs=[],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Dataset")],
    params=[ParamSchema(name="path", type="text", description="CSV file path")],
)
def execute_ds_from_csv(params: dict, inputs: list[dict]) -> dict:
    try:
        from datasets import Dataset
    except ImportError:
        return {"output": [], "error": "datasets not installed"}
    path = params.get("path", "")
    if not path:
        return {"output": [], "error": "No path provided"}
    try:
        ds = Dataset.from_csv(path)
        return _ds_result(ds)
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("datasets-from-parquet",
    category="datasets", sub_category="Convert",
    label="From Parquet",
    inputs=[],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Dataset")],
    params=[ParamSchema(name="path", type="text", description="Parquet file path")],
)
def execute_ds_from_parquet(params: dict, inputs: list[dict]) -> dict:
    try:
        from datasets import Dataset
    except ImportError:
        return {"output": [], "error": "datasets not installed"}
    path = params.get("path", "")
    if not path:
        return {"output": [], "error": "No path provided"}
    try:
        ds = Dataset.from_parquet(path)
        return _ds_result(ds)
    except Exception as e:
        return {"output": [], "error": str(e)}


# ── Process ────────────────────────────────────────────────────────────

@register_node("datasets-map",
    category="datasets", sub_category="Process",
    label="Map",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Input dataset")],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Mapped dataset")],
    params=[
        ParamSchema(name="function", type="textarea", description="Python function body (e.g. x['text'] = x['text'].upper(); return x)"),
    ],
)
def execute_ds_map(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    func_str = params.get("function", "")
    if not func_str:
        return _ds_result(ds)
    try:
        func_code = compile(func_str, "<map>", "exec")
        def map_fn(x):
            local = {"x": x}
            exec(func_code, {}, local)
            return local.get("x", x)
        ds = ds.map(map_fn)
        return _ds_result(ds)
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("datasets-batch-map",
    category="datasets", sub_category="Process",
    label="Batch Map",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Input dataset")],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Mapped dataset")],
    params=[
        ParamSchema(name="batchSize", type="number", default=1000, description="Batch size"),
        ParamSchema(name="function", type="textarea", description="Python batch function body"),
    ],
)
def execute_ds_batch_map(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    func_str = params.get("function", "")
    batch_size = int(params.get("batchSize", 1000))
    if not func_str:
        return _ds_result(ds)
    try:
        func_code = compile(func_str, "<batch_map>", "exec")
        def batch_fn(batch):
            local = {"batch": batch}
            exec(func_code, {}, local)
            return local.get("batch", batch)
        ds = ds.map(batch_fn, batched=True, batch_size=batch_size)
        return _ds_result(ds)
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("datasets-filter",
    category="datasets", sub_category="Process",
    label="Filter",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Input dataset")],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Filtered dataset")],
    params=[
        ParamSchema(name="function", type="textarea", description="Filter function (e.g. return len(x['text']) > 100)"),
    ],
)
def execute_ds_filter(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    func_str = params.get("function", "")
    if not func_str:
        return _ds_result(ds)
    try:
        func_code = compile(func_str, "<filter>", "exec")
        def filter_fn(x):
            local = {"x": x, "result": False}
            exec(func_code, {}, local)
            return local.get("result", False)
        ds = ds.filter(filter_fn)
        return _ds_result(ds)
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("datasets-select",
    category="datasets", sub_category="Process",
    label="Select",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Input dataset")],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Selected dataset")],
    params=[
        ParamSchema(name="columns", type="text", description="Columns to select (comma-separated)"),
    ],
)
def execute_ds_select(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    cols_str = params.get("columns", "")
    if cols_str:
        cols = [c.strip() for c in cols_str.split(",") if c.strip()]
        ds = ds.select_columns(cols)
    return _ds_result(ds)


@register_node("datasets-shuffle",
    category="datasets", sub_category="Process",
    label="Shuffle",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Input dataset")],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Shuffled dataset")],
    params=[ParamSchema(name="seed", type="number", default=42, description="Random seed")],
)
def execute_ds_shuffle(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    ds = ds.shuffle(seed=int(params.get("seed", 42)))
    return _ds_result(ds)


@register_node("datasets-sort",
    category="datasets", sub_category="Process",
    label="Sort",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Input dataset")],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Sorted dataset")],
    params=[
        ParamSchema(name="column", type="text", description="Column to sort by"),
        ParamSchema(name="reverse", type="select", options=["false", "true"], default="false", description="Sort descending"),
    ],
)
def execute_ds_sort(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    column = params.get("column", "")
    reverse = params.get("reverse", "false") == "true"
    if column:
        ds = ds.sort(column, reverse=reverse)
    return _ds_result(ds)


@register_node("datasets-train-test-split",
    category="datasets", sub_category="Process",
    label="Train Test Split",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Input dataset")],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Train split")],
    params=[
        ParamSchema(name="testSize", type="number", default=0.2, description="Test set fraction"),
        ParamSchema(name="seed", type="number", default=42, description="Random seed"),
    ],
)
def execute_ds_train_test_split(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    test_size = float(params.get("testSize", 0.2))
    seed = int(params.get("seed", 42))
    try:
        split = ds.train_test_split(test_size=test_size, seed=seed)
        return {"output": {"train_size": len(split["train"]), "test_size": len(split["test"])}, "train": _ds_result(split["train"]), "test": _ds_result(split["test"])}
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("datasets-shard",
    category="datasets", sub_category="Process",
    label="Shard",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Input dataset")],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Shard")],
    params=[
        ParamSchema(name="numShards", type="number", default=4, description="Number of shards"),
        ParamSchema(name="index", type="number", default=0, description="Shard index"),
    ],
)
def execute_ds_shard(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    num_shards = int(params.get("numShards", 4))
    index = int(params.get("index", 0))
    ds = ds.shard(num_shards=num_shards, index=index)
    return _ds_result(ds)


# ── Schema ─────────────────────────────────────────────────────────────

@register_node("datasets-rename-column",
    category="datasets", sub_category="Schema",
    label="Rename Column",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Input dataset")],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Renamed dataset")],
    params=[
        ParamSchema(name="original", type="text", description="Original column name"),
        ParamSchema(name="newName", type="text", description="New column name"),
    ],
)
def execute_ds_rename_column(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    original = params.get("original", "")
    new_name = params.get("newName", "")
    if original and new_name:
        ds = ds.rename_column(original, new_name)
    return _ds_result(ds)


@register_node("datasets-rename-columns",
    category="datasets", sub_category="Schema",
    label="Rename Columns",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Input dataset")],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Renamed dataset")],
    params=[ParamSchema(name="mapping", type="textarea", description="Rename mapping (old:new per line)")],
)
def execute_ds_rename_columns(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    mapping_str = params.get("mapping", "")
    if mapping_str:
        mapping = {}
        for line in mapping_str.strip().split("\n"):
            if ":" in line:
                old, new = line.split(":", 1)
                mapping[old.strip()] = new.strip()
        ds = ds.rename_columns(mapping)
    return _ds_result(ds)


@register_node("datasets-remove-columns",
    category="datasets", sub_category="Schema",
    label="Remove Columns",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Input dataset")],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Dataset without columns")],
    params=[ParamSchema(name="columns", type="text", description="Columns to remove (comma-separated)")],
)
def execute_ds_remove_columns(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    cols_str = params.get("columns", "")
    if cols_str:
        cols = [c.strip() for c in cols_str.split(",") if c.strip()]
        ds = ds.remove_columns(cols)
    return _ds_result(ds)


@register_node("datasets-cast",
    category="datasets", sub_category="Schema",
    label="Cast",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Input dataset")],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Cast dataset")],
    params=[ParamSchema(name="features", type="textarea", description="Feature types as JSON")],
)
def execute_ds_cast(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    features_str = params.get("features", "")
    if features_str:
        try:
            from datasets import Features
            features = Features.from_dict(json.loads(features_str))
            ds = ds.cast(features)
        except Exception as e:
            return {"output": [], "error": str(e)}
    return _ds_result(ds)


@register_node("datasets-cast-column",
    category="datasets", sub_category="Schema",
    label="Cast Column",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Input dataset")],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Cast dataset")],
    params=[
        ParamSchema(name="column", type="text", description="Column to cast"),
        ParamSchema(name="feature", type="text", description="Feature type (e.g. Value('float32'))"),
    ],
)
def execute_ds_cast_column(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    column = params.get("column", "")
    feature_str = params.get("feature", "")
    if column and feature_str:
        try:
            from datasets import Value
            feature_map = {"string": Value("string"), "int32": Value("int32"), "float32": Value("float32"), "int64": Value("int64"), "float64": Value("float64")}
            feature = feature_map.get(feature_str, Value(feature_str))
            ds = ds.cast_column(column, feature)
        except Exception as e:
            return {"output": [], "error": str(e)}
    return _ds_result(ds)


@register_node("datasets-flatten",
    category="datasets", sub_category="Schema",
    label="Flatten",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Input dataset")],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Flattened dataset")],
    params=[],
)
def execute_ds_flatten(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    try:
        ds = ds.flatten()
    except Exception:
        pass
    return _ds_result(ds)


# ── Combine ────────────────────────────────────────────────────────────

@register_node("datasets-concatenate-datasets",
    category="datasets", sub_category="Combine",
    label="Concatenate Datasets",
    inputs=[
        PortSchema(name="a", data_type="dataset", description="First dataset"),
        PortSchema(name="b", data_type="dataset", description="Second dataset"),
    ],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Concatenated dataset")],
    params=[],
)
def execute_ds_concatenate_datasets(params: dict, inputs: list[dict]) -> dict:
    if len(inputs) < 2:
        return {"output": [], "error": "Concatenate requires 2 inputs"}
    dss = []
    for inp in inputs:
        ds, err = _ds_from_input(inp)
        if err:
            return {"output": [], "error": err}
        dss.append(ds)
    try:
        from datasets import concatenate_datasets
        result = concatenate_datasets(dss)
        return _ds_result(result)
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("datasets-interleave-datasets",
    category="datasets", sub_category="Combine",
    label="Interleave Datasets",
    inputs=[
        PortSchema(name="a", data_type="dataset", description="First dataset"),
        PortSchema(name="b", data_type="dataset", description="Second dataset"),
    ],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Interleaved dataset")],
    params=[],
)
def execute_ds_interleave_datasets(params: dict, inputs: list[dict]) -> dict:
    if len(inputs) < 2:
        return {"output": [], "error": "Interleave requires 2 inputs"}
    dss = []
    for inp in inputs:
        ds, err = _ds_from_input(inp)
        if err:
            return {"output": [], "error": err}
        dss.append(ds)
    try:
        from datasets import interleave_datasets
        result = interleave_datasets(dss)
        return _ds_result(result)
    except Exception as e:
        return {"output": [], "error": str(e)}


# ── Format ─────────────────────────────────────────────────────────────

@register_node("datasets-with-format",
    category="datasets", sub_category="Format",
    label="With Format",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Input dataset")],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Formatted dataset")],
    params=[
        ParamSchema(name="format", type="select", options=["numpy", "torch", "tf", "pandas", "arrow"], description="Output format"),
    ],
)
def execute_ds_with_format(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    fmt = params.get("format", "numpy")
    ds = ds.with_format(fmt)
    return _ds_result(ds)


@register_node("datasets-set-format",
    category="datasets", sub_category="Format",
    label="Set Format",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Input dataset")],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Formatted dataset")],
    params=[
        ParamSchema(name="format", type="select", options=["numpy", "torch", "tf", "pandas", "arrow"], description="Output format"),
        ParamSchema(name="columns", type="text", description="Columns to format (comma-separated, empty = all)"),
    ],
)
def execute_ds_set_format(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    fmt = params.get("format", "numpy")
    cols_str = params.get("columns", "")
    cols = [c.strip() for c in cols_str.split(",") if c.strip()] if cols_str else None
    ds.set_format(fmt, columns=cols)
    return _ds_result(ds)


@register_node("datasets-reset-format",
    category="datasets", sub_category="Format",
    label="Reset Format",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Input dataset")],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Reset dataset")],
    params=[],
)
def execute_ds_reset_format(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    ds.reset_format()
    return _ds_result(ds)


# ── Modify ─────────────────────────────────────────────────────────────

@register_node("datasets-add-column",
    category="datasets", sub_category="Modify",
    label="Add Column",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Input dataset")],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Dataset with new column")],
    params=[
        ParamSchema(name="name", type="text", description="Column name"),
        ParamSchema(name="values", type="textarea", description="Values (JSON array or comma-separated)"),
    ],
)
def execute_ds_add_column(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    name = params.get("name", "")
    values_str = params.get("values", "")
    if name and values_str:
        try:
            try:
                values = json.loads(values_str)
            except json.JSONDecodeError:
                values = [v.strip() for v in values_str.split(",")]
            if len(values) < len(ds):
                values = values * (len(ds) // len(values) + 1)
            ds = ds.add_column(name, values[:len(ds)])
        except Exception as e:
            return {"output": [], "error": str(e)}
    return _ds_result(ds)


@register_node("datasets-add-item",
    category="datasets", sub_category="Modify",
    label="Add Item",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Input dataset")],
    outputs=[PortSchema(name="dataset", data_type="dataset", description="Dataset with new item")],
    params=[ParamSchema(name="item", type="textarea", description="Item as JSON dict")],
)
def execute_ds_add_item(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": [], "error": err}
    item_str = params.get("item", "")
    if item_str:
        try:
            item = json.loads(item_str)
            ds = ds.add_item(item)
        except Exception as e:
            return {"output": [], "error": str(e)}
    return _ds_result(ds)


# ── Publish ────────────────────────────────────────────────────────────

@register_node("datasets-push-to-hub",
    category="datasets", sub_category="Publish",
    label="Push To Hub",
    inputs=[PortSchema(name="dataset", data_type="dataset", description="Dataset to push")],
    outputs=[PortSchema(name="result", data_type="text", description="Push result")],
    params=[
        ParamSchema(name="repoId", type="text", description="Hub repo ID (e.g. 'username/dataset')"),
        ParamSchema(name="private", type="select", options=["false", "true"], default="false", description="Private repo"),
        ParamSchema(name="token", type="text", description="Hugging Face token"),
    ],
)
def execute_ds_push_to_hub(params: dict, inputs: list[dict]) -> dict:
    ds, err = _ds_from_input(_first_input(inputs))
    if err:
        return {"output": "", "error": err}
    repo_id = params.get("repoId", "")
    if not repo_id:
        return {"output": "", "error": "No repo ID provided"}
    try:
        kwargs: dict[str, Any] = {"repo_id": repo_id, "private": params.get("private", "false") == "true"}
        token = params.get("token", "")
        if token:
            kwargs["token"] = token
        ds.push_to_hub(**kwargs)
        return {"output": f"Pushed to {repo_id}"}
    except Exception as e:
        return {"output": "", "error": str(e)}
