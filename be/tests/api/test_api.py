"""API tests that need no database (datasets are read from disk)."""

import pytest
from fastapi.testclient import TestClient

from src.configs import config
from src.main import app

client = TestClient(app)
needs_data = pytest.mark.skipif(
    not (config.datasets_dir / "toy" / "01_fixed_size").is_dir(), reason="datasets/ missing"
)


def test_health():
    assert client.get("/api/v1/health").status_code == 200


def test_strategies_list_has_schemas():
    r = client.get("/api/v1/chunking/strategies")
    assert r.status_code == 200
    by_name = {s["name"]: s for s in r.json()}
    assert by_name["fixed_size"]["implemented"] is True
    assert "size" in by_name["fixed_size"]["params_schema"]["properties"]


def test_preview_pasted_text():
    r = client.post(
        "/api/v1/chunking/preview",
        json={"strategy": "fixed_size", "params": {"size": 40, "overlap": 0}, "text": "word " * 50},
    )
    body = r.json()
    assert r.status_code == 200 and body["problems"] == [] and body["stats"]["count"] >= 5


def test_invalid_params_use_the_error_shape():
    r = client.post(
        "/api/v1/chunking/preview", json={"strategy": "fixed_size", "params": {"size": 10, "overlap": 50}, "text": "x"}
    )
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "INVALID_STRATEGY_PARAMS"


def test_unknown_strategy_is_404():
    r = client.post("/api/v1/chunking/preview", json={"strategy": "nope", "text": "x"})
    assert r.status_code == 404 and r.json()["error"]["code"] == "STRATEGY_NOT_FOUND"


@needs_data
def test_datasets_and_documents():
    r = client.get("/api/v1/datasets")
    keys = [d["key"] for d in r.json()]
    assert "toy/01_fixed_size" in keys
    docs = client.get("/api/v1/datasets/toy/01_fixed_size/documents").json()
    assert docs["total"] == 1
    doc_id = docs["items"][0]["id"]
    r = client.get(f"/api/v1/datasets/toy/01_fixed_size/documents/{doc_id}")
    assert r.status_code == 200 and "Kestrel Bay" in r.json()["text"]
