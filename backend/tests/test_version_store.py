"""Tests for Version Store."""
import pytest
import tempfile

from engine.ir import FlowIR, NodeIR, EdgeIR, PortSchema
from engine.version_store import VersionStore, VersionEntry


def _make_flow_v1():
    return FlowIR(
        id="f1", name="test-flow",
        nodes=[
            NodeIR(id="n1", type="data-reader",
                   outputs=[PortSchema(name="data", data_type="dataframe")],
                   params={"sourceType": "csv"}),
        ],
        edges=[],
    )


def _make_flow_v2():
    return FlowIR(
        id="f1", name="test-flow",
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


class TestVersionStore:
    def setup_method(self):
        self.tmpdir = tempfile.mkdtemp()
        self.store = VersionStore(db_path=f"{self.tmpdir}/test.db")

    def test_save_version(self):
        flow = _make_flow_v1()
        entry = self.store.save_version(flow, message="Initial version")
        assert entry.version == 1
        assert entry.message == "Initial version"

    def test_version_increments(self):
        flow = _make_flow_v1()
        v1 = self.store.save_version(flow, message="v1")
        v2 = self.store.save_version(flow, message="v2")
        assert v1.version == 1
        assert v2.version == 2

    def test_get_version(self):
        flow = _make_flow_v1()
        self.store.save_version(flow, message="v1")
        loaded = self.store.get_version("f1", 1)
        assert loaded is not None
        assert loaded.flow.name == "test-flow"

    def test_list_versions(self):
        flow = _make_flow_v1()
        self.store.save_version(flow, message="v1")
        self.store.save_version(flow, message="v2")
        versions = self.store.list_versions("f1")
        assert len(versions) == 2
        assert versions[0].version == 1
        assert versions[1].version == 2

    def test_get_latest_version(self):
        flow = _make_flow_v1()
        self.store.save_version(flow, message="v1")
        flow2 = _make_flow_v2()
        self.store.save_version(flow2, message="v2")
        latest = self.store.get_latest_version("f1")
        assert latest is not None
        assert latest.version == 2
        assert len(latest.flow.nodes) == 2

    def test_diff_versions(self):
        flow1 = _make_flow_v1()
        self.store.save_version(flow1, message="v1")
        flow2 = _make_flow_v2()
        self.store.save_version(flow2, message="v2")
        diff = self.store.diff_versions("f1", 1, 2)
        assert diff is not None
        assert "added_nodes" in diff
        assert "n2" in diff["added_nodes"]

    def test_rollback_to_version(self):
        flow1 = _make_flow_v1()
        self.store.save_version(flow1, message="v1")
        flow2 = _make_flow_v2()
        self.store.save_version(flow2, message="v2")
        # Rollback to v1
        entry = self.store.rollback("f1", 1, message="Rollback to v1")
        assert entry.version == 3  # creates a new version
        assert len(entry.flow.nodes) == 1  # matches v1

    def test_version_has_graph_hash(self):
        flow = _make_flow_v1()
        entry = self.store.save_version(flow, message="v1")
        assert entry.graph_hash is not None
        assert len(entry.graph_hash) > 0

    def test_version_entry_to_dict(self):
        flow = _make_flow_v1()
        entry = self.store.save_version(flow, message="v1")
        d = entry.to_dict()
        assert "version" in d
        assert "message" in d
        assert "graph_hash" in d
        assert "created_at" in d

    def test_nonexistent_version_returns_none(self):
        result = self.store.get_version("nonexistent", 1)
        assert result is None

    def test_tag_version(self):
        flow = _make_flow_v1()
        self.store.save_version(flow, message="v1")
        self.store.tag_version("f1", 1, "release-1.0")
        entry = self.store.get_version("f1", 1)
        assert entry is not None
        assert "release-1.0" in entry.tags
