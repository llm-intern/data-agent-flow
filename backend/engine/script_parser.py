"""
Script Parser - Python AST parsing for script-to-flow conversion.

Parses Python source code into structured ParsedBlock objects that can
be converted to FlowIR nodes by script_to_flow.
"""
from __future__ import annotations

import ast
import textwrap
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ParsedBlock:
    """A single parsed code block from a Python script."""
    kind: str  # read_csv, filter_rows, groupby_agg, merge, to_csv, function_def, custom_python, etc.
    source: str  # original source code
    lineno: int  # line number in the original source
    params: Dict[str, Any] = field(default_factory=dict)
    # Variable tracking
    target_var: Optional[str] = None  # variable being assigned to
    source_var: Optional[str] = None  # variable being operated on
    # For function defs
    func_name: Optional[str] = None
    func_body_blocks: Optional[List["ParsedBlock"]] = None
    func_params: Optional[List[str]] = None


class ScriptParser:
    """Parse Python source code into ParsedBlock objects using AST."""

    @staticmethod
    def parse(source: str) -> List[ParsedBlock]:
        """Parse a Python script into a list of ParsedBlocks."""
        tree = ast.parse(source)
        lines = source.splitlines()
        blocks: List[ParsedBlock] = []
        var_types: Dict[str, str] = {}  # track variable -> last assigned kind

        for node in ast.iter_child_nodes(tree):
            if isinstance(node, ast.Import) or isinstance(node, ast.ImportFrom):
                continue  # skip import statements

            block = ScriptParser._parse_node(node, lines, var_types)
            if block is not None:
                blocks.append(block)
                if block.target_var:
                    var_types[block.target_var] = block.kind

        return blocks

    @staticmethod
    def _parse_node(
        node: ast.AST, lines: List[str], var_types: Dict[str, str]
    ) -> Optional[ParsedBlock]:
        """Parse a single AST node into a ParsedBlock."""
        if isinstance(node, ast.Assign):
            return ScriptParser._parse_assign(node, lines, var_types)
        elif isinstance(node, ast.Expr):
            return ScriptParser._parse_expr(node, lines, var_types)
        elif isinstance(node, ast.FunctionDef):
            return ScriptParser._parse_function_def(node, lines, var_types)
        else:
            # Unsupported top-level statement
            source = ScriptParser._get_source(node, lines)
            return ParsedBlock(
                kind="custom_python",
                source=source,
                lineno=getattr(node, "lineno", 0),
            )

    @staticmethod
    def _parse_assign(
        node: ast.Assign, lines: List[str], var_types: Dict[str, str]
    ) -> Optional[ParsedBlock]:
        """Parse an assignment statement."""
        target = node.targets[0]
        target_var = ScriptParser._get_name(target)
        value = node.value
        source = ScriptParser._get_source(node, lines)
        lineno = node.lineno

        # pd.read_csv / pd.read_json / pd.read_excel
        block = ScriptParser._parse_read_call(value, target_var, source, lineno)
        if block:
            return block

        # df[...] = ... (column assignment - unsupported)
        if isinstance(target, ast.Subscript):
            return ParsedBlock(
                kind="custom_python",
                source=source,
                lineno=lineno,
                target_var=target_var,
                params={"reason": "column assignment"},
            )

        # Method calls on dataframes
        if isinstance(value, ast.Call):
            block = ScriptParser._parse_method_call(
                value, target_var, source, lineno, var_types
            )
            if block:
                return block

            # pd.merge(...)
            block = ScriptParser._parse_pd_merge(value, target_var, source, lineno)
            if block:
                return block

        # Subscript: df[df["col"] > value] (filter)
        if isinstance(value, ast.Subscript):
            block = ScriptParser._parse_filter_subscript(
                value, target_var, source, lineno
            )
            if block:
                return block

        # If nothing matched, treat as custom
        return ParsedBlock(
            kind="custom_python",
            source=source,
            lineno=lineno,
            target_var=target_var,
        )

    @staticmethod
    def _parse_expr(node: ast.Expr, lines: List[str], var_types: Dict[str, str]) -> Optional[ParsedBlock]:
        """Parse an expression statement (e.g., df.to_csv(...))."""
        value = node.value
        source = ScriptParser._get_source(node, lines)
        lineno = node.lineno

        if isinstance(value, ast.Call):
            # df.to_csv(...)
            block = ScriptParser._parse_write_call(value, source, lineno)
            if block:
                return block

            # Other method calls at expression level
            block = ScriptParser._parse_method_call(
                value, None, source, lineno, var_types
            )
            if block:
                return block

        return ParsedBlock(
            kind="custom_python",
            source=source,
            lineno=lineno,
        )

    @staticmethod
    def _parse_function_def(
        node: ast.FunctionDef, lines: List[str], var_types: Dict[str, str]
    ) -> ParsedBlock:
        """Parse a function definition into a subflow block."""
        source = ScriptParser._get_source(node, lines)
        func_params = [arg.arg for arg in node.args.args]

        # Parse the function body
        body_blocks: List[ParsedBlock] = []
        local_var_types = dict(var_types)
        for stmt in node.body:
            block = ScriptParser._parse_node(stmt, lines, local_var_types)
            if block is not None:
                body_blocks.append(block)
                if block.target_var:
                    local_var_types[block.target_var] = block.kind

        return ParsedBlock(
            kind="function_def",
            source=source,
            lineno=node.lineno,
            func_name=node.name,
            func_body_blocks=body_blocks,
            func_params=func_params,
        )

    @staticmethod
    def _parse_read_call(
        value: ast.expr, target_var: Optional[str], source: str, lineno: int
    ) -> Optional[ParsedBlock]:
        """Parse pd.read_csv/read_json/read_excel calls."""
        if not isinstance(value, ast.Call):
            return None

        func = value.func
        # Match pd.read_csv, pd.read_json, pd.read_excel
        if isinstance(func, ast.Attribute):
            attr = func.attr
            if attr in ("read_csv", "read_json", "read_excel", "read_parquet"):
                # Get the file path argument
                file_path = ScriptParser._get_string_arg(value, 0)
                kind_map = {
                    "read_csv": "read_csv",
                    "read_json": "read_json",
                    "read_excel": "read_excel",
                    "read_parquet": "read_parquet",
                }
                return ParsedBlock(
                    kind=kind_map[attr],
                    source=source,
                    lineno=lineno,
                    target_var=target_var,
                    params={"filePath": file_path or ""},
                )
        return None

    @staticmethod
    def _parse_write_call(
        value: ast.Call, source: str, lineno: int
    ) -> Optional[ParsedBlock]:
        """Parse df.to_csv/to_json/to_excel/to_parquet calls."""
        func = value.func
        if isinstance(func, ast.Attribute):
            attr = func.attr
            if attr in ("to_csv", "to_json", "to_excel", "to_parquet"):
                file_path = ScriptParser._get_string_arg(value, 0)
                source_var = ScriptParser._get_name(func.value)
                kind_map = {
                    "to_csv": "to_csv",
                    "to_json": "to_json",
                    "to_excel": "to_excel",
                    "to_parquet": "to_parquet",
                }
                return ParsedBlock(
                    kind=kind_map[attr],
                    source=source,
                    lineno=lineno,
                    source_var=source_var,
                    params={"filePath": file_path or ""},
                )
        return None

    @staticmethod
    def _parse_method_call(
        value: ast.Call, target_var: Optional[str], source: str,
        lineno: int, var_types: Dict[str, str]
    ) -> Optional[ParsedBlock]:
        """Parse method calls like df.dropna(), df.groupby().agg(), etc."""
        func = value.func
        if not isinstance(func, ast.Attribute):
            return None

        attr = func.attr
        obj = func.value
        source_var = ScriptParser._get_name(obj)

        # df.drop(columns=[...])
        if attr == "drop":
            cols = ScriptParser._get_keyword_list(value, "columns")
            if cols is not None:
                return ParsedBlock(
                    kind="drop_columns",
                    source=source,
                    lineno=lineno,
                    target_var=target_var,
                    source_var=source_var,
                    params={"columns": cols},
                )

        # df.rename(columns={...})
        if attr == "rename":
            rename_dict = ScriptParser._get_keyword_dict(value, "columns")
            if rename_dict:
                return ParsedBlock(
                    kind="rename_columns",
                    source=source,
                    lineno=lineno,
                    target_var=target_var,
                    source_var=source_var,
                    params={"columns": rename_dict},
                )

        # df.fillna(value)
        if attr == "fillna":
            fill_val = ScriptParser._get_positional_arg_value(value, 0)
            return ParsedBlock(
                kind="fillna",
                source=source,
                lineno=lineno,
                target_var=target_var,
                source_var=source_var,
                params={"value": fill_val},
            )

        # df.dropna()
        if attr == "dropna":
            return ParsedBlock(
                kind="dropna",
                source=source,
                lineno=lineno,
                target_var=target_var,
                source_var=source_var,
                params={},
            )

        # df.astype({...})
        if attr == "astype":
            type_dict = ScriptParser._get_positional_dict(value, 0)
            if type_dict:
                return ParsedBlock(
                    kind="astype",
                    source=source,
                    lineno=lineno,
                    target_var=target_var,
                    source_var=source_var,
                    params={"dtype_map": type_dict},
                )

        # df.groupby("col")["col2"].agg("func")
        # AST: Call(Attribute(Subscript(Call(Attribute(Name, 'groupby')), slice='col2'), 'agg'))
        if attr == "agg":
            # Check if the object is a subscript on a groupby call
            if isinstance(obj, ast.Subscript):
                inner = obj.value
                if isinstance(inner, ast.Call) and isinstance(inner.func, ast.Attribute):
                    if inner.func.attr == "groupby":
                        group_col = ScriptParser._get_positional_arg_value(inner, 0)
                        agg_col = ScriptParser._get_literal_value(obj.slice)
                        agg_func = ScriptParser._get_positional_arg_value(value, 0)
                        return ParsedBlock(
                            kind="groupby_agg",
                            source=source,
                            lineno=lineno,
                            target_var=target_var,
                            source_var=source_var,
                            params={
                                "groupBy": group_col,
                                "aggColumn": agg_col,
                                "aggFunc": agg_func,
                            },
                        )
            # df.groupby(...).agg(...) - without column subscript
            if isinstance(obj, ast.Call):
                if isinstance(obj.func, ast.Attribute) and obj.func.attr == "groupby":
                    group_col = ScriptParser._get_positional_arg_value(obj, 0)
                    agg_func = ScriptParser._get_positional_arg_value(value, 0)
                    return ParsedBlock(
                        kind="groupby_agg",
                        source=source,
                        lineno=lineno,
                        target_var=target_var,
                        source_var=source_var,
                        params={
                            "groupBy": group_col,
                            "aggColumn": "",
                            "aggFunc": agg_func,
                        },
                    )

        return None

    @staticmethod
    def _parse_pd_merge(
        value: ast.Call, target_var: Optional[str], source: str, lineno: int
    ) -> Optional[ParsedBlock]:
        """Parse pd.merge(df1, df2, on=...) calls."""
        func = value.func
        if isinstance(func, ast.Attribute) and func.attr == "merge":
            # Check if it's pd.merge
            if isinstance(func.value, ast.Name) and func.value.id in ("pd", "pandas"):
                left_var = ScriptParser._get_name(value.args[0]) if len(value.args) > 0 else None
                right_var = ScriptParser._get_name(value.args[1]) if len(value.args) > 1 else None
                on_col = ScriptParser._get_keyword_value(value, "on")
                how = ScriptParser._get_keyword_value(value, "how") or "inner"
                return ParsedBlock(
                    kind="merge",
                    source=source,
                    lineno=lineno,
                    target_var=target_var,
                    params={
                        "left": left_var,
                        "right": right_var,
                        "on": on_col,
                        "how": how,
                    },
                )
        return None

    @staticmethod
    def _parse_filter_subscript(
        value: ast.Subscript, target_var: Optional[str], source: str, lineno: int
    ) -> Optional[ParsedBlock]:
        """Parse df[df["col"] > value] filter expressions."""
        # The value should be: Name(df)[Subscript]
        source_var = ScriptParser._get_name(value.value)
        slice_node = value.slice

        # We expect a Compare node: df["col"] > value
        if isinstance(slice_node, ast.Compare):
            left = slice_node.left
            ops = slice_node.ops
            comparators = slice_node.comparators

            if len(ops) == 1:
                field_name = ScriptParser._get_subscript_string(left)
                op_str = ScriptParser._get_op_str(ops[0])
                compare_val = ScriptParser._get_literal_value(comparators[0])

                if field_name and op_str:
                    return ParsedBlock(
                        kind="filter_rows",
                        source=source,
                        lineno=lineno,
                        target_var=target_var,
                        source_var=source_var,
                        params={
                            "field": field_name,
                            "operator": op_str,
                            "value": str(compare_val) if compare_val is not None else "",
                        },
                    )

        return None

    # ---- Helper methods ----

    @staticmethod
    def _get_name(node: ast.AST) -> Optional[str]:
        """Get the variable name from an AST node."""
        if isinstance(node, ast.Name):
            return node.id
        return None

    @staticmethod
    def _get_source(node: ast.AST, lines: List[str]) -> str:
        """Get the source code for an AST node."""
        if hasattr(node, "lineno") and hasattr(node, "end_lineno"):
            start = node.lineno - 1
            end = node.end_lineno
            return "\n".join(lines[start:end])
        elif hasattr(node, "lineno"):
            return lines[node.lineno - 1] if node.lineno <= len(lines) else ""
        return ""

    @staticmethod
    def _get_string_arg(call: ast.Call, pos: int) -> Optional[str]:
        """Get a string argument from a call by position."""
        if len(call.args) > pos and isinstance(call.args[pos], ast.Constant):
            if isinstance(call.args[pos].value, str):
                return call.args[pos].value
        return None

    @staticmethod
    def _get_positional_arg_value(call: ast.Call, pos: int) -> Optional[Any]:
        """Get the value of a positional argument."""
        if len(call.args) > pos:
            return ScriptParser._get_literal_value(call.args[pos])
        return None

    @staticmethod
    def _get_literal_value(node: ast.AST) -> Optional[Any]:
        """Get a literal value from an AST node."""
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            val = ScriptParser._get_literal_value(node.operand)
            if val is not None:
                return -val
        return None

    @staticmethod
    def _get_keyword_value(call: ast.Call, keyword: str) -> Optional[Any]:
        """Get the value of a keyword argument."""
        for kw in call.keywords:
            if kw.arg == keyword:
                return ScriptParser._get_literal_value(kw.value)
        return None

    @staticmethod
    def _get_keyword_list(call: ast.Call, keyword: str) -> Optional[List[str]]:
        """Get a list of strings from a keyword argument."""
        for kw in call.keywords:
            if kw.arg == keyword:
                if isinstance(kw.value, ast.List):
                    return [
                        ScriptParser._get_literal_value(elt)
                        for elt in kw.value.elts
                    ]
        return None

    @staticmethod
    def _get_keyword_dict(call: ast.Call, keyword: str) -> Optional[Dict[str, str]]:
        """Get a dict from a keyword argument."""
        for kw in call.keywords:
            if kw.arg == keyword:
                if isinstance(kw.value, ast.Dict):
                    result = {}
                    for k, v in zip(kw.value.keys, kw.value.values):
                        key = ScriptParser._get_literal_value(k)
                        val = ScriptParser._get_literal_value(v)
                        if key is not None:
                            result[str(key)] = str(val) if val is not None else ""
                    return result
        return None

    @staticmethod
    def _get_positional_dict(call: ast.Call, pos: int) -> Optional[Dict[str, str]]:
        """Get a dict from a positional argument."""
        if len(call.args) > pos and isinstance(call.args[pos], ast.Dict):
            result = {}
            for k, v in zip(call.args[pos].keys, call.args[pos].values):
                key = ScriptParser._get_literal_value(k)
                val = ScriptParser._get_literal_value(v)
                if key is not None:
                    result[str(key)] = str(val) if val is not None else ""
            return result
        return None

    @staticmethod
    def _get_subscript_string(node: ast.AST) -> Optional[str]:
        """Get the string value from a subscript like df['col']."""
        if isinstance(node, ast.Subscript):
            if isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str):
                return node.slice.value
        return None

    @staticmethod
    def _get_subscript_slice(node: ast.AST) -> Optional[str]:
        """Get the string value from a subscript's slice."""
        if isinstance(node, ast.Subscript):
            return ScriptParser._get_literal_value(node.slice)
        return None

    @staticmethod
    def _get_op_str(op: ast.AST) -> Optional[str]:
        """Convert a comparison operator AST node to a string."""
        op_map = {
            ast.Gt: ">",
            ast.Lt: "<",
            ast.GtE: ">=",
            ast.LtE: "<=",
            ast.Eq: "==",
            ast.NotEq: "!=",
            ast.In: "in",
            ast.NotIn: "not in",
        }
        return op_map.get(type(op))
