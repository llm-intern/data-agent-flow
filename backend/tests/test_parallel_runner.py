"""Tests for Parallel Runner."""
import pytest
import time
import pandas as pd

from engine.ir import FlowIR, NodeIR, EdgeIR, PortSchema
from engine.parallel_runner import ParallelRunner, RunResult as ParallelRunResult


def _make_diamond_flow():
    """Create a diamond-shaped flow: reader -> filter1, reader -> filter2 -> merge."""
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


def _make_linear_flow():
    """Create a simple linear flow: reader -> filter -> viewer."""
    return FlowIR(
        id="f1", name="linear-flow",
        nodes=[
            NodeIR(id="reader", type="data-reader",
                   outputs=[PortSchema(name="data", data_type="dataframe")],
                   params={"sourceType": "csv"}),
            NodeIR(id="filter", type="pandas-filter-rows",
                   inputs=[PortSchema(name="data", data_type="dataframe")],
                   outputs=[PortSchema(name="data", data_type="dataframe")],
                   params={"field": "age", "operator": ">", "value": "30"}),
            NodeIR(id="viewer", type="json-viewer",
                   inputs=[PortSchema(name="data", data_type="dataframe")],
                   params={}),
        ],
        edges=[
            EdgeIR(id="e1", source="reader", target="filter"),
            EdgeIR(id="e2", source="filter", target="viewer"),
        ],
    )


class TestParallelRunner:
    def test_runner_initializes(self):
        runner = ParallelRunner()
        assert runner is not None

    def test_run_linear_flow(self):
        runner = ParallelRunner()
        test_df = pd.DataFrame({"age": [25, 35, 45], "name": ["A", "B", "C"]})
        result = runner.run(_make_linear_flow(), inputs={"reader": test_df})
        assert result.success
        assert len(result.execution_order) == 3

    def test_run_diamond_flow(self):
        """Diamond flow: filter1 and filter2 should run in parallel."""
        runner = ParallelRunner()
        test_df = pd.DataFrame({"age": [25, 35, 45], "name": ["A", "B", "C"]})
        result = runner.run(_make_diamond_flow(), inputs={"reader": test_df})
        assert result.success
        assert len(result.execution_order) == 4

    def test_parallel_levels(self):
        """Nodes at the same topo level should be identified as parallelizable."""
        runner = ParallelRunner()
        test_df = pd.DataFrame({"age": [25, 35, 45], "name": ["A", "B", "C"]})
        result = runner.run(_make_diamond_flow(), inputs={"reader": test_df})
        # Should report parallel execution info
        assert result.parallel_levels is not None
        assert len(result.parallel_levels) > 0

    def test_run_result_has_timing(self):
        runner = ParallelRunner()
        test_df = pd.DataFrame({"age": [25, 35, 45], "name": ["A", "B", "C"]})
        result = runner.run(_make_linear_flow(), inputs={"reader": test_df})
        assert result.total_time_ms >= 0

    def test_run_result_serializable(self):
        runner = ParallelRunner()
        test_df = pd.DataFrame({"age": [25, 35, 45], "name": ["A", "B", "C"]})
        result = runner.run(_make_linear_flow(), inputs={"reader": test_df})
        d = result.to_dict()
        assert "success" in d
        assert "parallel_levels" in d

    def test_fallback_on_no_threadpool(self):
        """Runner should work even with max_workers=1 (sequential)."""
        runner = ParallelRunner(max_workers=1)
        test_df = pd.DataFrame({"age": [25, 35, 45], "name": ["A", "B", "C"]})
        result = runner.run(_make_linear_flow(), inputs={"reader": test_df})
        assert result.success

    def test_invalid_node_type_fails(self):
        flow = FlowIR(
            id="f1", name="test",
            nodes=[NodeIR(id="n1", type="nonexistent-type")],
            edges=[],
        )
        runner = ParallelRunner()
        result = runner.run(flow)
        assert not result.success
        assert len(result.errors) > 0
