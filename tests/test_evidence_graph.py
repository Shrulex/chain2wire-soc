from __future__ import annotations

import hashlib
from datetime import datetime, timezone

from fastapi.testclient import TestClient

from services.soc.evidence_graph import build_evidence_graph
from services.soc.main import create_app
from services.soc.store import SQLiteSocStore
from shared.schemas import CodeStaticCandidate, SecurityTelemetryEvent


def telemetry(
    event_id: str,
    *,
    scenario_id: str,
    commit_sha: str | None = None,
    build_id: str | None = None,
    evidence_refs: list[str] | None = None,
    host_name: str = "shared-workstation",
    src_ip: str = "192.0.2.10",
    timestamp: datetime | None = None,
) -> SecurityTelemetryEvent:
    return SecurityTelemetryEvent(
        event_id=event_id,
        scenario_id=scenario_id,
        timestamp=timestamp or datetime(2026, 12, 11, 10, 0, tzinfo=timezone.utc),
        source_name="Endpoint telemetry",
        source_format="jsonl",
        canonical_record_sha256=hashlib.sha256(event_id.encode()).hexdigest(),
        category="process",
        host_name=host_name,
        src_ip=src_ip,
        commit_sha=commit_sha,
        build_id=build_id,
        evidence_refs=evidence_refs or [],
    )


def test_graph_uses_exact_explicit_references_not_scenario_host_ip_or_time():
    shared_commit = "a" * 40
    shared_ref = "sha256:" + "b" * 64
    records = [
        telemetry(
            "evt-a",
            scenario_id="scenario-a",
            commit_sha=shared_commit,
            evidence_refs=[shared_ref],
        ),
        telemetry(
            "evt-b",
            scenario_id="scenario-b",
            commit_sha=shared_commit,
            evidence_refs=[shared_ref],
        ),
        telemetry(
            "evt-c",
            scenario_id="scenario-a",
        ),
    ]
    graph = build_evidence_graph(records)

    record_nodes = [node for node in graph["nodes"] if node["node_type"] == "record"]
    reference_nodes = [node for node in graph["nodes"] if node["node_type"] == "reference"]
    assert len(record_nodes) == 3
    assert len(reference_nodes) == 2
    assert graph["edge_count"] == 4
    assert graph["shared_reference_count"] == 2
    assert {entry["reference_type"] for entry in graph["shared_references"]} == {
        "commit_sha", "evidence_ref"
    }
    assert graph["graph_policy"]["scenario_id_is_not_a_link"] is True
    assert graph["graph_policy"]["timestamp_proximity_is_not_a_link"] is True
    assert graph["graph_policy"]["host_or_ip_coincidence_is_not_a_link"] is True
    assert graph["graph_policy"]["anomaly_detection_performed"] is False

    # Event C shares the same scenario, time, host and IP but has no explicit key.
    event_c_edges = [
        edge for edge in graph["edges"]
        if edge["source"] == "record:evt-c" or edge["target"] == "record:evt-c"
    ]
    assert event_c_edges == []


def test_graph_deduplicates_repeated_reference_per_record_and_is_deterministic():
    record = telemetry(
        "evt-one",
        scenario_id="scenario-one",
        commit_sha="d" * 40,
        evidence_refs=["evidence://case/1", "evidence://case/1"],
    )
    first = build_evidence_graph([record])
    second = build_evidence_graph([record])
    assert first == second
    assert first["edge_count"] == 2
    assert first["shared_reference_count"] == 0


def test_graph_rejects_duplicate_record_ids():
    record = telemetry("same-id", scenario_id="s")
    try:
        build_evidence_graph([record, record])
        assert False, "duplicate record ID should be rejected"
    except ValueError as exc:
        assert "duplicate record ID" in str(exc)


def test_store_graph_snapshot_is_bounded_and_filters_in_sqlite():
    store = SQLiteSocStore()
    try:
        for item in (
            telemetry("one", scenario_id="alpha", commit_sha="a" * 40),
            telemetry("two", scenario_id="alpha", commit_sha="a" * 40),
            telemetry("three", scenario_id="beta"),
        ):
            store.add_record("security_telemetry", item)

        alpha, truncated = store.records_for_graph(10, scenario_id="alpha")
        assert len(alpha) == 2
        assert truncated is False

        selected, truncated = store.records_for_graph(
            1, scenario_id="alpha", record_type="security_telemetry"
        )
        assert len(selected) == 1
        assert truncated is True
    finally:
        store.close()


def test_provenance_graph_api_includes_unalerted_security_telemetry_and_bounds_snapshot():
    store = SQLiteSocStore()
    for item in (
        telemetry("api-one", scenario_id="external-import", commit_sha="c" * 40),
        telemetry("api-two", scenario_id="external-import", commit_sha="c" * 40),
        telemetry("api-three", scenario_id="unrelated"),
    ):
        store.add_record("security_telemetry", item)
    app = create_app(store=store, read_only=True, seed_demo=False)

    with TestClient(app) as client:
        response = client.get("/api/v1/provenance/graph?limit=2")
        assert response.status_code == 200
        payload = response.json()
        assert payload["record_count"] == 2
        assert payload["truncated"] is True

        filtered = client.get(
            "/api/v1/provenance/graph",
            params={"scenario_id": "external-import", "record_type": "security_telemetry", "limit": 10},
        )
        assert filtered.status_code == 200
        graph = filtered.json()
        assert graph["record_count"] == 2
        assert graph["shared_reference_count"] == 1
        assert graph["shared_references"][0]["reference_type"] == "commit_sha"

        invalid = client.get("/api/v1/provenance/graph?record_type=unknown")
        assert invalid.status_code == 422
        invalid_limit = client.get("/api/v1/provenance/graph?limit=2001")
        assert invalid_limit.status_code == 422
    store.close()


def static_candidate_for_graph() -> CodeStaticCandidate:
    graph_id = "codegraph-" + ("a" * 40)
    evidence_hash = "b" * 64
    return CodeStaticCandidate(
        event_id="static-candidate:" + ("c" * 64),
        scenario_id="candidate-only",
        commit_sha="d" * 40,
        source="npm_pkg",
        repository="owner/repo",
        file_path="packages/demo/index.js",
        language="javascript",
        rule_id="JS-EXEC-001",
        sink_symbol="child_process.exec",
        category="process_execution",
        code_graph_id=graph_id,
        code_node_id="node-17",
        line_start=17,
        source_sha256="e" * 64,
        candidate_evidence_sha256=evidence_hash,
        extractor_version="tree-sitter-language-pack@1.25.0",
        candidate_status="static_candidate_not_a_verdict",
        model_scored=False,
        verified=False,
        evidence_refs=[
            f"codegraph:{graph_id}",
            "rule:JS-EXEC-001",
            f"candidate-evidence-sha256:{evidence_hash}",
        ],
    )


def test_static_candidate_is_preserved_in_evidence_graph_as_non_alert_context():
    candidate = static_candidate_for_graph()
    graph = build_evidence_graph([candidate])

    record = next(
        node for node in graph["nodes"] if node["node_type"] == "record"
    )
    assert graph["record_count"] == 1
    assert record["record_id"] == candidate.event_id
    assert record["record_type"] == "code_static_candidate"
    assert record["label"] == (
        "static candidate · JS-EXEC-001 · packages/demo/index.js"
    )
    assert graph["graph_policy"]["anomaly_detection_performed"] is False
