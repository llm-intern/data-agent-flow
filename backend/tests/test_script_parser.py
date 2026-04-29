"""Tests for Script Parser - Python AST parsing for script-to-flow."""
import pytest
from pathlib import Path

from engine.script_parser import ScriptParser, ParsedBlock

FIXTURES = Path(__file__).parent / "fixtures" / "scripts"


class TestScriptParser:
    def test_parse_read_csv(self):
        code = 'import pandas as pd\ndf = pd.read_csv("data/input.csv")'
        blocks = ScriptParser.parse(code)
        assert len(blocks) >= 1
        assert any(b.kind == "read_csv" for b in blocks)

    def test_parse_read_json(self):
        code = 'import pandas as pd\ndf = pd.read_json("data/input.json")'
        blocks = ScriptParser.parse(code)
        assert any(b.kind == "read_json" for b in blocks)

    def test_parse_read_excel(self):
        code = 'import pandas as pd\ndf = pd.read_excel("data/input.xlsx")'
        blocks = ScriptParser.parse(code)
        assert any(b.kind == "read_excel" for b in blocks)

    def test_parse_filter_rows_gt(self):
        code = 'import pandas as pd\ndf = pd.read_csv("x.csv")\nfiltered = df[df["age"] > 30]'
        blocks = ScriptParser.parse(code)
        assert any(b.kind == "filter_rows" for b in blocks)

    def test_parse_filter_rows_eq(self):
        code = 'import pandas as pd\ndf = pd.read_csv("x.csv")\nfiltered = df[df["status"] == "active"]'
        blocks = ScriptParser.parse(code)
        assert any(b.kind == "filter_rows" for b in blocks)

    def test_parse_drop_columns(self):
        code = 'import pandas as pd\ndf = pd.read_csv("x.csv")\ndf2 = df.drop(columns=["col1", "col2"])'
        blocks = ScriptParser.parse(code)
        assert any(b.kind == "drop_columns" for b in blocks)

    def test_parse_rename_columns(self):
        code = 'import pandas as pd\ndf = pd.read_csv("x.csv")\ndf2 = df.rename(columns={"old": "new"})'
        blocks = ScriptParser.parse(code)
        assert any(b.kind == "rename_columns" for b in blocks)

    def test_parse_fillna(self):
        code = 'import pandas as pd\ndf = pd.read_csv("x.csv")\ndf2 = df.fillna(0)'
        blocks = ScriptParser.parse(code)
        assert any(b.kind == "fillna" for b in blocks)

    def test_parse_astype(self):
        code = 'import pandas as pd\ndf = pd.read_csv("x.csv")\ndf2 = df.astype({"age": "float"})'
        blocks = ScriptParser.parse(code)
        assert any(b.kind == "astype" for b in blocks)

    def test_parse_groupby_agg(self):
        code = 'import pandas as pd\ndf = pd.read_csv("x.csv")\nresult = df.groupby("city")["salary"].agg("mean")'
        blocks = ScriptParser.parse(code)
        assert any(b.kind == "groupby_agg" for b in blocks)

    def test_parse_merge(self):
        code = (
            'import pandas as pd\n'
            'df1 = pd.read_csv("a.csv")\n'
            'df2 = pd.read_csv("b.csv")\n'
            'merged = pd.merge(df1, df2, on="id")'
        )
        blocks = ScriptParser.parse(code)
        assert any(b.kind == "merge" for b in blocks)

    def test_parse_to_csv(self):
        code = 'import pandas as pd\ndf = pd.read_csv("x.csv")\ndf.to_csv("output.csv")'
        blocks = ScriptParser.parse(code)
        assert any(b.kind == "to_csv" for b in blocks)

    def test_parse_function_def(self):
        code = (
            'import pandas as pd\n'
            'def clean(df):\n'
            '    df = df.dropna()\n'
            '    return df\n'
        )
        blocks = ScriptParser.parse(code)
        assert any(b.kind == "function_def" for b in blocks)

    def test_parse_unsupported_code(self):
        code = (
            'import pandas as pd\n'
            'import numpy as np\n'
            'df = pd.read_csv("x.csv")\n'
            'df["new"] = df["val"].apply(lambda x: np.log1p(x))\n'
        )
        blocks = ScriptParser.parse(code)
        # The apply/lambda should be unsupported
        assert any(b.kind == "custom_python" for b in blocks)

    def test_parse_simple_fixture(self):
        code = (FIXTURES / "simple_read_filter_write.py").read_text()
        blocks = ScriptParser.parse(code)
        kinds = [b.kind for b in blocks]
        assert "read_csv" in kinds
        assert "filter_rows" in kinds
        assert "to_csv" in kinds

    def test_parse_clean_function_fixture(self):
        code = (FIXTURES / "clean_function.py").read_text()
        blocks = ScriptParser.parse(code)
        kinds = [b.kind for b in blocks]
        assert "read_csv" in kinds
        assert "function_def" in kinds
        assert "to_csv" in kinds

    def test_parse_groupby_fixture(self):
        code = (FIXTURES / "groupby_agg.py").read_text()
        blocks = ScriptParser.parse(code)
        kinds = [b.kind for b in blocks]
        assert "read_csv" in kinds
        assert "groupby_agg" in kinds
        assert "to_csv" in kinds

    def test_parse_merge_fixture(self):
        code = (FIXTURES / "merge_two_csv.py").read_text()
        blocks = ScriptParser.parse(code)
        kinds = [b.kind for b in blocks]
        assert "read_csv" in kinds
        assert "merge" in kinds
        assert "to_csv" in kinds

    def test_parse_unsupported_fixture(self):
        code = (FIXTURES / "unsupported_custom_code.py").read_text()
        blocks = ScriptParser.parse(code)
        kinds = [b.kind for b in blocks]
        assert "read_csv" in kinds
        assert "custom_python" in kinds

    def test_parsed_block_has_source(self):
        code = 'import pandas as pd\ndf = pd.read_csv("x.csv")'
        blocks = ScriptParser.parse(code)
        assert all(b.source for b in blocks)

    def test_parsed_block_has_line_info(self):
        code = 'import pandas as pd\ndf = pd.read_csv("x.csv")'
        blocks = ScriptParser.parse(code)
        assert all(b.lineno is not None for b in blocks)
