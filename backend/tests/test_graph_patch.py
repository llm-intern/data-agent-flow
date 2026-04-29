"""Tests for Graph Patch - atomic patch operations on FlowIR."""
import pytest
from engine.ir import NodeIR, EdgeIR, FlowIR, PortSchema
from engine.graph_patch import PatchOperation, apply_patch


def _make_simple_flow():
    return FlowIR(
        id="f1", name="test",
        nodes=[
            NodeIR(id="n1", type="data-reader",
                   outputs=[PortSchema(name="data", data_type="dataframe")],
                   params={"sourceType": "csv"}),
            NodeIR(id="n2", type="pandas-filter-rows",
                   inputs=[PortSchema(name="data", data_type="dataframe")],
                   outputs=[PortSchema(name="data", data_type="dataframe")],
                   params={"field": "age", "operator": ">", "value": "30"}),
        ],
        edges=[
            EdgeIR(id="e1", source="n1", target="n2"),
        ],
    )


class TestPatchOperations:
    def test_add_node(self):
        flow = _make_simple_flow()
        patch = PatchOperation(
            op="add_node",
            node=NodeIR(id="n3", type="json-viewer",
                        inputs=[PortSchema(name="data", data_type="dataframe")]),
        )
        result = apply_patch(flow, [patch])
        assert result.success
        assert len(result.flow.nodes) == 3
        assert result.flow.get_node("n3") is not None

    def test_add_node_with_unknown_type_rejected(self):
        flow = _make_simple_flow()
        patch = PatchOperation(
            op="add_node",
            node=NodeIR(id="n3", type="nonexistent-type"),
        )
        result = apply_patch(flow, [patch])
        assert not result.success
        assert len(flow.nodes) == 2  # original unchanged

    def test_update_node_params(self):
        flow = _make_simple_flow()
        patch = PatchOperation(
            op="update_node",
            node_id="n2",
            params={"field": "salary", "operator": ">=", "value": "50000"},
        )
        result = apply_patch(flow, [patch])
        assert result.success
        node = result.flow.get_node("n2")
        assert node.params["field"] == "salary"

    def test_update_node_with_invalid_params_rejected(self):
        flow = _make_simple_flow()
        patch = PatchOperation(
            op="update_node",
            node_id="n2",
            params={"field": "age", "operator": "invalid_op"},
        )
        result = apply_patch(flow, [patch])
        # Should be rejected because "invalid_op" is not a valid option
        assert not result.success

    def test_delete_node_cleans_edges(self):
        flow = _make_simple_flow()
        patch = PatchOperation(op="delete_node", node_id="n2")
        result = apply_patch(flow, [patch])
        assert result.success
        assert len(result.flow.nodes) == 1
        assert len(result.flow.edges) == 0

    def test_add_edge(self):
        flow = _make_simple_flow()
        # Add a viewer node first
        add_node_patch = PatchOperation(
            op="add_node",
            node=NodeIR(id="n3", type="json-viewer",
                        inputs=[PortSchema(name="data", data_type="dataframe")]),
        )
        add_edge_patch = PatchOperation(
            op="add_edge",
            edge=EdgeIR(id="e2", source="n2", target="n3"),
        )
        result = apply_patch(flow, [add_node_patch, add_edge_patch])
        assert result.success
        assert len(result.flow.edges) == 2

    def test_add_edge_to_nonexistent_node_rejected(self):
        flow = _make_simple_flow()
        patch = PatchOperation(
            op="add_edge",
            edge=EdgeIR(id="e2", source="n1", target="n99"),
        )
        result = apply_patch(flow, [patch])
        assert not result.success

    def test_add_edge_creates_cycle_rejected(self):
        flow = _make_simple_flow()
        patch = PatchOperation(
            op="add_edge",
            edge=EdgeIR(id="e2", source="n2", target="n1"),
        )
        result = apply_patch(flow, [patch])
        assert not result.success
        assert any("cycle" in e.lower() for e in result.errors)

    def test_delete_edge(self):
        flow = _make_simple_flow()
        patch = PatchOperation(op="delete_edge", edge_id="e1")
        result = apply_patch(flow, [patch])
        assert result.success
        assert len(result.flow.edges) == 0

    def test_insert_between(self):
        """Insert a node between n1 and n2."""
        flow = _make_simple_flow()
        patch = PatchOperation(
            op="insert_between",
            new_node=NodeIR(id="n3", type="pandas-fillna",
                            inputs=[PortSchema(name="data", data_type="dataframe")],
                            outputs=[PortSchema(name="data", data_type="dataframe")],
                            params={"value": "0"}),
            source_id="n1",
            target_id="n2",
        )
        result = apply_patch(flow, [patch])
        assert result.success
        # Should have: n1 -> n3 -> n2
        assert len(result.flow.nodes) == 3
        assert len(result.flow.edges) == 2
        # Check edges
        edges = result.flow.edges
        assert any(e.source == "n1" and e.target == "n3" for e in edges)
        assert any(e.source == "n3" and e.target == "n2" for e in edges)

    def test_atomic_patch_failure(self):
        """If second patch fails, first should not be applied."""
        flow = _make_simple_flow()
        patches = [
            PatchOperation(op="delete_node", node_id="n2"),  # valid
            PatchOperation(op="add_edge", edge=EdgeIR(id="e2", source="n1", target="n99")),  # invalid
        ]
        result = apply_patch(flow, patches)
        assert not result.success
        # Original flow should be unchanged (atomic)
        assert len(flow.nodes) == 2
        assert len(flow.edges) == 1

    def test_replace_subgraph(self):
        """Replace n2 with a different node type."""
        flow = _make_simple_flow()
        patch = PatchOperation(
            op="replace_subgraph",
            old_nodes=["n2"],
            new_nodes=[
                NodeIR(id="n2a", type="pandas-groupby-agg",
                       inputs=[PortSchema(name="data", data_type="dataframe")],
                       outputs=[PortSchema(name="data", data_type="dataframe")],
                       params={"groupBy": "city", "aggColumn": "salary", "aggFunc": "mean"}),
            ],
            new_edges=[],
        )
        result = apply_patch(flow, [patch])
        assert result.success
        assert result.flow.get_node("n2") is None
        assert result.flow.get_node("n2a") is not None

    def test_create_subflow(self):
        """Create a subflow from existing nodes."""
        flow = FlowIR(
            id="f1", name="test",
            nodes=[
                NodeIR(id="n1", type="data-reader"),
                NodeIR(id="n2", type="pandas-filter-rows"),
                NodeIR(id="n3", type="json-viewer"),
            ],
            edges=[
                EdgeIR(id="e1", source="n1", target="n2"),
                EdgeIR(id="e2", source="n2", target="n3"),
            ],
        )
        patch = PatchOperation(
            op="create_subflow",
            node_ids=["n2", "n3"],
            subflow_id="sf1",
            subflow_label="Filter & View",
        )
        result = apply_patch(flow, [patch])
        assert result.success
        # Should have n1 and sf1
        assert len(result.flow.nodes) == 2
        assert result.flow.get_node("sf1") is not None