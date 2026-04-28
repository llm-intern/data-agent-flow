"""
Node Registry - metadata-driven node registration.

Nodes are registered with their type, category, label, I/O schemas,
parameter schemas, executor function, version, and resource defaults.
The registry is the single source of truth for what nodes exist and
how they should be rendered and executed.
"""
from __future__ import annotations

import threading
from typing import Any, Callable, Dict, List, Optional

from engine.ir import PortSchema, ParamSchema


# Global registry singleton
_global_registry: Optional[NodeRegistry] = None
_registry_lock = threading.Lock()


class NodeRegistry:
    """Registry of node types with metadata and executors."""

    def __init__(self):
        self._nodes: Dict[str, Dict[str, Any]] = {}
        self._executors: Dict[str, Callable] = {}

    def register(
        self,
        type: str,
        category: str,
        label: str,
        executor: Callable,
        description: str = "",
        inputs: Optional[List[PortSchema]] = None,
        outputs: Optional[List[PortSchema]] = None,
        params: Optional[List[ParamSchema]] = None,
        version: int = 1,
        resource_defaults: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Register a node type.

        Raises ValueError if the type is already registered.
        """
        if type in self._nodes:
            raise ValueError(f"Node type '{type}' is already registered")

        self._nodes[type] = {
            "type": type,
            "category": category,
            "label": label,
            "description": description,
            "inputs": [p.to_dict() for p in (inputs or [])],
            "outputs": [p.to_dict() for p in (outputs or [])],
            "params": [p.to_dict() for p in (params or [])],
            "version": version,
            "resource_defaults": resource_defaults or {"cpu": 1, "memory_mb": 1024},
        }
        self._executors[type] = executor

    def get_node(self, node_type: str) -> Optional[Dict[str, Any]]:
        """Get metadata for a node type. Returns None if not found."""
        return self._nodes.get(node_type)

    def get_executor(self, node_type: str) -> Optional[Callable]:
        """Get the executor function for a node type."""
        return self._executors.get(node_type)

    def list_nodes(self) -> List[Dict[str, Any]]:
        """List all registered node metadata."""
        return list(self._nodes.values())

    def list_nodes_by_category(self) -> Dict[str, List[Dict[str, Any]]]:
        """List nodes grouped by category."""
        by_cat: Dict[str, List[Dict[str, Any]]] = {}
        for info in self._nodes.values():
            cat = info["category"]
            if cat not in by_cat:
                by_cat[cat] = []
            by_cat[cat].append(info)
        return by_cat

    def has_node(self, node_type: str) -> bool:
        """Check if a node type is registered."""
        return node_type in self._nodes


def register_node(
    type: str,
    category: str,
    label: str,
    inputs: Optional[List[PortSchema]] = None,
    outputs: Optional[List[PortSchema]] = None,
    params: Optional[List[ParamSchema]] = None,
    description: str = "",
    version: int = 1,
    resource_defaults: Optional[Dict[str, Any]] = None,
    registry: Optional[NodeRegistry] = None,
):
    """Decorator to register a node executor function.

    Usage:
        @register_node(type="pandas-filter", category="pandas", label="Filter", ...)
        def execute_filter(params, inputs, context):
            ...
    """
    def decorator(func: Callable) -> Callable:
        reg = registry or get_registry()
        reg.register(
            type=type,
            category=category,
            label=label,
            executor=func,
            description=description,
            inputs=inputs,
            outputs=outputs,
            params=params,
            version=version,
            resource_defaults=resource_defaults,
        )
        return func
    return decorator


def get_registry() -> NodeRegistry:
    """Get the global node registry, initializing built-in nodes if needed."""
    global _global_registry
    with _registry_lock:
        if _global_registry is None:
            _global_registry = NodeRegistry()
            _register_builtin_nodes(_global_registry)
    return _global_registry


def _register_builtin_nodes(registry: NodeRegistry) -> None:
    """Register all built-in node types from the existing schema and executor registries."""
    # Import all node modules to trigger registration
    import engine.node_executors
    import engine.nodes_pandas
    import engine.nodes_numpy
    import engine.nodes_streamlit
    import engine.nodes_openai
    import engine.nodes_polars
    import engine.nodes_datasets

    from engine.schemas import _SCHEMA_REGISTRY
    from engine.node_executors import _NODE_REGISTRY

    for node_type, schema in _SCHEMA_REGISTRY.items():
        executor = _NODE_REGISTRY.get(node_type)
        if executor is None:
            continue

        # Convert pydantic PortSchema to our PortSchema
        input_ports = []
        for p in schema.inputs:
            input_ports.append(PortSchema(
                name=p.name,
                data_type=p.data_type,
                required=True,
                description=p.description,
            ))

        output_ports = []
        for p in schema.outputs:
            output_ports.append(PortSchema(
                name=p.name,
                data_type=p.data_type,
                required=True,
                description=p.description,
            ))

        # Convert pydantic ParamSchema to our ParamSchema
        param_defs = []
        for p in schema.params:
            param_defs.append(ParamSchema(
                name=p.name,
                type=p.type,
                required=False,
                default=p.default,
                options=p.options,
                description=p.description,
            ))

        # Wrap the old executor to accept (params, inputs, context)
        old_executor = executor
        def wrapped_executor(params, inputs, context, _old=old_executor):
            # Convert inputs from list to old format
            old_inputs = inputs if isinstance(inputs, list) else []
            return _old(params, old_inputs)

        registry.register(
            type=node_type,
            category=schema.category,
            label=schema.label,
            description=schema.label,
            inputs=input_ports,
            outputs=output_ports,
            params=param_defs,
            version=1,
            resource_defaults={"cpu": 1, "memory_mb": 1024},
            executor=wrapped_executor,
        )
