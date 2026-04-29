"""Tests for Local Runner."""
import pytest
import pandas as pd

from engine.ir import FlowIR, NodeIR, EdgeIR, PortSchema
from engine.local_runner import LocalRunner, RunResult


def _make_simple_flow():
    """Create a simple flow: read csv -> filter rows."""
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


class TestLocalRunner:
    def test_runner_initializes(self):
        runner = LocalRunner()
        assert runner is not None

    def test_run_simple_flow(self):
        """Run a flow with mock data injection."""
        runner = LocalRunner()
        # Inject test data for the reader node
        test_df = pd.DataFrame({"age": [25, 35, 45], "name": ["A", "B", "C"]})
        result = runner.run(_make_simple_flow(), inputs={"n1": test_df})
        assert result.success
        assert "n2" in result.node_outputs

    def test_run_preserves_artifact_refs(self):
        """Node outputs should be ArtifactRefs, not inline DataFrames."""
        runner = LocalRunner()
        test_df = pd.DataFrame({"age": [25, 35, 45], "name": ["A", "B", "C"]})
        result = runner.run(_make_simple_flow(), inputs={"n1": test_df})
        assert result.success
        # Each node output should have an artifact ref
        for node_id, output in result.node_outputs.items():
            assert "artifact" in output or "output" in output

    def test_run_topological_order(self):
        """Nodes should execute in topological order."""
        runner = LocalRunner()
        test_df = pd.DataFrame({"age": [25, 35, 45], "name": ["A", "B", "C"]})
        result = runner.run(_make_simple_flow(), inputs={"n1": test_df})
        assert result.success
        # Execution order should have n1 before n2
        assert result.execution_order.index("n1") < result.execution_order.index("n2")

    def test_run_result_has_timing(self):
        """Run result should include timing information."""
        runner = LocalRunner()
        test_df = pd.DataFrame({"age": [25, 35, 45], "name": ["A", "B", "C"]})
        result = runner.run(_make_simple_flow(), inputs={"n1": test_df})
        assert result.success
        assert result.total_time_ms >= 0
        assert len(result.node_times) > 0

    def test_run_with_invalid_node_type_fails(self):
        """Running a flow with an unknown node type should fail gracefully."""
        flow = FlowIR(
            id="f1", name="test",
            nodes=[NodeIR(id="n1", type="nonexistent-type")],
            edges=[],
        )
        runner = LocalRunner()
        result = runner.run(flow)
        assert not result.success
        assert len(result.errors) > 0

    def test_run_result_to_dict(self):
        """Run result should be serializable."""
        runner = LocalRunner()
        test_df = pd.DataFrame({"age": [25, 35, 45], "name": ["A", "B", "C"]})
        result = runner.run(_make_simple_flow(), inputs={"n1": test_df})
        d = result.to_dict()
        assert "success" in d
        assert "execution_order" in d

    def test_run_with_multiple_outputs(self):
        """Flow with a node that has multiple output paths."""
        flow = FlowIR(
            id="f1", name="test",
            nodes=[
                NodeIR(id="n1", type="data-reader",
                       outputs=[PortSchema(name="data", data_type="dataframe")],
                       params={"sourceType": "csv"}),
                NodeIR(id="n2", type="pandas-filter-rows",
                       inputs=[PortSchema(name="data", data_type="dataframe")],
                       outputs=[PortSchema(name="data", data_type="dataframe")],
                       params={"field": "age", "operator": ">", "value": "30"}),
                NodeIR(id="n3", type="json-viewer",
                       inputs=[PortSchema(name="data", data_type="dataframe")],
                       params={}),
            ],
            edges=[
                EdgeIR(id="e1", source="n1", target="n2"),
                EdgeIR(id="e2", source="n2", target="n3"),
            ],
        )
        runner = LocalRunner()
        test_df = pd.DataFrame({"age": [25, 35, 45], "name": ["A", "B", "C"]})
        result = runner.run(flow, inputs={"n1": test_df})
        assert result.success
        assert len(result.execution_order) == 3
