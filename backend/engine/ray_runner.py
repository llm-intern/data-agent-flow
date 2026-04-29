"""
Ray Runner - executes FlowIR graphs using Ray for distributed execution.

When Ray is not available, falls back to ParallelRunner (ThreadPoolExecutor).
Supports multi-machine execution when Ray cluster is configured.
"""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import pandas as pd

from engine.ir import FlowIR
from engine.graph_analyzer import GraphAnalyzer
from engine.registry import get_registry
from engine.artifact_store import ArtifactStore, ArtifactRef
from engine.parallel_runner import ParallelRunner


@dataclass
class RunResult:
    """Result of a Ray flow execution."""
    success: bool
    node_outputs: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    execution_order: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    total_time_ms: float = 0
    node_times: Dict[str, float] = field(default_factory=dict)
    run_id: str = ""
    parallel_levels: List[List[str]] = field(default_factory=list)
    fallback_used: bool = False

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
            "fallback_used": self.fallback_used,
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


class RayRunner:
    """Execute a FlowIR graph using Ray for distributed execution.

    Falls back to ParallelRunner when Ray is not available.
    """

    def __init__(
        self,
        artifact_store: Optional[ArtifactStore] = None,
        address: Optional[str] = None,
    ):
        self.store = artifact_store or ArtifactStore()
        self.address = address
        self._ray = None

    def is_available(self) -> bool:
        """Check if Ray is available."""
        try:
            import ray
            return True
        except ImportError:
            return False

    def run(
        self,
        flow: FlowIR,
        inputs: Optional[Dict[str, Any]] = None,
        run_id: Optional[str] = None,
    ) -> RunResult:
        """Execute a flow graph using Ray or fallback to ParallelRunner."""
        run_id = run_id or f"run-{uuid.uuid4().hex[:8]}"
        inputs = inputs or {}

        if not self.is_available():
            # Fallback to ParallelRunner
            return self._run_with_fallback(flow, inputs, run_id)

        # Try Ray execution
        try:
            return self._run_with_ray(flow, inputs, run_id)
        except Exception as e:
            # If Ray fails, fallback
            return self._run_with_fallback(flow, inputs, run_id, error=str(e))

    def _run_with_ray(
        self,
        flow: FlowIR,
        inputs: Dict[str, Any],
        run_id: str,
    ) -> RunResult:
        """Execute using Ray remote tasks."""
        import ray

        if not ray.is_initialized():
            ray.init(address=self.address, ignore_reinit_error=True)

        start_time = time.time()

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

        @ray.remote
        def execute_node_remote(node_type: str, params: dict, input_data: list):
            """Remote function to execute a node."""
            executor = registry.get_executor(node_type)
            if executor is None:
                return {"error": f"No executor for {node_type}"}
            try:
                context = {"run_id": run_id}
                result = executor(params, input_data, context)
                return {"result": result}
            except Exception as e:
                return {"error": str(e)}

        for level in levels:
            level_node_ids = list(level)
            parallel_levels.append(level_node_ids)

            # Submit all nodes in this level as Ray tasks
            futures = {}
            for node_id in level_node_ids:
                node = flow.get_node(node_id)
                if node is None:
                    errors.append(f"Node not found: {node_id}")
                    continue

                # Check for injected input
                if node_id in inputs:
                    injected = inputs[node_id]
                    if isinstance(injected, pd.DataFrame):
                        ref = self.store.save(injected, run_id=run_id, node_id=node_id)
                        node_outputs[node_id] = {"output": injected, "artifact": ref}
                        execution_order.append(node_id)
                        continue

                # Collect inputs
                input_data = []
                for edge in flow.edges:
                    if edge.target == node_id:
                        src_output = node_outputs.get(edge.source, {})
                        if "output" in src_output:
                            input_data.append({"output": src_output["output"]})

                # Submit as Ray remote task
                future = execute_node_remote.remote(
                    node.type, dict(node.params), input_data
                )
                futures[future] = node_id

            # Collect results
            for future in list(futures.keys()):
                node_id = futures[future]
                node_start = time.time()
                try:
                    ray_result = ray.get(future)
                    node_time = (time.time() - node_start) * 1000
                    node_times[node_id] = round(node_time, 2)

                    if "error" in ray_result:
                        errors.append(ray_result["error"])
                        continue

                    result = ray_result["result"]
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
            fallback_used=False,
        )

    def _run_with_fallback(
        self,
        flow: FlowIR,
        inputs: Dict[str, Any],
        run_id: str,
        error: Optional[str] = None,
    ) -> RunResult:
        """Fallback to ParallelRunner when Ray is not available."""
        parallel_runner = ParallelRunner(artifact_store=self.store)
        result = parallel_runner.run(flow, inputs=inputs, run_id=run_id)

        # Convert ParallelRunner result to RayRunner result
        return RunResult(
            success=result.success,
            node_outputs=result.node_outputs,
            execution_order=result.execution_order,
            errors=result.errors + ([f"Ray fallback: {error}"] if error else []),
            total_time_ms=result.total_time_ms,
            node_times=result.node_times,
            run_id=result.run_id,
            parallel_levels=result.parallel_levels,
            fallback_used=True,
        )
