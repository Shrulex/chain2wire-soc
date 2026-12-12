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
    assert body["soc_candidate_persistence"] == {"status": "not_requested"}
    assert body["soc_candidate_contract"]["stored_record_type"] == "code_static_candidate"
    assert body["soc_candidate_contract"]["model_scored"] is False
    assert body["soc_candidate_contract"]["verified"] is False
    assert body["soc_candidate_contract"]["creates_detector_alert"] is False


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

def test_code_analysis_accepts_provenance_context_fields():
    from services.graph_ml.main import CodeAnalysisRequest

    request = CodeAnalysisRequest(
        scenario_id="scenario-graph",
        repository="owner/repo",
        file_path="src/worker.py",
        source_code="import subprocess\nsubprocess.run(['echo', 'ok'])\n",
        pr_id="PR-7",
        commit_sha="b" * 40,
        build_id="build-7",
        container_id="container-7",
        alert_id="code-alert-7",
    )
    assert request.pr_id == "PR-7"
    assert request.commit_sha == "b" * 40
    assert request.build_id == "build-7"
    assert request.container_id == "container-7"
    assert request.alert_id == "code-alert-7"


def test_candidate_publishing_requires_explicit_opt_in_and_configuration():
    app = create_app(soc_api_url="", soc_candidate_write_token="")
    request = {
        "scenario_id": "api-code-publish-001",
        "repository": "owner/repo",
        "file_path": "src/worker.py",
        "source_code": "import subprocess\\nsubprocess.run(['echo', 'ok'])\\n",
        "persist_candidates": True,
    }
    with TestClient(app) as client:
        response = client.post("/analyze/code", json=request)

    assert response.status_code == 503
    assert "SOC_API_URL" in response.json()["detail"]
