"""Tests for Node Registry - metadata-driven node registration."""
import pytest
from engine.registry import NodeRegistry, register_node, get_registry
from engine.ir import PortSchema, ParamSchema


class TestNodeRegistry:
    def setup_method(self):
        """Create a fresh registry for each test."""
        self.registry = NodeRegistry()

    def test_register_and_query_node(self):
        """Register a node and query it back."""
        @register_node(
            type="test-reader",
            category="test",
            label="Test Reader",
            inputs=[PortSchema(name="data", data_type="dataframe")],
            outputs=[PortSchema(name="data", data_type="dataframe")],
            params=[ParamSchema(name="path", type="string", required=True)],
            registry=self.registry,
        )
        def execute_test_reader(params, inputs, context):
            return {"data": []}

        info = self.registry.get_node("test-reader")
        assert info is not None
        assert info["type"] == "test-reader"
        assert info["category"] == "test"
        assert info["label"] == "Test Reader"
        assert len(info["inputs"]) == 1
        assert len(info["outputs"]) == 1
        assert len(info["params"]) == 1

    def test_register_multiple_nodes(self):
        """Register multiple nodes and list them."""
        @register_node(
            type="node-a", category="cat1", label="A",
            registry=self.registry,
        )
        def exec_a(params, inputs, context):
            return {}

        @register_node(
            type="node-b", category="cat2", label="B",
            registry=self.registry,
        )
        def exec_b(params, inputs, context):
            return {}

        nodes = self.registry.list_nodes()
        types = [n["type"] for n in nodes]
        assert "node-a" in types
        assert "node-b" in types

    def test_duplicate_registration_raises(self):
        """Registering the same type twice should raise an error."""
        @register_node(
            type="dup-node", category="test", label="Dup",
            registry=self.registry,
        )
        def exec_dup(params, inputs, context):
            return {}

        with pytest.raises(ValueError, match="already registered"):
            @register_node(
                type="dup-node", category="test", label="Dup2",
                registry=self.registry,
            )
            def exec_dup2(params, inputs, context):
                return {}

    def test_node_schema_json_serializable(self):
        """Node schema should be JSON serializable."""
        @register_node(
            type="json-test",
            category="test",
            label="JSON Test",
            inputs=[PortSchema(name="data", data_type="dataframe")],
            outputs=[PortSchema(name="out", data_type="dataframe")],
            params=[
                ParamSchema(name="field", type="string", required=True),
                ParamSchema(name="op", type="select", options=["==", "!=", ">"]),
                ParamSchema(name="limit", type="number", default=10),
            ],
            registry=self.registry,
        )
        def exec_json(params, inputs, context):
            return {}

        info = self.registry.get_node("json-test")
        import json
        serialized = json.dumps(info)
        assert "json-test" in serialized
        parsed = json.loads(serialized)
        assert parsed["type"] == "json-test"

    def test_param_required_default_options(self):
        """Verify param required/default/options are correctly stored."""
        @register_node(
            type="param-test",
            category="test",
            label="Param Test",
            params=[
                ParamSchema(name="required_field", type="string", required=True),
                ParamSchema(name="optional_field", type="string", required=False, default="hello"),
                ParamSchema(name="select_field", type="select", options=["a", "b", "c"]),
            ],
            registry=self.registry,
        )
        def exec_param(params, inputs, context):
            return {}

        info = self.registry.get_node("param-test")
        params = {p["name"]: p for p in info["params"]}

        assert params["required_field"]["required"] is True
        assert params["optional_field"]["required"] is False
        assert params["optional_field"]["default"] == "hello"
        assert params["select_field"]["options"] == ["a", "b", "c"]

    def test_nonexistent_node_returns_none(self):
        """Querying a non-existent node type returns None."""
        assert self.registry.get_node("nonexistent") is None

    def test_list_nodes_by_category(self):
        """List nodes grouped by category."""
        @register_node(type="cat-a-1", category="alpha", label="A1", registry=self.registry)
        def exec_a1(params, inputs, context): return {}

        @register_node(type="cat-a-2", category="alpha", label="A2", registry=self.registry)
        def exec_a2(params, inputs, context): return {}

        @register_node(type="cat-b-1", category="beta", label="B1", registry=self.registry)
        def exec_b1(params, inputs, context): return {}

        by_cat = self.registry.list_nodes_by_category()
        assert "alpha" in by_cat
        assert "beta" in by_cat
        assert len(by_cat["alpha"]) == 2
        assert len(by_cat["beta"]) == 1

    def test_executor_stored_and_callable(self):
        """The executor function should be stored and callable."""
        @register_node(
            type="exec-test",
            category="test",
            label="Exec Test",
            registry=self.registry,
        )
        def my_executor(params, inputs, context):
            return {"result": params["x"] * 2}

        executor = self.registry.get_executor("exec-test")
        assert executor is not None
        result = executor({"x": 5}, {}, {})
        assert result == {"result": 10}

    def test_node_version(self):
        """Node version should be stored."""
        @register_node(
            type="versioned-node",
            category="test",
            label="Versioned",
            version=3,
            registry=self.registry,
        )
        def exec_v(params, inputs, context):
            return {}

        info = self.registry.get_node("versioned-node")
        assert info["version"] == 3

    def test_resource_defaults(self):
        """Resource defaults should be stored in node info."""
        @register_node(
            type="resource-node",
            category="test",
            label="Resource",
            resource_defaults={"cpu": 4, "memory_mb": 8192},
            registry=self.registry,
        )
        def exec_r(params, inputs, context):
            return {}

        info = self.registry.get_node("resource-node")
        assert info["resource_defaults"]["cpu"] == 4
        assert info["resource_defaults"]["memory_mb"] == 8192


class TestGlobalRegistry:
    """Test the global registry and built-in nodes."""

    def test_global_registry_has_builtin_nodes(self):
        """Global registry should contain the built-in node types."""
        reg = get_registry()
        nodes = reg.list_nodes()
        types = [n["type"] for n in nodes]
        # Should have at least the core node types
        assert "data-reader" in types
        assert "pandas-filter-rows" in types

    def test_global_registry_query(self):
        """Query a specific built-in node."""
        reg = get_registry()
        info = reg.get_node("data-reader")
        assert info is not None
        assert info["type"] == "data-reader"
