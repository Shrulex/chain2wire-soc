import hashlib

import pytest

from services.graph_ml.main import CodeAnalysisRequest, _extract, _layer_source
from services.graph_ml.sink_candidates import find_sink_candidates
from services.graph_ml.soc_adapter import (
    MAX_CANDIDATES_PER_BATCH,
    _NoRedirect,
    build_candidate_payloads,
    publish_candidate_payloads,
    validate_soc_target,
)


def _analysis_request():
    return CodeAnalysisRequest(
        scenario_id="adapter-scenario",
        repository="owner/repo",
        file_path="src/worker.py",
        source_code=(
            "import subprocess\n"
            "def run_user_command(value):\n"
            "    subprocess.run(value, shell=True)\n"
        ),
        pr_id="PR-7",
        commit_sha="a" * 40,
        build_id="build-7",
        container_id="container-7",
    )


def test_candidate_payload_contains_provenance_and_hashes_not_source_snippets():
    request = _analysis_request()
    graph = _extract(request)
    candidates = find_sink_candidates(graph)

    assert candidates
    payloads = build_candidate_payloads(
        request, graph, candidates, source=_layer_source(graph.language).value
    )
    payload = payloads[0]

    assert payload["event_type"] == "code_static_candidate"
    assert payload["source"] == "pypi_pkg"
    assert payload["scenario_id"] == request.scenario_id
    assert payload["repository"] == request.repository
    assert payload["commit_sha"] == request.commit_sha
    assert payload["code_graph_id"] == graph.graph_id
    assert payload["source_sha256"] == graph.source_sha256
    assert payload["candidate_evidence_sha256"] == hashlib.sha256(
        candidates[0].evidence.encode("utf-8")
    ).hexdigest()
    assert payload["candidate_status"] == "static_candidate_not_a_verdict"
    assert payload["model_scored"] is False
    assert payload["verified"] is False
    assert payload["event_id"].startswith("static-candidate:")
    assert "alert_id" not in payload
    assert "evidence" not in payload
    assert "sliced_code" not in payload
    assert "source_code" not in payload

    retried = build_candidate_payloads(
        request, graph, candidates, source=_layer_source(graph.language).value
    )
    assert retried == payloads


def test_candidate_identity_changes_when_provenance_or_extractor_context_changes():
    request = _analysis_request()
    graph = _extract(request)
    candidates = find_sink_candidates(graph)
    assert candidates

    original = build_candidate_payloads(
        request, graph, candidates, source=_layer_source(graph.language).value
    )
    changed_build = request.model_copy(update={"build_id": "build-8"})
    changed_build_records = build_candidate_payloads(
        changed_build,
        graph,
        candidates,
        source=_layer_source(graph.language).value,
    )
    changed_pr = request.model_copy(update={"pr_id": "PR-8"})
    changed_pr_records = build_candidate_payloads(
        changed_pr,
        graph,
        candidates,
        source=_layer_source(graph.language).value,
    )

    assert original[0]["event_id"] != changed_build_records[0]["event_id"]
    assert original[0]["event_id"] != changed_pr_records[0]["event_id"]
    assert original[0]["build_id"] != changed_build_records[0]["build_id"]
    assert original[0]["pr_id"] != changed_pr_records[0]["pr_id"]


def test_candidate_publisher_requires_https_except_loopback():
    assert validate_soc_target("https://soc.example.test", "secret") == (
        "https://soc.example.test/api/v1/code-candidates/batch"
    )
    assert validate_soc_target("http://127.0.0.1:8002", "secret") == (
        "http://127.0.0.1:8002/api/v1/code-candidates/batch"
    )
    assert validate_soc_target("http://localhost:8002", "secret").endswith(
        "/api/v1/code-candidates/batch"
    )

    with pytest.raises(ValueError, match="HTTPS"):
        validate_soc_target("http://soc.example.test", "secret")
    with pytest.raises(ValueError, match="absolute HTTP"):
        validate_soc_target("https://user:password@soc.example.test", "secret")
    with pytest.raises(ValueError, match="SOC_CANDIDATE_WRITE_TOKEN"):
        validate_soc_target("https://soc.example.test", "")


def test_candidate_publisher_noops_empty_batch_and_rejects_oversize_batch():
    assert publish_candidate_payloads("", "", []) == {
        "status": "no_candidates",
        "inserted": 0,
        "duplicates": 0,
    }
    oversized = [{} for _ in range(MAX_CANDIDATES_PER_BATCH + 1)]
    with pytest.raises(ValueError, match="100 records"):
        publish_candidate_payloads(
            "https://soc.example.test", "secret", oversized
        )


def test_candidate_publisher_never_follows_redirects():
    handler = _NoRedirect()
    assert handler.redirect_request(
        None, None, 302, "Found", {}, "https://other.example.test/collect"
    ) is None
