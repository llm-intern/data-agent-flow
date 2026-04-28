"""Tests for Graph IR models and conversion."""
import pytest
from engine.ir import (
    PortSchema, ParamSchema, ResourceSpec, CacheSpec,
    NodeIR, EdgeIR, FlowIR,
)


class TestPortSchema:
    def test_create_port(self):
        p = PortSchema(name="data", data_type="dataframe")
        assert p.name == "data"
        assert p.data_type == "dataframe"

    def test_port_defaults(self):
        p = PortSchema(name="out", data_type="dataframe")
        assert p.required is True
        assert p.description == ""


class TestParamSchema:
    def test_create_param(self):
        p = ParamSchema(name="field", type="string", required=True)
        assert p.name == "field"
        assert p.required is True

    def test_param_with_options(self):
        p = ParamSchema(name="op", type="select", options=["==", "!=", ">"])
        assert len(p.options) == 3

    def test_param_default(self):
        p = ParamSchema(name="limit", type="number", default=10)
        assert p.default == 10


class TestNodeIR:
    def test_create_node(self):
        node = NodeIR(
            id="n1",
            type="data-reader",
            params={"sourceType": "csv", "filePath": "/data/sales.csv"},
        )
        assert node.id == "n1"
        assert node.type == "data-reader"
        assert node.params["sourceType"] == "csv"

    def test_node_with_ports(self):
        node = NodeIR(
            id="n2",
            type="pandas-filter-rows",
            inputs=[PortSchema(name="data", data_type="dataframe")],
            outputs=[PortSchema(name="data", data_type="dataframe")],
            params={"field": "age", "operator": ">", "value": "30"},
        )
        assert len(node.inputs) == 1
        assert len(node.outputs) == 1

    def test_node_with_resources(self):
        node = NodeIR(
            id="n3",
            type="custom-python",
            resources=ResourceSpec(cpu=2, memory_mb=4096),
        )
        assert node.resources.cpu == 2
        assert node.resources.memory_mb == 4096


class TestEdgeIR:
    def test_create_edge(self):
        e = EdgeIR(id="e1", source="n1", target="n2")
        assert e.source == "n1"
        assert e.target == "n2"

    def test_edge_with_ports(self):
        e = EdgeIR(
            id="e1", source="n1", target="n2",
            source_port="data", target_port="data",
        )
        assert e.source_port == "data"
        assert e.target_port == "data"


class TestFlowIR:
    def _make_simple_flow(self):
        """A -> B -> C"""
        return FlowIR(
            id="flow-1",
            name="test-flow",
            nodes=[
                NodeIR(id="A", type="data-reader"),
                NodeIR(id="B", type="pandas-filter-rows"),
                NodeIR(id="C", type="json-viewer"),
            ],
            edges=[
                EdgeIR(id="e1", source="A", target="B"),
                EdgeIR(id="e2", source="B", target="C"),
            ],
        )

    def _make_branch_flow(self):
        """A -> B, A -> C, B -> D, C -> D"""
        return FlowIR(
            id="flow-2",
            name="branch-flow",
            nodes=[
                NodeIR(id="A", type="data-reader"),
                NodeIR(id="B", type="pandas-filter-rows"),
                NodeIR(id="C", type="pandas-groupby-agg"),
                NodeIR(id="D", type="data-writer"),
            ],
            edges=[
                EdgeIR(id="e1", source="A", target="B"),
                EdgeIR(id="e2", source="A", target="C"),
                EdgeIR(id="e3", source="B", target="D"),
                EdgeIR(id="e4", source="C", target="D"),
            ],
        )

    def test_create_flow(self):
        flow = self._make_simple_flow()
        assert flow.id == "flow-1"
        assert len(flow.nodes) == 3
        assert len(flow.edges) == 2

    def test_get_node(self):
        flow = self._make_simple_flow()
        node = flow.get_node("B")
        assert node is not None
        assert node.type == "pandas-filter-rows"

    def test_get_node_not_found(self):
        flow = self._make_simple_flow()
        assert flow.get_node("X") is None

    def test_get_neighbors(self):
        flow = self._make_branch_flow()
        neighbors = flow.get_successors("A")
        assert set(neighbors) == {"B", "C"}

    def test_get_predecessors(self):
        flow = self._make_branch_flow()
        preds = flow.get_predecessors("D")
        assert set(preds) == {"B", "C"}

    def test_to_dict_roundtrip(self):
        flow = self._make_simple_flow()
        d = flow.to_dict()
        flow2 = FlowIR.from_dict(d)
        assert flow2.id == flow.id
        assert len(flow2.nodes) == len(flow.nodes)
        assert len(flow2.edges) == len(flow.edges)

    def test_react_flow_conversion(self):
        """React Flow nodes/edges -> FlowIR -> React Flow nodes/edges."""
        rf_nodes = [
            {
                "id": "n1",
                "type": "custom",
                "position": {"x": 0, "y": 0},
                "data": {
                    "type": "data-reader",
                    "title": "Reader",
                    "desc": "",
                    "sourceType": "csv",
                    "filePath": "/data/test.csv",
                },
            },
            {
                "id": "n2",
                "type": "custom",
                "position": {"x": 300, "y": 0},
                "data": {
                    "type": "pandas-filter-rows",
                    "title": "Filter",
                    "desc": "",
                    "field": "age",
                    "operator": ">",
                    "value": "30",
                },
            },
        ]
        rf_edges = [
            {"id": "e1", "source": "n1", "target": "n2"},
        ]

        flow = FlowIR.from_react_flow(rf_nodes, rf_edges)
        assert len(flow.nodes) == 2
        assert len(flow.edges) == 1
        assert flow.nodes[0].type == "data-reader"
        assert flow.nodes[1].params["field"] == "age"

        # Convert back
        nodes2, edges2 = flow.to_react_flow()
        assert len(nodes2) == 2
        assert len(edges2) == 1
        assert nodes2[0]["data"]["type"] == "data-reader"
        assert nodes2[1]["data"]["field"] == "age"

    def test_react_flow_preserves_position(self):
        """Position data should survive roundtrip."""
        rf_nodes = [
            {
                "id": "n1",
                "type": "custom",
                "position": {"x": 100, "y": 200},
                "data": {"type": "data-reader", "title": "R", "desc": ""},
            },
        ]
        rf_edges = []

        flow = FlowIR.from_react_flow(rf_nodes, rf_edges)
        nodes2, _ = flow.to_react_flow()
        assert nodes2[0]["position"]["x"] == 100
        assert nodes2[0]["position"]["y"] == 200

    def test_graph_hash_stable(self):
        """Same graph produces same hash."""
        flow1 = self._make_simple_flow()
        flow2 = self._make_simple_flow()
        assert flow1.graph_hash() == flow2.graph_hash()

    def test_graph_hash_changes_on_modification(self):
        """Different graph produces different hash."""
        flow1 = self._make_simple_flow()
        flow2 = FlowIR(
            id="flow-1",
            name="test-flow",
            nodes=[
                NodeIR(id="A", type="data-reader"),
                NodeIR(id="B", type="pandas-groupby-agg"),  # different type
                NodeIR(id="C", type="json-viewer"),
            ],
            edges=[
                EdgeIR(id="e1", source="A", target="B"),
                EdgeIR(id="e2", source="B", target="C"),
            ],
        )
        assert flow1.graph_hash() != flow2.graph_hash()

    def test_graph_hash_stable_with_reordered_nodes(self):
        """Node order should not affect hash if semantics are the same."""
        flow1 = FlowIR(
            id="f1",
            name="test",
            nodes=[
                NodeIR(id="A", type="data-reader"),
                NodeIR(id="B", type="pandas-filter-rows"),
            ],
            edges=[EdgeIR(id="e1", source="A", target="B")],
        )
        flow2 = FlowIR(
            id="f2",
            name="test",
            nodes=[
                NodeIR(id="B", type="pandas-filter-rows"),
                NodeIR(id="A", type="data-reader"),
            ],
            edges=[EdgeIR(id="e1", source="A", target="B")],
        )
        # Hash should be the same since structure is identical
        assert flow1.graph_hash() == flow2.graph_hash()
