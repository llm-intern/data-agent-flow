"""Baseline tests for existing backend APIs using TestClient."""
import pytest
from fastapi.testclient import TestClient
import sys
import os
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from main import app


@pytest.fixture
def client():
    return TestClient(app)


class TestHealthAPI:
    def test_health_endpoint(self, client):
        resp = client.get("/api/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"


class TestNodesAPI:
    def test_get_nodes(self, client):
        resp = client.get("/api/execute/nodes")
        assert resp.status_code == 200
        data = resp.json()
        assert "nodes" in data
        assert isinstance(data["nodes"], list)
        assert len(data["nodes"]) > 0

    def test_node_has_required_fields(self, client):
        resp = client.get("/api/execute/nodes")
        nodes = resp.json()["nodes"]
        for node in nodes:
            assert "type" in node
            assert "name" in node

    def test_get_node_schemas(self, client):
        resp = client.get("/api/nodes/schema")
        assert resp.status_code == 200
        data = resp.json()
        assert "schemas" in data
        assert len(data["schemas"]) > 0

    def test_get_single_node_schema(self, client):
        resp = client.get("/api/nodes/schema/data-reader")
        assert resp.status_code == 200
        data = resp.json()
        assert data["node_type"] == "data-reader"
        assert "inputs" in data
        assert "outputs" in data
        assert "params" in data


class TestExecuteAPI:
    def test_single_node_execution(self, client):
        sample_json = json.dumps([
            {"name": "Alice", "age": 30, "salary": 50000},
            {"name": "Bob", "age": 25, "salary": 60000},
        ])
        resp = client.post("/api/execute/node", json={
            "nodeType": "data-reader",
            "params": {"sourceType": "inline", "inlineJson": sample_json},
            "inputs": [],
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("rowCount") == 2

    def test_simple_workflow_execution(self, client):
        sample_json = json.dumps([
            {"name": "Alice", "age": 30, "city": "Beijing", "salary": 50000},
            {"name": "Bob", "age": 25, "city": "Shanghai", "salary": 60000},
            {"name": "Charlie", "age": 35, "city": "Guangzhou", "salary": 75000},
        ])
        workflow = {
            "nodes": [
                {
                    "id": "n1",
                    "type": "custom",
                    "position": {"x": 0, "y": 0},
                    "data": {
                        "type": "data-reader",
                        "title": "Data Reader",
                        "desc": "",
                        "sourceType": "inline",
                        "inlineJson": sample_json,
                    },
                },
                {
                    "id": "n2",
                    "type": "custom",
                    "position": {"x": 300, "y": 0},
                    "data": {
                        "type": "pandas-filter-rows",
                        "title": "Filter",
                        "desc": "",
                        "field": "age",
                        "operator": ">",
                        "value": "28",
                    },
                },
            ],
            "edges": [
                {"id": "e1", "source": "n1", "target": "n2"},
            ],
        }
        resp = client.post("/api/execute/workflow", json=workflow)
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("error") is None
        assert "results" in data
        assert "n1" in data["results"]
        assert "n2" in data["results"]


class TestCompileAPI:
    def test_compile_workflow(self, client):
        sample_json = json.dumps([{"a": 1, "b": 2}])
        workflow = {
            "nodes": [
                {
                    "id": "n1",
                    "type": "custom",
                    "position": {"x": 0, "y": 0},
                    "data": {
                        "type": "data-reader",
                        "title": "Reader",
                        "desc": "",
                        "sourceType": "inline",
                        "inlineJson": sample_json,
                    },
                },
            ],
            "edges": [],
        }
        resp = client.post("/api/compile", json=workflow)
        assert resp.status_code == 200
        data = resp.json()
        assert "script" in data
        assert len(data["script"]) > 0


class TestValidateConnectionAPI:
    def test_validate_compatible_connection(self, client):
        resp = client.post("/api/nodes/validate-connection", json={
            "sourceType": "data-reader",
            "sourcePort": "data",
            "targetType": "pandas-filter-rows",
            "targetPort": "data",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("valid") is True


class TestNodeRegistryAPI:
    def test_list_nodes(self, client):
        resp = client.get("/api/nodes")
        assert resp.status_code == 200
        data = resp.json()
        assert "nodes" in data
        assert len(data["nodes"]) > 0

    def test_get_specific_node(self, client):
        resp = client.get("/api/nodes/data-reader")
        assert resp.status_code == 200
        data = resp.json()
        assert data["type"] == "data-reader"
        assert "inputs" in data
        assert "outputs" in data
        assert "params" in data

    def test_get_nonexistent_node_404(self, client):
        resp = client.get("/api/nodes/nonexistent-type")
        assert resp.status_code == 404

    def test_list_by_category(self, client):
        resp = client.get("/api/nodes/categories")
        assert resp.status_code == 200
        data = resp.json()
        assert "categories" in data
