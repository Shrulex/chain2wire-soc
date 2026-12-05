from fastapi.testclient import TestClient

from services.graph_ml.main import create_app


def test_analyze_code_returns_graph_and_static_candidates_without_ml_claim(tmp_path):
    app = create_app()
    request = {
        "scenario_id": "api-code-001",
        "repository": "owner/repo",
        "file_path": "src/worker.py",
        "source_code": "import subprocess\nsubprocess.run(['echo', 'ok'])\n",
    }
    with TestClient(app) as client:
        response = client.post("/analyze/code", json=request)

    assert response.status_code == 200
    body = response.json()
    assert body["graph"]["node_count"] > 0
    assert body["sink_candidates"][0]["label"] == "static_candidate_not_a_verdict"


def test_score_code_fails_closed_without_a_trained_checkpoint(monkeypatch):
    monkeypatch.delenv("GRAPH_MODEL_CHECKPOINT", raising=False)
    app = create_app()
    request = {
        "scenario_id": "api-score-001",
        "repository": "owner/repo",
        "file_path": "src/worker.py",
        "source_code": "import subprocess\nsubprocess.run(['echo', 'ok'])\n",
    }
    with TestClient(app) as client:
        response = client.post("/score/code", json=request)

    assert response.status_code == 503
    assert "No trained heterogeneous GNN checkpoint" in response.json()["detail"]
