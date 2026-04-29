"""Tests for Ray Runner."""
import pytest
import pandas as pd

from engine.ir import FlowIR, NodeIR, EdgeIR, PortSchema
from engine.ray_runner import RayRunner, RunResult as RayRunResult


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


def _make_diamond_flow():
    return FlowIR(
        id="f1", name="diamond-flow",
        nodes=[
            NodeIR(id="reader", type="data-reader",
                   outputs=[PortSchema(name="data", data_type="dataframe")],
                   params={"sourceType": "csv"}),
            NodeIR(id="filter1", type="pandas-filter-rows",
                   inputs=[PortSchema(name="data", data_type="dataframe")],
                   outputs=[PortSchema(name="data", data_type="dataframe")],
                   params={"field": "age", "operator": ">", "value": "30"}),
            NodeIR(id="filter2", type="pandas-filter-rows",
                   inputs=[PortSchema(name="data", data_type="dataframe")],
                   outputs=[PortSchema(name="data", data_type="dataframe")],
                   params={"field": "age", "operator": "<", "value": "50"}),
            NodeIR(id="viewer", type="json-viewer",
                   inputs=[PortSchema(name="data", data_type="dataframe")],
                   params={}),
        ],
        edges=[
            EdgeIR(id="e1", source="reader", target="filter1"),
            EdgeIR(id="e2", source="reader", target="filter2"),
            EdgeIR(id="e3", source="filter1", target="viewer"),
            EdgeIR(id="e4", source="filter2", target="viewer"),
        ],
    )


class TestRayRunner:
    def test_runner_initializes(self):
        """RayRunner should initialize even without Ray installed."""
        runner = RayRunner()
        assert runner is not None

    def test_ray_available_check(self):
        """Should report whether Ray is available."""
        runner = RayRunner()
        # This should not raise, just return a bool
        assert isinstance(runner.is_available(), bool)

    def test_fallback_to_parallel_when_no_ray(self):
        """When Ray is not available, should fall back to ParallelRunner."""
        runner = RayRunner()
        if not runner.is_available():
            test_df = pd.DataFrame({"age": [25, 35, 45], "name": ["A", "B", "C"]})
            result = runner.run(_make_simple_flow(), inputs={"n1": test_df})
            assert result.success
            assert result.fallback_used is True

    def test_run_simple_flow(self):
        """Run a simple flow (with or without Ray)."""
        runner = RayRunner()
        test_df = pd.DataFrame({"age": [25, 35, 45], "name": ["A", "B", "C"]})
        result = runner.run(_make_simple_flow(), inputs={"n1": test_df})
        assert result.success
        assert len(result.execution_order) == 2

    def test_run_diamond_flow(self):
        """Run a diamond-shaped flow."""
        runner = RayRunner()
        test_df = pd.DataFrame({"age": [25, 35, 45], "name": ["A", "B", "C"]})
        result = runner.run(_make_diamond_flow(), inputs={"reader": test_df})
        assert result.success
        assert len(result.execution_order) == 4

    def test_run_result_has_parallel_levels(self):
        runner = RayRunner()
        test_df = pd.DataFrame({"age": [25, 35, 45], "name": ["A", "B", "C"]})
        result = runner.run(_make_diamond_flow(), inputs={"reader": test_df})
        assert result.parallel_levels is not None

    def test_run_result_serializable(self):
        runner = RayRunner()
        test_df = pd.DataFrame({"age": [25, 35, 45], "name": ["A", "B", "C"]})
        result = runner.run(_make_simple_flow(), inputs={"n1": test_df})
        d = result.to_dict()
        assert "success" in d
        assert "fallback_used" in d

    def test_invalid_node_type_fails(self):
        flow = FlowIR(
            id="f1", name="test",
            nodes=[NodeIR(id="n1", type="nonexistent-type")],
            edges=[],
        )
        runner = RayRunner()
        result = runner.run(flow)
        assert not result.success

    def test_compile_to_ray_script(self):
        """Should be able to compile a flow to a Ray script."""
        from engine.compiler_plugin import get_compiler
        compiler = get_compiler("ray")
        if compiler is None:
            pytest.skip("Ray compiler not registered")
        result = compiler.compile(_make_simple_flow())
        assert result.success
        assert "ray" in result.code.lower() or "remote" in result.code.lower()
