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



def test_graph_api_fails_closed_for_remote_clients_without_token():
    app = create_app()
    request = {
        "scenario_id": "api-remote-code-001",
        "repository": "owner/repo",
        "file_path": "src/worker.py",
        "source_code": "import subprocess\\nsubprocess.run(['echo', 'ok'])\\n",
    }
    with TestClient(app, client=("203.0.113.24", 43123)) as client:
        analyse = client.post("/analyze/code", json=request)
        score = client.post("/score/code", json=request)

    assert analyse.status_code == 503
    assert "GRAPH_API_TOKEN" in analyse.json()["detail"]
    assert score.status_code == 503
    assert "GRAPH_API_TOKEN" in score.json()["detail"]


def test_graph_api_remote_access_requires_configured_bearer_token():
    app = create_app(api_token="graph-api-test-secret")
    request = {
        "scenario_id": "api-remote-code-002",
        "repository": "owner/repo",
        "file_path": "src/worker.py",
        "source_code": "import subprocess\\nsubprocess.run(['echo', 'ok'])\\n",
    }
    with TestClient(app, client=("203.0.113.25", 43124)) as client:
        missing = client.post("/analyze/code", json=request)
        wrong = client.post(
            "/analyze/code", json=request,
            headers={"Authorization": "Bearer wrong-secret"},
        )
        valid = client.post(
            "/analyze/code", json=request,
            headers={"Authorization": "Bearer graph-api-test-secret"},
        )

    assert missing.status_code == 401
    assert wrong.status_code == 401
    assert valid.status_code == 200


def test_graph_api_bounds_provenance_metadata():
    import pytest
    from pydantic import ValidationError
    from services.graph_ml.main import CodeAnalysisRequest

    with pytest.raises(ValidationError):
        CodeAnalysisRequest(
            scenario_id="x" * 129,
            repository="owner/repo",
            file_path="src/worker.py",
            source_code="print('ok')",
        )
    with pytest.raises(ValidationError):
        CodeAnalysisRequest(
            scenario_id="bounded-scenario",
            repository="owner/repo",
            file_path="src/worker.py",
            source_code="print('ok')",
            container_id="x" * 257,
        )
