"""Tests for Script-to-Flow - converting parsed scripts to FlowIR."""
import pytest
from pathlib import Path

from engine.script_to_flow import script_to_flow, ScriptToFlowResult
from engine.ir import FlowIR
from engine.graph_validator import GraphValidator
from engine.graph_analyzer import GraphAnalyzer

FIXTURES = Path(__file__).parent / "fixtures" / "scripts"


class TestScriptToFlow:
    def test_read_csv_produces_reader_node(self):
        code = 'import pandas as pd\ndf = pd.read_csv("data/input.csv")'
        result = script_to_flow(code)
        assert result.flow is not None
        node_types = [n.type for n in result.flow.nodes]
        assert "pandas-read-csv" in node_types

    def test_filter_produces_filter_node(self):
        code = 'import pandas as pd\ndf = pd.read_csv("x.csv")\nfiltered = df[df["age"] > 30]'
        result = script_to_flow(code)
        node_types = [n.type for n in result.flow.nodes]
        assert "pandas-filter-rows" in node_types

    def test_groupby_agg_produces_groupby_node(self):
        code = 'import pandas as pd\ndf = pd.read_csv("x.csv")\nresult = df.groupby("city")["salary"].agg("mean")'
        result = script_to_flow(code)
        node_types = [n.type for n in result.flow.nodes]
        assert "pandas-groupby-agg" in node_types

    def test_to_csv_produces_writer_node(self):
        code = 'import pandas as pd\ndf = pd.read_csv("x.csv")\ndf.to_csv("output.csv")'
        result = script_to_flow(code)
        node_types = [n.type for n in result.flow.nodes]
        assert "pandas-to-csv" in node_types

    def test_function_def_creates_subflow(self):
        code = (
            'import pandas as pd\n'
            'def clean(df):\n'
            '    df = df.dropna()\n'
            '    return df\n'
        )
        result = script_to_flow(code)
        # Function def should create a subflow node
        node_types = [n.type for n in result.flow.nodes]
        assert "sub-flow" in node_types

    def test_top_level_script_creates_pipeline(self):
        code = (FIXTURES / "simple_read_filter_write.py").read_text()
        result = script_to_flow(code)
        assert result.flow is not None
        # Should have nodes connected in a pipeline
        assert len(result.flow.edges) > 0

    def test_unsupported_code_creates_custom_python(self):
        code = (
            'import pandas as pd\n'
            'df = pd.read_csv("x.csv")\n'
            'df["new"] = df["val"].apply(lambda x: x ** 2)\n'
        )
        result = script_to_flow(code)
        node_types = [n.type for n in result.flow.nodes]
        assert "custom-python" in node_types

    def test_generated_flow_is_acyclic(self):
        code = (FIXTURES / "simple_read_filter_write.py").read_text()
        result = script_to_flow(code)
        assert not GraphAnalyzer.detect_cycle(result.flow)

    def test_generated_flow_passes_validator(self):
        code = (FIXTURES / "simple_read_filter_write.py").read_text()
        result = script_to_flow(code)
        errors = GraphValidator.validate(result.flow)
        blocking = [e for e in errors if e.severity == "error"]
        assert len(blocking) == 0, f"Validation errors: {[e.message for e in blocking]}"

    def test_merge_fixture_creates_merge_node(self):
        code = (FIXTURES / "merge_two_csv.py").read_text()
        result = script_to_flow(code)
        node_types = [n.type for n in result.flow.nodes]
        assert "pandas-merge" in node_types

    def test_result_has_explanation(self):
        code = 'import pandas as pd\ndf = pd.read_csv("x.csv")'
        result = script_to_flow(code)
        assert result.explanation is not None
        assert len(result.explanation) > 0

    def test_result_has_unsupported_blocks(self):
        code = (
            'import pandas as pd\n'
            'df = pd.read_csv("x.csv")\n'
            'df["new"] = df["val"].apply(lambda x: x ** 2)\n'
        )
        result = script_to_flow(code)
        assert len(result.unsupported_blocks) > 0

    def test_result_has_confidence(self):
        code = 'import pandas as pd\ndf = pd.read_csv("x.csv")'
        result = script_to_flow(code)
        assert 0 <= result.confidence <= 1

    def test_result_includes_react_flow_format(self):
        code = 'import pandas as pd\ndf = pd.read_csv("x.csv")'
        result = script_to_flow(code)
        rf_nodes, rf_edges = result.flow.to_react_flow()
        assert len(rf_nodes) > 0

    def test_fillna_creates_fillna_node(self):
        code = 'import pandas as pd\ndf = pd.read_csv("x.csv")\ndf2 = df.fillna(0)'
        result = script_to_flow(code)
        node_types = [n.type for n in result.flow.nodes]
        assert "pandas-fillna" in node_types

    def test_drop_columns_creates_drop_node(self):
        code = 'import pandas as pd\ndf = pd.read_csv("x.csv")\ndf2 = df.drop(columns=["col1"])'
        result = script_to_flow(code)
        node_types = [n.type for n in result.flow.nodes]
        assert "pandas-drop-columns" in node_types

    def test_rename_columns_creates_rename_node(self):
        code = 'import pandas as pd\ndf = pd.read_csv("x.csv")\ndf2 = df.rename(columns={"old": "new"})'
        result = script_to_flow(code)
        node_types = [n.type for n in result.flow.nodes]
        assert "pandas-rename-columns" in node_types

    def test_astype_creates_astype_node(self):
        code = 'import pandas as pd\ndf = pd.read_csv("x.csv")\ndf2 = df.astype({"age": "float"})'
        result = script_to_flow(code)
        node_types = [n.type for n in result.flow.nodes]
        assert "pandas-astype" in node_types
