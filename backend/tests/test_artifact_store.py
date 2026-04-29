"""Tests for Artifact Store."""
import pytest
import tempfile
import os
import pandas as pd

from engine.artifact_store import ArtifactStore, ArtifactRef


class TestArtifactStore:
    def setup_method(self):
        self.tmpdir = tempfile.mkdtemp()
        self.store = ArtifactStore(base_dir=self.tmpdir)

    def test_save_and_read_parquet(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
        ref = self.store.save(df, run_id="r1", node_id="n1", format="parquet")
        assert ref.format == "parquet"
        assert ref.row_count == 3
        # Read back
        result = self.store.read(ref)
        assert len(result) == 3
        assert list(result.columns) == ["a", "b"]

    def test_artifact_hash_stable(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
        ref1 = self.store.save(df, run_id="r1", node_id="n1")
        ref2 = self.store.save(df, run_id="r1", node_id="n1b")
        assert ref1.content_hash == ref2.content_hash

    def test_preview_max_20_rows(self):
        df = pd.DataFrame({"a": range(100)})
        ref = self.store.save(df, run_id="r1", node_id="n1")
        preview = self.store.preview(ref)
        assert len(preview) <= 20

    def test_preview_small_df(self):
        df = pd.DataFrame({"a": [1, 2, 3]})
        ref = self.store.save(df, run_id="r1", node_id="n1")
        preview = self.store.preview(ref)
        assert len(preview) == 3

    def test_artifact_has_schema(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
        ref = self.store.save(df, run_id="r1", node_id="n1")
        assert ref.schema is not None
        assert "a" in ref.schema.columns
        assert "b" in ref.schema.columns

    def test_artifact_ref_to_dict(self):
        df = pd.DataFrame({"a": [1]})
        ref = self.store.save(df, run_id="r1", node_id="n1")
        d = ref.to_dict()
        assert "artifact_id" in d
        assert "uri" in d
        assert "format" in d
        assert "row_count" in d
        assert "content_hash" in d

    def test_non_dataframe_artifact(self):
        """Small data (dict, string) can be stored as JSON."""
        data = {"result": "hello", "count": 42}
        ref = self.store.save_json(data, run_id="r1", node_id="n1")
        assert ref.format == "json"
        result = self.store.read_json(ref)
        assert result == data

    def test_artifact_uri_is_valid_path(self):
        df = pd.DataFrame({"a": [1]})
        ref = self.store.save(df, run_id="r1", node_id="n1")
        assert os.path.exists(ref.uri)