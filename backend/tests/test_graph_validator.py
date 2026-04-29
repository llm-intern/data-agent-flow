"""Tests for Graph Validator."""
import pytest
from engine.ir import NodeIR, EdgeIR, FlowIR, PortSchema
from engine.graph_validator import GraphValidator, ValidationError


def _make_valid_flow():
    """Create a simple valid flow: reader -> filter -> viewer."""
    return FlowIR(
        id="f1", name="test",
        nodes=[
            NodeIR(id="n1", type="data-reader",
                   outputs=[PortSchema(name="data", data_type="dataframe")],
                   params={"sourceType": "csv", "filePath": "/data/test.csv"}),
            NodeIR(id="n2", type="pandas-filter-rows",
                   inputs=[PortSchema(name="data", data_type="dataframe")],
                   outputs=[PortSchema(name="data", data_type="dataframe")],
                   params={"field": "age", "operator": ">", "value": "30"}),
            NodeIR(id="n3", type="json-viewer",
                   inputs=[PortSchema(name="data", data_type="dataframe")]),
        ],
        edges=[
            EdgeIR(id="e1", source="n1", target="n2"),
            EdgeIR(id="e2", source="n2", target="n3"),
        ],
    )


class TestGraphValidator:
    def test_valid_flow_passes(self):
        flow = _make_valid_flow()
        errors = GraphValidator.validate(flow)
        assert errors == []

    def test_unknown_node_type_fails(self):
        flow = FlowIR(
            id="f1", name="test",
            nodes=[NodeIR(id="n1", type="nonexistent-type")],
            edges=[],
        )
        errors = GraphValidator.validate(flow)
        assert any("unknown node type" in e.message.lower() for e in errors)

    def test_missing_required_param_fails(self):
        """Register a test node with a required param, then validate a flow missing it."""
        from engine.registry import get_registry
        registry = get_registry()
        registry._nodes["test-required-param-node"] = {
            "type": "test-required-param-node",
            "category": "test",
            "label": "Test Required Param",
            "inputs": [],
            "outputs": [],
            "params": [
                {"name": "required_field", "type": "text", "required": True, "description": "A required field"},
            ],
        }
        try:
            flow = FlowIR(
                id="f1", name="test",
                nodes=[NodeIR(id="n1", type="test-required-param-node",
                              params={})],  # missing required param
                edges=[],
            )
            errors = GraphValidator.validate(flow)
            assert any("required" in e.message.lower() or "param" in e.message.lower() for e in errors)
        finally:
            del registry._nodes["test-required-param-node"]

    def test_edge_to_nonexistent_node_fails(self):
        flow = FlowIR(
            id="f1", name="test",
            nodes=[NodeIR(id="n1", type="data-reader")],
            edges=[EdgeIR(id="e1", source="n1", target="n99")],
        )
        errors = GraphValidator.validate(flow)
        assert any("not found" in e.message.lower() or "does not exist" in e.message.lower() for e in errors)

    def test_edge_from_nonexistent_node_fails(self):
        flow = FlowIR(
            id="f1", name="test",
            nodes=[NodeIR(id="n1", type="data-reader")],
            edges=[EdgeIR(id="e1", source="n99", target="n1")],
        )
        errors = GraphValidator.validate(flow)
        assert any("not found" in e.message.lower() or "does not exist" in e.message.lower() for e in errors)

    def test_cycle_detected(self):
        flow = FlowIR(
            id="f1", name="test",
            nodes=[
                NodeIR(id="n1", type="data-reader"),
                NodeIR(id="n2", type="pandas-filter-rows"),
            ],
            edges=[
                EdgeIR(id="e1", source="n1", target="n2"),
                EdgeIR(id="e2", source="n2", target="n1"),
            ],
        )
        errors = GraphValidator.validate(flow)
        assert any("cycle" in e.message.lower() for e in errors)

    def test_incompatible_port_types(self):
        """Connecting a 'string' output to a 'dataframe' input should fail."""
        flow = FlowIR(
            id="f1", name="test",
            nodes=[
                NodeIR(id="n1", type="data-reader",
                       outputs=[PortSchema(name="data", data_type="string")]),
                NodeIR(id="n2", type="pandas-filter-rows",
                       inputs=[PortSchema(name="data", data_type="dataframe")]),
            ],
            edges=[EdgeIR(id="e1", source="n1", target="n2")],
        )
        errors = GraphValidator.validate(flow)
        assert any("incompatible" in e.message.lower() or "type" in e.message.lower() for e in errors)

    def test_compatible_port_types_pass(self):
        flow = FlowIR(
            id="f1", name="test",
            nodes=[
                NodeIR(id="n1", type="data-reader",
                       outputs=[PortSchema(name="data", data_type="dataframe")]),
                NodeIR(id="n2", type="pandas-filter-rows",
                       inputs=[PortSchema(name="data", data_type="dataframe")]),
            ],
            edges=[EdgeIR(id="e1", source="n1", target="n2")],
        )
        errors = GraphValidator.validate(flow)
        assert errors == []

    def test_any_port_type_is_compatible(self):
        """'any' data_type should be compatible with everything."""
        flow = FlowIR(
            id="f1", name="test",
            nodes=[
                NodeIR(id="n1", type="data-reader",
                       outputs=[PortSchema(name="data", data_type="any")]),
                NodeIR(id="n2", type="pandas-filter-rows",
                       inputs=[PortSchema(name="data", data_type="dataframe")]),
            ],
            edges=[EdgeIR(id="e1", source="n1", target="n2")],
        )
        errors = GraphValidator.validate(flow)
        assert errors == []

    def test_duplicate_edge_id_fails(self):
        flow = FlowIR(
            id="f1", name="test",
            nodes=[
                NodeIR(id="n1", type="data-reader"),
                NodeIR(id="n2", type="json-viewer"),
            ],
            edges=[
                EdgeIR(id="e1", source="n1", target="n2"),
                EdgeIR(id="e1", source="n2", target="n1"),  # duplicate id
            ],
        )
        errors = GraphValidator.validate(flow)
        assert any("duplicate" in e.message.lower() for e in errors)

    def test_duplicate_node_id_fails(self):
        flow = FlowIR(
            id="f1", name="test",
            nodes=[
                NodeIR(id="n1", type="data-reader"),
                NodeIR(id="n1", type="json-viewer"),  # duplicate id
            ],
            edges=[],
        )
        errors = GraphValidator.validate(flow)
        assert any("duplicate" in e.message.lower() for e in errors)
