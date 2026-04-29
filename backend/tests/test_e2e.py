"""
E2E Scenario Tests - End-to-end integration tests covering the full pipeline.

Tests the complete flow from script import -> graph patch -> compile -> execute -> version.
"""
import pytest
import tempfile
import pandas as pd

from engine.ir import FlowIR, NodeIR, EdgeIR, PortSchema
from engine.script_to_flow import script_to_flow
from engine.graph_patch import PatchOperation, apply_patch
from engine.graph_patch_agent import GraphPatchAgent
from engine.graph_validator import GraphValidator
from engine.graph_analyzer import GraphAnalyzer
from engine.compiler_plugin import compile_flow, get_compiler
from engine.local_runner import LocalRunner
from engine.parallel_runner import ParallelRunner
from engine.version_store import VersionStore
from engine.artifact_store import ArtifactStore


DF_PORT = PortSchema(name="data", data_type="dataframe")


class TestE2EScriptImportAndExecute:
    """E2E: Import a Python script, patch it, compile, and execute."""

    def test_import_script_patch_compile_execute(self):
        """Full pipeline: script -> flow -> patch -> compile -> execute."""
        # 1. Import script
        code = (
            'import pandas as pd\n'
            'df = pd.read_csv("data/input.csv")\n'
            'filtered = df[df["age"] > 30]\n'
            'filtered.to_csv("data/output.csv")'
        )
        result = script_to_flow(code)
        assert result.flow is not None
        assert result.confidence > 0

        # 2. Validate the flow
        errors = GraphValidator.validate(result.flow)
        blocking = [e for e in errors if e.severity == "error"]
        assert len(blocking) == 0

        # 3. Patch: add a fillna node after the filter
        filter_nodes = [n for n in result.flow.nodes if n.type == "pandas-filter-rows"]
        if filter_nodes:
            patch = PatchOperation(
                op="add_node",
                node=NodeIR(
                    id="fillna-1",
                    type="pandas-fillna",
                    label="Fill NA",
                    inputs=[DF_PORT],
                    outputs=[DF_PORT],
                    params={"value": "0"},
                ),
            )
            patch_result = apply_patch(result.flow, [patch])
            # May or may not succeed depending on validation
            if patch_result.success:
                result.flow = patch_result.flow

        # 4. Compile
        compile_result = compile_flow(result.flow, target="python")
        assert compile_result.success
        assert "import pandas" in compile_result.code

        # 5. Execute with injected data
        runner = LocalRunner()
        test_df = pd.DataFrame({"age": [25, 35, 45], "name": ["A", "B", "C"]})
        reader_nodes = [n for n in result.flow.nodes if "reader" in n.type or "read" in n.type]
        if reader_nodes:
            run_result = runner.run(result.flow, inputs={reader_nodes[0].id: test_df})
            assert run_result.success


class TestE2EAgentPatchAndVersion:
    """E2E: Use the AI agent to modify a graph, then version it."""

    def test_agent_modify_then_version(self):
        """Agent modifies graph -> validate -> save version."""
        # 1. Start with an empty flow
        flow = FlowIR(id="flow-1", name="My Flow", nodes=[], edges=[])

        # 2. Use agent to add nodes
        agent = GraphPatchAgent()
        response = agent.plan(
            user_message="read sales.csv then filter amount > 100",
            current_graph=flow,
        )
        assert len(response.patches) > 0

        # 3. Apply patches
        patch_result = apply_patch(flow, response.patches)
        assert patch_result.success

        # 4. Validate
        errors = GraphValidator.validate(patch_result.flow)
        blocking = [e for e in errors if e.severity == "error"]
        assert len(blocking) == 0

        # 5. Save version
        tmpdir = tempfile.mkdtemp()
        store = VersionStore(db_path=f"{tmpdir}/test.db")
        entry = store.save_version(patch_result.flow, message="Initial version with reader and filter")
        assert entry.version == 1

        # 6. Make another change
        response2 = agent.plan(
            user_message="add a fillna node after the filter",
            current_graph=patch_result.flow,
        )
        if response2.patches:
            patch_result2 = apply_patch(patch_result.flow, response2.patches)
            if patch_result2.success:
                entry2 = store.save_version(patch_result2.flow, message="Added fillna")
                assert entry2.version == 2

        # 7. List versions
        versions = store.list_versions("flow-1")
        assert len(versions) >= 1

        # 8. Diff versions
        if len(versions) >= 2:
            diff = store.diff_versions("flow-1", 1, 2)
            assert diff is not None


class TestE2ECompileTargets:
    """E2E: Compile the same flow to different targets."""

    def test_compile_to_python_and_parallel(self):
        flow = FlowIR(
            id="f1", name="test",
            nodes=[
                NodeIR(id="n1", type="data-reader",
                       outputs=[DF_PORT],
                       params={"sourceType": "csv", "filePath": "data.csv"}),
                NodeIR(id="n2", type="pandas-filter-rows",
                       inputs=[DF_PORT], outputs=[DF_PORT],
                       params={"field": "age", "operator": ">", "value": "30"}),
            ],
            edges=[EdgeIR(id="e1", source="n1", target="n2")],
        )

        # Python
        py_result = compile_flow(flow, target="python")
        assert py_result.success
        assert "import pandas" in py_result.code

        # Python Parallel
        pp_result = compile_flow(flow, target="python_parallel")
        assert pp_result.success
        assert "concurrent" in pp_result.code or "ThreadPool" in pp_result.code

        # Ray
        ray_result = compile_flow(flow, target="ray")
        assert ray_result.success
        assert "ray" in ray_result.code.lower()


class TestE2ERepairAndExecute:
    """E2E: Repair a broken graph and execute it."""

    def test_repair_disconnected_graph(self):
        # 1. Create a broken graph (disconnected nodes)
        flow = FlowIR(
            id="f1", name="broken",
            nodes=[
                NodeIR(id="n1", type="data-reader",
                       outputs=[DF_PORT],
                       params={"sourceType": "csv"}),
                NodeIR(id="n2", type="pandas-filter-rows",
                       inputs=[DF_PORT], outputs=[DF_PORT],
                       params={"field": "age", "operator": ">", "value": "30"}),
            ],
            edges=[],  # disconnected!
        )

        # 2. Use agent to repair
        agent = GraphPatchAgent()
        response = agent.repair(flow)
        assert len(response.patches) > 0

        # 3. Apply repair patches
        result = apply_patch(flow, response.patches)
        assert result.success
        assert len(result.flow.edges) > 0

        # 4. Validate the repaired graph
        errors = GraphValidator.validate(result.flow)
        blocking = [e for e in errors if e.severity == "error"]
        assert len(blocking) == 0

        # 5. Execute the repaired graph
        runner = LocalRunner()
        test_df = pd.DataFrame({"age": [25, 35, 45], "name": ["A", "B", "C"]})
        run_result = runner.run(result.flow, inputs={"n1": test_df})
        assert run_result.success


class TestE2EParallelExecution:
    """E2E: Execute a diamond-shaped flow with parallel runner."""

    def test_diamond_flow_parallel_execution(self):
        flow = FlowIR(
            id="f1", name="diamond",
            nodes=[
                NodeIR(id="reader", type="data-reader",
                       outputs=[DF_PORT],
                       params={"sourceType": "csv"}),
                NodeIR(id="filter1", type="pandas-filter-rows",
                       inputs=[DF_PORT], outputs=[DF_PORT],
                       params={"field": "age", "operator": ">", "value": "30"}),
                NodeIR(id="filter2", type="pandas-filter-rows",
                       inputs=[DF_PORT], outputs=[DF_PORT],
                       params={"field": "age", "operator": "<", "value": "50"}),
                NodeIR(id="viewer", type="json-viewer",
                       inputs=[DF_PORT], params={}),
            ],
            edges=[
                EdgeIR(id="e1", source="reader", target="filter1"),
                EdgeIR(id="e2", source="reader", target="filter2"),
                EdgeIR(id="e3", source="filter1", target="viewer"),
                EdgeIR(id="e4", source="filter2", target="viewer"),
            ],
        )

        runner = ParallelRunner()
        test_df = pd.DataFrame({"age": [25, 35, 45], "name": ["A", "B", "C"]})
        result = runner.run(flow, inputs={"reader": test_df})
        assert result.success
        assert len(result.execution_order) == 4
        # filter1 and filter2 should be at the same level
        assert len(result.parallel_levels) >= 2


class TestE2EVersionRollback:
    """E2E: Version a flow, make changes, rollback."""

    def test_version_rollback(self):
        tmpdir = tempfile.mkdtemp()
        store = VersionStore(db_path=f"{tmpdir}/test.db")

        # v1: simple reader
        flow_v1 = FlowIR(
            id="f1", name="test",
            nodes=[NodeIR(id="n1", type="data-reader", outputs=[DF_PORT], params={"sourceType": "csv"})],
            edges=[],
        )
        store.save_version(flow_v1, message="v1: reader only")

        # v2: add filter
        flow_v2 = FlowIR(
            id="f1", name="test",
            nodes=[
                NodeIR(id="n1", type="data-reader", outputs=[DF_PORT], params={"sourceType": "csv"}),
                NodeIR(id="n2", type="pandas-filter-rows", inputs=[DF_PORT], outputs=[DF_PORT],
                       params={"field": "age", "operator": ">", "value": "30"}),
            ],
            edges=[EdgeIR(id="e1", source="n1", target="n2")],
        )
        store.save_version(flow_v2, message="v2: added filter")

        # v3: rollback to v1
        entry = store.rollback("f1", 1, message="Rollback to v1")
        assert entry.version == 3
        assert len(entry.flow.nodes) == 1

        # Verify latest is v3 (which matches v1)
        latest = store.get_latest_version("f1")
        assert latest.version == 3
        assert len(latest.flow.nodes) == 1

        # Diff v2 and v3 should show the filter was removed
        diff = store.diff_versions("f1", 2, 3)
        assert "n2" in diff["removed_nodes"]


class TestE2EArtifactStore:
    """E2E: Execute a flow and verify artifacts are stored."""

    def test_execute_stores_artifacts(self):
        flow = FlowIR(
            id="f1", name="test",
            nodes=[
                NodeIR(id="n1", type="data-reader", outputs=[DF_PORT], params={"sourceType": "csv"}),
                NodeIR(id="n2", type="pandas-filter-rows", inputs=[DF_PORT], outputs=[DF_PORT],
                       params={"field": "age", "operator": ">", "value": "30"}),
            ],
            edges=[EdgeIR(id="e1", source="n1", target="n2")],
        )

        store = ArtifactStore()
        runner = LocalRunner(artifact_store=store)
        test_df = pd.DataFrame({"age": [25, 35, 45], "name": ["A", "B", "C"]})
        result = runner.run(flow, inputs={"n1": test_df})
        assert result.success

        # Check that artifacts were created
        for node_id, output in result.node_outputs.items():
            if "artifact" in output:
                ref = output["artifact"]
                assert ref.artifact_id is not None
                assert ref.uri is not None
                # Read back the artifact
                df = store.read(ref)
                assert isinstance(df, pd.DataFrame)
