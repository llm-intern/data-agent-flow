"""
Local Runner - executes FlowIR graphs locally in topological order.

Each node's output is stored as an artifact via ArtifactStore.
Node executors are looked up from the registry.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import pandas as pd

from engine.ir import FlowIR
from engine.graph_analyzer import GraphAnalyzer
from engine.registry import get_registry
from engine.artifact_store import ArtifactStore, ArtifactRef


@dataclass
class RunResult:
    """Result of running a flow graph."""
    success: bool
    node_outputs: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    execution_order: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    total_time_ms: float = 0
    node_times: Dict[str, float] = field(default_factory=dict)
    run_id: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "node_outputs": {
                nid: self._serialize_output(out)
                for nid, out in self.node_outputs.items()
            },
            "execution_order": self.execution_order,
            "errors": self.errors,
            "total_time_ms": self.total_time_ms,
            "node_times": self.node_times,
            "run_id": self.run_id,
        }

    @staticmethod
    def _serialize_output(output: Dict[str, Any]) -> Dict[str, Any]:
        """Serialize node output for API response."""
        result = {}
        for key, val in output.items():
            if isinstance(val, ArtifactRef):
                result[key] = {"artifact": val.to_dict()}
            elif isinstance(val, pd.DataFrame):
                result[key] = {"preview": val.head(20).to_dict(orient="records")}
            else:
                result[key] = val
        return result


class LocalRunner:
    """Execute a FlowIR graph locally in topological order."""

    def __init__(self, artifact_store: Optional[ArtifactStore] = None):
        self.store = artifact_store or ArtifactStore()

    def run(
        self,
        flow: FlowIR,
        inputs: Optional[Dict[str, Any]] = None,
        run_id: Optional[str] = None,
    ) -> RunResult:
        """Execute a flow graph.

        Args:
            flow: The FlowIR graph to execute
            inputs: Optional dict of node_id -> DataFrame to inject as inputs
            run_id: Optional run ID for artifact tracking

        Returns:
            RunResult with outputs, timing, and status
        """
        import uuid
        run_id = run_id or f"run-{uuid.uuid4().hex[:8]}"
        inputs = inputs or {}
        start_time = time.time()

        # Get topological order
        try:
            topo_order = GraphAnalyzer.topo_sort(flow)
        except ValueError as e:
            return RunResult(
                success=False,
                errors=[f"Cannot sort graph: {e}"],
                run_id=run_id,
            )

        registry = get_registry()
        node_outputs: Dict[str, Dict[str, Any]] = {}
        execution_order: List[str] = []
        node_times: Dict[str, float] = {}
        errors: List[str] = []

        for node_id in topo_order:
            node = flow.get_node(node_id)
            if node is None:
                errors.append(f"Node not found: {node_id}")
                continue

            # Check if this node has injected input
            if node_id in inputs:
                injected = inputs[node_id]
                if isinstance(injected, pd.DataFrame):
                    ref = self.store.save(injected, run_id=run_id, node_id=node_id)
                    node_outputs[node_id] = {"output": injected, "artifact": ref}
                    execution_order.append(node_id)
                    continue

            # Get executor from registry
            executor = registry.get_executor(node.type)
            if executor is None:
                errors.append(f"No executor for node type: {node.type}")
                continue

            # Collect inputs from predecessor nodes
            input_data = []
            for edge in flow.edges:
                if edge.target == node_id:
                    src_output = node_outputs.get(edge.source, {})
                    if "output" in src_output:
                        input_data.append({"output": src_output["output"]})

            # Execute the node
            node_start = time.time()
            try:
                context = {"run_id": run_id, "node_id": node_id}
                result = executor(node.params, input_data, context)
                node_time = (time.time() - node_start) * 1000
                node_times[node_id] = round(node_time, 2)

                # Store output as artifact if it's a DataFrame
                output_df = result.get("output")
                if isinstance(output_df, pd.DataFrame):
                    ref = self.store.save(output_df, run_id=run_id, node_id=node_id)
                    node_outputs[node_id] = {"output": output_df, "artifact": ref}
                else:
                    node_outputs[node_id] = result

                execution_order.append(node_id)

            except Exception as e:
                node_time = (time.time() - node_start) * 1000
                node_times[node_id] = round(node_time, 2)
                errors.append(f"Node {node_id} ({node.type}) failed: {e}")
                # Continue with other nodes if possible

        total_time = (time.time() - start_time) * 1000

        return RunResult(
            success=len(errors) == 0,
            node_outputs=node_outputs,
            execution_order=execution_order,
            errors=errors,
            total_time_ms=round(total_time, 2),
            node_times=node_times,
            run_id=run_id,
        )
