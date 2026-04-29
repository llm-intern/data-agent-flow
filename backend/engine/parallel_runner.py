"""
Parallel Runner - executes FlowIR graphs with parallel execution
of independent nodes at the same topological level.

Uses ThreadPoolExecutor to run nodes at the same topo level concurrently.
Falls back to sequential execution if max_workers=1.
"""
from __future__ import annotations

import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import pandas as pd

from engine.ir import FlowIR
from engine.graph_analyzer import GraphAnalyzer
from engine.registry import get_registry
from engine.artifact_store import ArtifactStore, ArtifactRef


@dataclass
class RunResult:
    """Result of a parallel flow execution."""
    success: bool
    node_outputs: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    execution_order: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    total_time_ms: float = 0
    node_times: Dict[str, float] = field(default_factory=dict)
    run_id: str = ""
    parallel_levels: List[List[str]] = field(default_factory=list)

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
            "parallel_levels": self.parallel_levels,
        }

    @staticmethod
    def _serialize_output(output: Dict[str, Any]) -> Dict[str, Any]:
        result = {}
        for key, val in output.items():
            if isinstance(val, ArtifactRef):
                result[key] = {"artifact": val.to_dict()}
            elif isinstance(val, pd.DataFrame):
                result[key] = {"preview": val.head(20).to_dict(orient="records")}
            else:
                result[key] = val
        return result


class ParallelRunner:
    """Execute a FlowIR graph with parallel execution at each topo level."""

    def __init__(
        self,
        artifact_store: Optional[ArtifactStore] = None,
        max_workers: Optional[int] = None,
    ):
        self.store = artifact_store or ArtifactStore()
        self.max_workers = max_workers

    def run(
        self,
        flow: FlowIR,
        inputs: Optional[Dict[str, Any]] = None,
        run_id: Optional[str] = None,
    ) -> RunResult:
        """Execute a flow graph with parallel execution of independent nodes.

        Args:
            flow: The FlowIR graph to execute
            inputs: Optional dict of node_id -> DataFrame to inject
            run_id: Optional run ID for artifact tracking

        Returns:
            RunResult with outputs, timing, parallel levels, and status
        """
        run_id = run_id or f"run-{uuid.uuid4().hex[:8]}"
        inputs = inputs or {}
        start_time = time.time()

        # Get topological levels
        try:
            levels = GraphAnalyzer.topo_levels(flow)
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
        parallel_levels: List[List[str]] = []

        for level in levels:
            level_node_ids = [nid for nid in level]
            parallel_levels.append(level_node_ids)

            if len(level_node_ids) == 1 or self.max_workers == 1:
                # Sequential execution
                for node_id in level_node_ids:
                    err = self._execute_node(
                        node_id, flow, inputs, registry,
                        node_outputs, execution_order, node_times, errors, run_id,
                    )
            else:
                # Parallel execution within the level
                max_w = self.max_workers or min(len(level_node_ids), 4)
                with ThreadPoolExecutor(max_workers=max_w) as pool:
                    futures = {}
                    for node_id in level_node_ids:
                        future = pool.submit(
                            self._execute_node,
                            node_id, flow, inputs, registry,
                            node_outputs, execution_order, node_times, errors, run_id,
                        )
                        futures[future] = node_id

                    for future in as_completed(futures):
                        try:
                            future.result()
                        except Exception as e:
                            node_id = futures[future]
                            errors.append(f"Node {node_id} failed: {e}")

        total_time = (time.time() - start_time) * 1000

        return RunResult(
            success=len(errors) == 0,
            node_outputs=node_outputs,
            execution_order=execution_order,
            errors=errors,
            total_time_ms=round(total_time, 2),
            node_times=node_times,
            run_id=run_id,
            parallel_levels=parallel_levels,
        )

    def _execute_node(
        self,
        node_id: str,
        flow: FlowIR,
        inputs: Dict[str, Any],
        registry: Any,
        node_outputs: Dict[str, Dict[str, Any]],
        execution_order: List[str],
        node_times: Dict[str, float],
        errors: List[str],
        run_id: str,
    ) -> Optional[str]:
        """Execute a single node. Returns error string or None."""
        node = flow.get_node(node_id)
        if node is None:
            errors.append(f"Node not found: {node_id}")
            return f"Node not found: {node_id}"

        # Check for injected input
        if node_id in inputs:
            injected = inputs[node_id]
            if isinstance(injected, pd.DataFrame):
                ref = self.store.save(injected, run_id=run_id, node_id=node_id)
                node_outputs[node_id] = {"output": injected, "artifact": ref}
                execution_order.append(node_id)
                return None

        # Get executor
        executor = registry.get_executor(node.type)
        if executor is None:
            errors.append(f"No executor for node type: {node.type}")
            return f"No executor for node type: {node.type}"

        # Collect inputs from predecessors
        input_data = []
        for edge in flow.edges:
            if edge.target == node_id:
                src_output = node_outputs.get(edge.source, {})
                if "output" in src_output:
                    input_data.append({"output": src_output["output"]})

        # Execute
        node_start = time.time()
        try:
            context = {"run_id": run_id, "node_id": node_id}
            result = executor(node.params, input_data, context)
            node_time = (time.time() - node_start) * 1000
            node_times[node_id] = round(node_time, 2)

            output_df = result.get("output")
            if isinstance(output_df, pd.DataFrame):
                ref = self.store.save(output_df, run_id=run_id, node_id=node_id)
                node_outputs[node_id] = {"output": output_df, "artifact": ref}
            else:
                node_outputs[node_id] = result

            execution_order.append(node_id)
            return None

        except Exception as e:
            node_time = (time.time() - node_start) * 1000
            node_times[node_id] = round(node_time, 2)
            errors.append(f"Node {node_id} ({node.type}) failed: {e}")
            return f"Node {node_id} failed: {e}"
