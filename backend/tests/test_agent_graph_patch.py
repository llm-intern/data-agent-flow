"""Tests for AI Graph Patch Agent."""
import pytest

from engine.ir import FlowIR, NodeIR, EdgeIR, PortSchema
from engine.graph_patch_agent import GraphPatchAgent, AgentResponse


def _make_simple_flow():
    return FlowIR(
        id="f1", name="test-flow",
        nodes=[
            NodeIR(id="n1", type="data-reader",
                   outputs=[PortSchema(name="data", data_type="dataframe")],
                   params={"sourceType": "csv", "filePath": "data.csv"}),
            NodeIR(id="n2", type="pandas-filter-rows",
                   inputs=[PortSchema(name="data", data_type="dataframe")],
                   outputs=[PortSchema(name="data", data_type="dataframe")],
                   params={"field": "age", "operator": ">", "value": "30"}),
        ],
        edges=[
            EdgeIR(id="e1", source="n1", target="n2"),
        ],
    )


class TestGraphPatchAgent:
    def setup_method(self):
        self.agent = GraphPatchAgent()

    def test_agent_initializes(self):
        assert self.agent is not None

    def test_read_and_filter_request(self):
        """User says 'read sales.csv then filter amount > 100'."""
        flow = FlowIR(id="f1", name="empty", nodes=[], edges=[])
        response = self.agent.plan(
            user_message="read sales.csv then filter amount > 100",
            current_graph=flow,
        )
        assert response.patches is not None
        assert len(response.patches) > 0
        # Should create a reader and filter node
        patch_ops = [p.op for p in response.patches]
        assert "add_node" in patch_ops

    def test_insert_between_request(self):
        """User says 'insert a dedup node between n1 and n2'."""
        flow = _make_simple_flow()
        response = self.agent.plan(
            user_message="insert a drop duplicates node between n1 and n2",
            current_graph=flow,
        )
        assert response.patches is not None
        assert len(response.patches) > 0

    def test_custom_python_needs_confirm(self):
        """Custom python operations should require confirmation."""
        flow = FlowIR(id="f1", name="empty", nodes=[], edges=[])
        response = self.agent.plan(
            user_message="add a custom python node that does web scraping",
            current_graph=flow,
        )
        assert response.need_confirm is True

    def test_invalid_patch_rejected(self):
        """Generated patches that would create invalid graphs are rejected."""
        flow = _make_simple_flow()
        response = self.agent.plan(
            user_message="add an edge from n2 back to n1",
            current_graph=flow,
        )
        # This would create a cycle, so should be rejected or warned
        assert response.warnings is not None

    def test_response_has_reason(self):
        flow = _make_simple_flow()
        response = self.agent.plan(
            user_message="add a fillna node after n2",
            current_graph=flow,
        )
        assert response.reason is not None
        assert len(response.reason) > 0

    def test_response_has_patches(self):
        flow = _make_simple_flow()
        response = self.agent.plan(
            user_message="add a fillna node after n2",
            current_graph=flow,
        )
        assert response.patches is not None

    def test_response_to_dict(self):
        flow = _make_simple_flow()
        response = self.agent.plan(
            user_message="add a fillna node after n2",
            current_graph=flow,
        )
        d = response.to_dict()
        assert "patches" in d
        assert "reason" in d
        assert "warnings" in d
        assert "need_confirm" in d

    def test_explain_flow(self):
        flow = _make_simple_flow()
        explanation = self.agent.explain(flow)
        assert explanation is not None
        assert len(explanation) > 0

    def test_repair_flow(self):
        """Repair a flow with issues (e.g., disconnected nodes)."""
        flow = FlowIR(
            id="f1", name="broken",
            nodes=[
                NodeIR(id="n1", type="data-reader",
                       outputs=[PortSchema(name="data", data_type="dataframe")]),
                NodeIR(id="n2", type="pandas-filter-rows",
                       inputs=[PortSchema(name="data", data_type="dataframe")],
                       outputs=[PortSchema(name="data", data_type="dataframe")]),
            ],
            edges=[],  # disconnected!
        )
        response = self.agent.repair(flow)
        assert response.patches is not None
        # Should suggest connecting the nodes
        assert len(response.patches) > 0
