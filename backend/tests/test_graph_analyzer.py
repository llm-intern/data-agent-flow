"""Tests for Graph Analyzer: topo_sort, topo_levels, detect_cycle, entry/exit nodes."""
import pytest
from engine.ir import NodeIR, EdgeIR, FlowIR
from engine.graph_analyzer import GraphAnalyzer


class TestTopoSort:
    def test_simple_chain(self):
        """A -> B -> C"""
        flow = FlowIR(
            id="f1", name="test",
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
        order = GraphAnalyzer.topo_sort(flow)
        assert order.index("A") < order.index("B") < order.index("C")

    def test_branch(self):
        """A -> B, A -> C, B -> D, C -> D"""
        flow = FlowIR(
            id="f2", name="test",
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
        order = GraphAnalyzer.topo_sort(flow)
        assert order.index("A") < order.index("B")
        assert order.index("A") < order.index("C")
        assert order.index("B") < order.index("D")
        assert order.index("C") < order.index("D")

    def test_single_node(self):
        flow = FlowIR(
            id="f3", name="test",
            nodes=[NodeIR(id="A", type="data-reader")],
            edges=[],
        )
        order = GraphAnalyzer.topo_sort(flow)
        assert order == ["A"]

    def test_disconnected_nodes(self):
        flow = FlowIR(
            id="f4", name="test",
            nodes=[
                NodeIR(id="A", type="data-reader"),
                NodeIR(id="B", type="data-reader"),
            ],
            edges=[],
        )
        order = GraphAnalyzer.topo_sort(flow)
        assert set(order) == {"A", "B"}


class TestTopoLevels:
    def test_simple_chain_levels(self):
        """A -> B -> C: level 0=[A], level 1=[B], level 2=[C]"""
        flow = FlowIR(
            id="f1", name="test",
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
        levels = GraphAnalyzer.topo_levels(flow)
        assert len(levels) == 3
        assert levels[0] == ["A"]
        assert levels[1] == ["B"]
        assert levels[2] == ["C"]

    def test_branch_levels(self):
        """A -> B, A -> C, B -> D, C -> D:
        level 0=[A], level 1=[B,C], level 2=[D]"""
        flow = FlowIR(
            id="f2", name="test",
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
        levels = GraphAnalyzer.topo_levels(flow)
        assert len(levels) == 3
        assert levels[0] == ["A"]
        assert set(levels[1]) == {"B", "C"}
        assert levels[2] == ["D"]


class TestDetectCycle:
    def test_no_cycle(self):
        flow = FlowIR(
            id="f1", name="test",
            nodes=[
                NodeIR(id="A", type="data-reader"),
                NodeIR(id="B", type="pandas-filter-rows"),
            ],
            edges=[EdgeIR(id="e1", source="A", target="B")],
        )
        assert GraphAnalyzer.detect_cycle(flow) is False

    def test_simple_cycle(self):
        """A -> B -> A"""
        flow = FlowIR(
            id="f2", name="test",
            nodes=[
                NodeIR(id="A", type="data-reader"),
                NodeIR(id="B", type="pandas-filter-rows"),
            ],
            edges=[
                EdgeIR(id="e1", source="A", target="B"),
                EdgeIR(id="e2", source="B", target="A"),
            ],
        )
        assert GraphAnalyzer.detect_cycle(flow) is True

    def test_three_node_cycle(self):
        """A -> B -> C -> A"""
        flow = FlowIR(
            id="f3", name="test",
            nodes=[
                NodeIR(id="A", type="data-reader"),
                NodeIR(id="B", type="pandas-filter-rows"),
                NodeIR(id="C", type="pandas-groupby-agg"),
            ],
            edges=[
                EdgeIR(id="e1", source="A", target="B"),
                EdgeIR(id="e2", source="B", target="C"),
                EdgeIR(id="e3", source="C", target="A"),
            ],
        )
        assert GraphAnalyzer.detect_cycle(flow) is True

    def test_no_edges_no_cycle(self):
        flow = FlowIR(
            id="f4", name="test",
            nodes=[NodeIR(id="A", type="data-reader")],
            edges=[],
        )
        assert GraphAnalyzer.detect_cycle(flow) is False


class TestEntryExitNodes:
    def test_entry_nodes(self):
        flow = FlowIR(
            id="f1", name="test",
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
        entries = GraphAnalyzer.get_entry_nodes(flow)
        assert entries == ["A"]

    def test_exit_nodes(self):
        flow = FlowIR(
            id="f1", name="test",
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
        exits = GraphAnalyzer.get_exit_nodes(flow)
        assert exits == ["C"]

    def test_branch_entry_exit(self):
        flow = FlowIR(
            id="f2", name="test",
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
        assert GraphAnalyzer.get_entry_nodes(flow) == ["A"]
        assert GraphAnalyzer.get_exit_nodes(flow) == ["D"]

    def test_disconnected_entry_exit(self):
        flow = FlowIR(
            id="f3", name="test",
            nodes=[
                NodeIR(id="A", type="data-reader"),
                NodeIR(id="B", type="data-reader"),
            ],
            edges=[],
        )
        entries = GraphAnalyzer.get_entry_nodes(flow)
        assert set(entries) == {"A", "B"}
        exits = GraphAnalyzer.get_exit_nodes(flow)
        assert set(exits) == {"A", "B"}
