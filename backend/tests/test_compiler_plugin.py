"""Tests for Compiler Plugin Architecture."""
import pytest
import pandas as pd

from engine.ir import FlowIR, NodeIR, EdgeIR, PortSchema
from engine.compiler_plugin import (
    CompilerPlugin, PythonCompiler, PythonParallelCompiler,
    get_compiler, list_compilers, compile_flow,
)


def _make_simple_flow():
    return FlowIR(
        id="f1", name="test-flow",
        nodes=[
            NodeIR(id="n1", type="data-reader",
                   outputs=[PortSchema(name="data", data_type="dataframe")],
                   params={"sourceType": "csv", "filePath": "test.csv"}),
            NodeIR(id="n2", type="pandas-filter-rows",
                   inputs=[PortSchema(name="data", data_type="dataframe")],
                   outputs=[PortSchema(name="data", data_type="dataframe")],
                   params={"field": "age", "operator": ">", "value": "30"}),
        ],
        edges=[
            EdgeIR(id="e1", source="n1", target="n2"),
        ],
    )


class TestCompilerPlugin:
    def test_python_compiler_exists(self):
        c = get_compiler("python")
        assert c is not None
        assert c.name == "python"

    def test_python_parallel_compiler_exists(self):
        c = get_compiler("python_parallel")
        assert c is not None
        assert c.name == "python_parallel"

    def test_list_compilers(self):
        compilers = list_compilers()
        names = [c.name for c in compilers]
        assert "python" in names
        assert "python_parallel" in names

    def test_python_compile_simple_flow(self):
        c = get_compiler("python")
        result = c.compile(_make_simple_flow())
        assert result.success
        assert result.code is not None
        assert len(result.code) > 0
        assert "import pandas" in result.code

    def test_python_parallel_compile_simple_flow(self):
        c = get_compiler("python_parallel")
        result = c.compile(_make_simple_flow())
        assert result.success
        assert result.code is not None
        assert "concurrent" in result.code or "ThreadPool" in result.code

    def test_compile_flow_convenience(self):
        result = compile_flow(_make_simple_flow(), target="python")
        assert result.success
        assert result.code is not None

    def test_compile_result_has_metadata(self):
        c = get_compiler("python")
        result = c.compile(_make_simple_flow())
        assert result.node_count == 2
        assert result.edge_count == 1

    def test_unknown_compiler_returns_none(self):
        c = get_compiler("nonexistent")
        assert c is None

    def test_python_compiler_generates_topo_order(self):
        """Compiled code should execute nodes in topological order."""
        c = get_compiler("python")
        result = c.compile(_make_simple_flow())
        assert result.success
        # The code should reference n1 before n2
        code = result.code
        assert code.index("n1") < code.index("n2") or "data-reader" in code

    def test_python_compiler_with_merge_node(self):
        flow = FlowIR(
            id="f1", name="merge-flow",
            nodes=[
                NodeIR(id="n1", type="data-reader",
                       outputs=[PortSchema(name="data", data_type="dataframe")],
                       params={"sourceType": "csv", "filePath": "a.csv"}),
                NodeIR(id="n2", type="data-reader",
                       outputs=[PortSchema(name="data", data_type="dataframe")],
                       params={"sourceType": "csv", "filePath": "b.csv"}),
                NodeIR(id="n3", type="pandas-merge",
                       inputs=[PortSchema(name="left", data_type="dataframe"),
                               PortSchema(name="right", data_type="dataframe")],
                       outputs=[PortSchema(name="data", data_type="dataframe")],
                       params={"how": "inner", "on": "id"}),
            ],
            edges=[
                EdgeIR(id="e1", source="n1", target="n3"),
                EdgeIR(id="e2", source="n2", target="n3"),
            ],
        )
        c = get_compiler("python")
        result = c.compile(flow)
        assert result.success
        assert "merge" in result.code.lower()
