"""
Unified Graph IR - the core intermediate representation for the entire system.

All execution, compilation, versioning, and AI modifications operate on FlowIR.
React Flow is just a UI projection; FlowIR is the source of truth.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ResourceSpec:
    """Resource requirements for a node."""
    cpu: int = 1
    memory_mb: int = 1024
    gpu: int = 0


@dataclass
class CacheSpec:
    """Caching configuration for a node."""
    enabled: bool = False
    ttl_seconds: int = 0
    key: str = ""


@dataclass
class PortSchema:
    """Schema for a node input/output port."""
    name: str
    data_type: str  # "dataframe", "series", "json", "string", "number", "any"
    required: bool = True
    description: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "data_type": self.data_type,
            "required": self.required,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> PortSchema:
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class ParamSchema:
    """Schema for a node parameter."""
    name: str
    type: str  # "string", "number", "boolean", "select", "textarea", "json"
    required: bool = False
    default: Any = None
    options: List[str] = field(default_factory=list)
    description: str = ""

    def to_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {
            "name": self.name,
            "type": self.type,
            "required": self.required,
            "description": self.description,
        }
        if self.default is not None:
            d["default"] = self.default
        if self.options:
            d["options"] = self.options
        return d

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> ParamSchema:
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class NodeIR:
    """Intermediate representation of a graph node."""
    id: str
    type: str
    params: Dict[str, Any] = field(default_factory=dict)
    inputs: List[PortSchema] = field(default_factory=list)
    outputs: List[PortSchema] = field(default_factory=list)
    resources: ResourceSpec = field(default_factory=ResourceSpec)
    cache: CacheSpec = field(default_factory=CacheSpec)
    label: str = ""
    description: str = ""
    version: int = 1
    # UI-only fields preserved for roundtrip
    position: Optional[Dict[str, float]] = None
    extra_data: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {
            "id": self.id,
            "type": self.type,
            "params": self.params,
            "label": self.label,
            "description": self.description,
            "version": self.version,
            "inputs": [p.to_dict() for p in self.inputs],
            "outputs": [p.to_dict() for p in self.outputs],
            "resources": {"cpu": self.resources.cpu, "memory_mb": self.resources.memory_mb, "gpu": self.resources.gpu},
            "cache": {"enabled": self.cache.enabled, "ttl_seconds": self.cache.ttl_seconds, "key": self.cache.key},
        }
        if self.position is not None:
            d["position"] = self.position
        if self.extra_data:
            d["extra_data"] = self.extra_data
        return d

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> NodeIR:
        inputs = [PortSchema.from_dict(p) for p in d.get("inputs", [])]
        outputs = [PortSchema.from_dict(p) for p in d.get("outputs", [])]
        res = d.get("resources", {})
        cache = d.get("cache", {})
        return cls(
            id=d["id"],
            type=d["type"],
            params=d.get("params", {}),
            inputs=inputs,
            outputs=outputs,
            resources=ResourceSpec(**{k: v for k, v in res.items() if k in ResourceSpec.__dataclass_fields__}),
            cache=CacheSpec(**{k: v for k, v in cache.items() if k in CacheSpec.__dataclass_fields__}),
            label=d.get("label", ""),
            description=d.get("description", ""),
            version=d.get("version", 1),
            position=d.get("position"),
            extra_data=d.get("extra_data", {}),
        )

    def semantic_key(self) -> str:
        """A key for hash computation that captures node semantics (not id order)."""
        # Sort params by key for stable hashing
        sorted_params = json.dumps(self.params, sort_keys=True)
        return f"{self.type}:{sorted_params}"


@dataclass
class EdgeIR:
    """Intermediate representation of a graph edge."""
    id: str
    source: str
    target: str
    source_port: str = "data"
    target_port: str = "data"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "source": self.source,
            "target": self.target,
            "source_port": self.source_port,
            "target_port": self.target_port,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> EdgeIR:
        return cls(
            id=d["id"],
            source=d["source"],
            target=d["target"],
            source_port=d.get("source_port", "data"),
            target_port=d.get("target_port", "data"),
        )

    def semantic_key(self) -> str:
        return f"{self.source}:{self.source_port}->{self.target}:{self.target_port}"


@dataclass
class FlowIR:
    """Intermediate representation of a complete data flow graph."""
    id: str
    name: str = ""
    description: str = ""
    nodes: List[NodeIR] = field(default_factory=list)
    edges: List[EdgeIR] = field(default_factory=list)
    version: int = 1

    def get_node(self, node_id: str) -> Optional[NodeIR]:
        for n in self.nodes:
            if n.id == node_id:
                return n
        return None

    def get_successors(self, node_id: str) -> List[str]:
        """Get IDs of nodes that are direct successors."""
        return [e.target for e in self.edges if e.source == node_id]

    def get_predecessors(self, node_id: str) -> List[str]:
        """Get IDs of nodes that are direct predecessors."""
        return [e.source for e in self.edges if e.target == node_id]

    def get_edges_from(self, node_id: str) -> List[EdgeIR]:
        return [e for e in self.edges if e.source == node_id]

    def get_edges_to(self, node_id: str) -> List[EdgeIR]:
        return [e for e in self.edges if e.target == node_id]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "nodes": [n.to_dict() for n in self.nodes],
            "edges": [e.to_dict() for e in self.edges],
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> FlowIR:
        return cls(
            id=d["id"],
            name=d.get("name", ""),
            description=d.get("description", ""),
            version=d.get("version", 1),
            nodes=[NodeIR.from_dict(n) for n in d.get("nodes", [])],
            edges=[EdgeIR.from_dict(e) for e in d.get("edges", [])],
        )

    def to_react_flow(self) -> tuple:
        """Convert FlowIR to React Flow nodes and edges."""
        rf_nodes = []
        for n in self.nodes:
            node_data: Dict[str, Any] = {
                "type": n.type,
                "title": n.label or n.type,
                "desc": n.description,
            }
            # Merge params into data for React Flow compatibility
            node_data.update(n.params)
            # Preserve extra_data
            node_data.update(n.extra_data)

            rf_node: Dict[str, Any] = {
                "id": n.id,
                "type": "custom",
                "position": n.position or {"x": 0, "y": 0},
                "data": node_data,
            }
            rf_nodes.append(rf_node)

        rf_edges = []
        for e in self.edges:
            rf_edge: Dict[str, Any] = {
                "id": e.id,
                "source": e.source,
                "target": e.target,
            }
            if e.source_port != "data" or e.target_port != "data":
                rf_edge["sourceHandle"] = e.source_port
                rf_edge["targetHandle"] = e.target_port
            rf_edges.append(rf_edge)

        return rf_nodes, rf_edges

    @classmethod
    def from_react_flow(cls, rf_nodes: List[Dict], rf_edges: List[Dict], **kwargs) -> FlowIR:
        """Convert React Flow nodes/edges to FlowIR."""
        # Known non-param fields in React Flow node data
        NON_PARAM_KEYS = {"type", "title", "desc", "label", "description"}

        nodes = []
        for rf in rf_nodes:
            data = rf.get("data", {})
            node_type = data.get("type", rf.get("type", "unknown"))
            label = data.get("title", data.get("label", ""))
            description = data.get("desc", data.get("description", ""))

            # Extract params: everything in data that's not a known meta field
            params = {k: v for k, v in data.items() if k not in NON_PARAM_KEYS}

            node = NodeIR(
                id=rf["id"],
                type=node_type,
                params=params,
                label=label,
                description=description,
                position=rf.get("position"),
            )
            nodes.append(node)

        edges = []
        for re in rf_edges:
            edge = EdgeIR(
                id=re["id"],
                source=re["source"],
                target=re["target"],
                source_port=re.get("sourceHandle", re.get("source_port", "data")),
                target_port=re.get("targetHandle", re.get("target_port", "data")),
            )
            edges.append(edge)

        return cls(
            id=kwargs.get("id", "flow-from-rf"),
            name=kwargs.get("name", ""),
            nodes=nodes,
            edges=edges,
        )

    def graph_hash(self) -> str:
        """Compute a stable hash of the graph structure and semantics.

        The hash is order-independent: the same graph with nodes in different
        order produces the same hash.
        """
        # Sort node semantic keys for order independence
        node_keys = sorted(n.semantic_key() for n in self.nodes)
        # Sort edge semantic keys
        edge_keys = sorted(e.semantic_key() for e in self.edges)

        hash_input = json.dumps({"nodes": node_keys, "edges": edge_keys}, sort_keys=True)
        return hashlib.sha256(hash_input.encode()).hexdigest()[:16]
