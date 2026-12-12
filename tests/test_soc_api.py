from fastapi.testclient import TestClient

from services.soc.main import create_app
from services.soc.store import SQLiteSocStore


def code_payload():
    return {
        "event_id": "api-code-event",
        "alert_id": "api-code-alert",
        "scenario_id": "api-scenario",
        "commit_sha": "a" * 40,
        "source": "npm_pkg",
        "repository": "owner/repo",
        "file_path": "index.js",
        "language": "javascript",
        "sink_symbol": "child_process.exec",
        "gnn_score": 0.9,
        "sliced_code": "exec(input)",
        "evidence_refs": ["code://api/1"],
    }


def flow_payload():
    return {
        "event_id": "api-flow-event",
        "alert_id": "api-flow-alert",
        "scenario_id": "api-scenario",
        "commit_sha": "a" * 40,
        "source": "wire_flow",
        "transport_protocol": "quic",
        "application_protocol": "doh",
        "anomaly_score": 0.9,
        "model_version": "api-flow-model",
        "flow_feature_ref": "feature://api/capture",
        "evidence_refs": ["flow://api/1"],
    }


def sandbox_payload():
    return {
        "verdict_id": "api-sandbox-verdict",
        "event_id": "api-code-event",
        "alert_id": "api-flow-alert",
        "scenario_id": "api-scenario",
        "sandbox_type": "synthetic-fixture",
        "verdict": "PASS_EXPLOIT",
        "harness_version": "api-test-v1",
        "execution_ms": 15,
        "transferred_bytes": 32,
        "evidence_refs": ["sandbox://api/1"],
    }


def test_api_record_correlation_triage_and_sarif_round_trip():
    app = create_app(store=SQLiteSocStore())
    with TestClient(app) as client:
        for record_type, payload in (
            ("code_alert", code_payload()),
            ("flow_alert", flow_payload()),
            ("sandbox_verdict", sandbox_payload()),
        ):
            response = client.post(
                "/api/v1/records",
                json={"record_type": record_type, "payload": payload},
            )
            assert response.status_code == 200

        correlated = client.post(
            "/api/v1/incidents/correlate",
            json={"scenario_id": "api-scenario"},
        )
        assert correlated.status_code == 200
        incident_id = correlated.json()["incident_id"]
        assert correlated.json()["edges"]

        triaged = client.post(f"/api/v1/incidents/{incident_id}/triage")
        assert triaged.status_code == 200
        assert triaged.json()["final_verdict"] == "ESCALATE_BLOCK"

        detail = client.get(f"/api/v1/incidents/{incident_id}")
        assert detail.status_code == 200
        assert detail.json()["decision"]["final_verdict"] == "ESCALATE_BLOCK"

        sarif = client.get(f"/api/v1/incidents/{incident_id}/sarif")
        assert sarif.status_code == 200
        assert sarif.headers["content-type"].startswith("application/sarif+json")
        assert sarif.json()["version"] == "2.1.0"


def test_api_ingestion_is_idempotent_and_detects_conflicts():
    app = create_app(store=SQLiteSocStore())
    with TestClient(app) as client:
        payload = code_payload()
        first = client.post("/api/v1/records", json={
            "record_type": "code_alert", "payload": payload
        })
        duplicate = client.post("/api/v1/records", json={
            "record_type": "code_alert", "payload": payload
        })
        assert first.status_code == 200
        assert duplicate.status_code == 200
        assert duplicate.json()["duplicate"] is True

        changed = dict(payload, gnn_score=0.1)
        conflict = client.post("/api/v1/records", json={
            "record_type": "code_alert", "payload": changed
        })
        assert conflict.status_code == 409


def test_api_rejects_unknown_record_type_and_missing_incident():
    app = create_app(store=SQLiteSocStore())
    with TestClient(app) as client:
        invalid = client.post("/api/v1/records", json={
            "record_type": "unknown", "payload": {}
        })
        missing = client.post("/api/v1/incidents/not-found/triage")

    assert invalid.status_code == 422
    assert missing.status_code == 404

def flow_drift_payload(**overrides):
    values = {
        "event_id": "api-drift-event",
        "scenario_id": "api-scenario",
        "window_id": "quic-window-001",
        "detector": "river_kswin",
        "sample_count": 120,
        "feature_names": [
            "mean_packet_bytes",
            "p95_iat_ms",
            "source_destination_byte_ratio",
            "packets_per_second",
        ],
        "drift_features": ["mean_packet_bytes"],
        "feature_p_values": {
            "mean_packet_bytes": 0.001,
            "p95_iat_ms": 0.5,
            "source_destination_byte_ratio": 0.5,
            "packets_per_second": 0.5,
        },
        "family_alpha": 0.01,
        "per_feature_alpha": 0.0025,
        "dataset_id": "CESNET-QUIC22",
        "payload_bytes_used": False,
        "attack_labels_present": False,
        "online_model_adaptation": False,
    }
    values.update(overrides)
    return values


def test_drift_observation_ingests_but_cannot_create_incident_without_alerts():
    app = create_app(store=SQLiteSocStore())
    with TestClient(app) as client:
        inserted = client.post(
            "/api/v1/records",
            json={
                "record_type": "flow_drift_observation",
                "payload": flow_drift_payload(),
            },
        )
        assert inserted.status_code == 200
        assert inserted.json()["record_type"] == "flow_drift_observation"

        correlated = client.post(
            "/api/v1/incidents/correlate",
            json={"scenario_id": "api-scenario"},
        )
        assert correlated.status_code == 422
        assert "at least one code or encrypted-flow alert" in correlated.json()["detail"]


def test_drift_observation_is_incident_context_and_sarif_note_only():
    app = create_app(store=SQLiteSocStore())
    with TestClient(app) as client:
        for record_type, payload in (
            ("code_alert", code_payload()),
            ("flow_alert", flow_payload()),
            ("flow_drift_observation", flow_drift_payload()),
        ):
            response = client.post(
                "/api/v1/records",
                json={"record_type": record_type, "payload": payload},
            )
            assert response.status_code == 200

        correlated = client.post(
            "/api/v1/incidents/correlate",
            json={"scenario_id": "api-scenario"},
        )
        assert correlated.status_code == 200
        incident = correlated.json()
        assert incident["drift_observation_ids"] == ["api-drift-event"]
        assert incident["linked_alert_ids"] == ["api-code-alert", "api-flow-alert"]

        detail = client.get(f"/api/v1/incidents/{incident['incident_id']}")
        assert detail.status_code == 200
        drift_record = next(
            row for row in detail.json()["records"]
            if row["record_type"] == "flow_drift_observation"
        )
        assert drift_record["details"]["interpretation"] == (
            "distribution change only; not an attack verdict"
        )
        assert drift_record["details"]["drift_features"] == ["mean_packet_bytes"]

        triaged = client.post(f"/api/v1/incidents/{incident['incident_id']}/triage")
        assert triaged.status_code == 200
        assert triaged.json()["final_verdict"] == "NEEDS_HUMAN"
        assert "distribution-change context only" in triaged.json()["challenger_rebuttal"]

        sarif = client.get(f"/api/v1/incidents/{incident['incident_id']}/sarif")
        assert sarif.status_code == 200
        drift_results = [
            item for item in sarif.json()["runs"][0]["results"]
            if item["ruleId"] == "C2W.FLOW.DISTRIBUTION_DRIFT_CONTEXT"
        ]
        assert len(drift_results) == 1
        assert drift_results[0]["level"] == "note"



def test_cisa_kev_lookup_is_read_only_context_not_an_incident():
    store = SQLiteSocStore()
    store.replace_kev_catalog(
        [{
            "cve_id": "CVE-2026-12345",
            "vendor_project": "Example Vendor",
            "product": "Example Product",
            "vulnerability_name": "Example authorization bypass",
            "date_added": "2026-12-01",
            "short_description": "An example vulnerability.",
            "required_action": "Apply the vendor security update.",
            "due_date": "2026-12-15",
            "ransomware_campaign": "Unknown",
            "forensic_triage": "No",
            "notes": "",
            "cwes": ["CWE-287"],
        }],
        catalog_version="2026.12.01",
        date_released="2026-12-01T12:00:00+00:00",
        sha256="a" * 64,
        source_url="https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json",
        catalog_url="https://www.cisa.gov/known-exploited-vulnerabilities-catalog",
        fetched_at="2026-12-11T12:00:00+00:00",
    )
    app = create_app(store=store)
    with TestClient(app) as client:
        result = client.get("/api/v1/threat-intel/kev?q=Example")
        assert result.status_code == 200
        assert result.json()["context_only"] is True
        assert result.json()["catalog"]["entry_count"] == 1
        assert result.json()["entries"][0]["cve_id"] == "CVE-2026-12345"

        exact = client.get("/api/v1/threat-intel/kev/CVE-2026-12345")
        assert exact.status_code == 200
        assert exact.json()["entry"]["product"] == "Example Product"
        assert exact.json()["context_only"] is True

        invalid = client.get("/api/v1/threat-intel/kev/not-a-cve")
        missing = client.get("/api/v1/threat-intel/kev/CVE-2026-99999")
        too_many = client.get("/api/v1/threat-intel/kev?limit=101")
        assert invalid.status_code == 422
        assert missing.status_code == 404
        assert too_many.status_code == 422

        # A vulnerability lookup is reference context only. It cannot create
        # an incident or change triage state as a side effect.
        assert client.get("/api/v1/incidents").json() == []


def test_soc_reads_use_separate_read_credential_from_write_credential():
    app = create_app(
        store=SQLiteSocStore(),
        api_token="soc-write-secret",
        read_api_token="soc-read-secret",
    )
    with TestClient(app) as client:
        missing = client.get("/api/v1/incidents")
        wrong = client.get(
            "/api/v1/incidents",
            headers={"Authorization": "Bearer soc-write-secret"},
        )
        allowed = client.get(
            "/api/v1/incidents",
            headers={"Authorization": "Bearer soc-read-secret"},
        )
        read_cannot_write = client.post(
            "/api/v1/records",
            json={"record_type": "code_alert", "payload": code_payload()},
            headers={"Authorization": "Bearer soc-read-secret"},
        )
        write_allowed = client.post(
            "/api/v1/records",
            json={"record_type": "code_alert", "payload": code_payload()},
            headers={"Authorization": "Bearer soc-write-secret"},
        )

    assert missing.status_code == 401
    assert wrong.status_code == 401
    assert allowed.status_code == 200
    assert read_cannot_write.status_code == 401
    assert write_allowed.status_code == 200


def test_public_read_exception_requires_read_only_and_explicit_opt_in(monkeypatch):
    monkeypatch.setenv("SOC_PUBLIC_READ_ONLY", "true")
    app = create_app(
        store=SQLiteSocStore(),
        read_only=True,
        seed_demo=False,
        api_token="unused-write-token",
    )
    with TestClient(app, client=("198.51.100.20", 12345)) as client:
        reads = client.get("/api/v1/incidents")
        writes = client.post(
            "/api/v1/records",
            json={"record_type": "code_alert", "payload": code_payload()},
        )

    assert reads.status_code == 200
    assert writes.status_code == 405


def test_soc_app_factory_enforces_default_write_burst():
    app = create_app(store=SQLiteSocStore())
    statuses = []
    with TestClient(app) as client:
        for index in range(31):
            payload = code_payload()
            payload["event_id"] = f"rate-limited-event-{index}"
            payload["alert_id"] = f"rate-limited-alert-{index}"
            response = client.post(
                "/api/v1/records",
                json={"record_type": "code_alert", "payload": payload},
            )
            statuses.append(response.status_code)

    assert statuses[:30] == [200] * 30
    assert statuses[30] == 429



def test_soc_sigma_match_read_route_requires_read_token_and_returns_context_only_record():
    app = create_app(
        store=SQLiteSocStore(),
        api_token="soc-write-secret",
        read_api_token="soc-read-secret",
    )
    payload = {
        "event_id": "api-sigma-match-001",
        "alert_id": "api-sigma-match-001",
        "source_event_id": "api-source-event-001",
        "scenario_id": "api-sigma-scenario",
        "rule_id": "9eb99343-d336-4020-a3cd-67f3819e68ee",
        "rule_version": 3,
        "rule_title": "Account Tampering",
        "rule_level": "high",
        "rule_status": "stable",
        "rule_sha256": "c" * 64,
        "rule_tags": ["attack.execution"],
        "matched_selections": ["selection_eid"],
        "source_name": "security.xml",
        "source_format": "windows_event_xml",
        "source_category": "authentication",
    }
    with TestClient(app) as client:
        inserted = client.post(
            "/api/v1/records",
            json={"record_type": "sigma_rule_match", "payload": payload},
            headers={"Authorization": "Bearer soc-write-secret"},
        )
        missing = client.get("/api/v1/telemetry/sigma-matches")
        allowed = client.get(
            "/api/v1/telemetry/sigma-matches?limit=20",
            headers={"Authorization": "Bearer soc-read-secret"},
        )

    assert inserted.status_code == 200
    assert inserted.json()["record_type"] == "sigma_rule_match"
    assert missing.status_code == 401
    assert allowed.status_code == 200
    assert len(allowed.json()) == 1
    assert allowed.json()[0]["details"]["source_event_id"] == "api-source-event-001"
    assert allowed.json()[0]["details"]["interpretation"] == (
        "Sigma rule match context only; not independent proof of malicious activity"
    )


def test_sigma_match_is_included_in_bounded_provenance_graph():
    app = create_app(store=SQLiteSocStore())
    source_payload = {
        "event_id": "graph-source-event",
        "scenario_id": "graph-sigma-scenario",
        "source_name": "security.xml",
        "source_format": "xml",
        "canonical_record_sha256": "e" * 64,
        "category": "authentication",
    }
    payload = {
        "event_id": "graph-sigma-match",
        "alert_id": "graph-sigma-match",
        "source_event_id": "graph-source-event",
        "scenario_id": "graph-sigma-scenario",
        "rule_id": "rule-graph-1",
        "rule_version": 1,
        "rule_title": "Graph Sigma",
        "rule_level": "medium",
        "rule_status": "test",
        "rule_sha256": "d" * 64,
        "matched_selections": ["selection"],
        "source_name": "event.json",
        "source_format": "json",
        "source_category": "process",
    }
    with TestClient(app) as client:
        source = client.post(
            "/api/v1/records",
            json={"record_type": "security_telemetry", "payload": source_payload},
        )
        inserted = client.post(
            "/api/v1/records",
            json={"record_type": "sigma_rule_match", "payload": payload},
        )
        graph = client.get(
            "/api/v1/provenance/graph?scenario_id=graph-sigma-scenario&limit=100"
        )

    assert source.status_code == 200
    assert inserted.status_code == 200
    assert graph.status_code == 200
    nodes = graph.json()["nodes"]
    assert any(item["record_type"] == "sigma_rule_match" for item in nodes)
    assert any(item["record_type"] == "security_telemetry" for item in nodes)
    assert any(
        item["reference_type"] == "event_id"
        and item["value"] == "graph-source-event"
        for item in graph.json()["shared_references"]
    )

def test_sandbox_verdict_requires_dedicated_verifier_credential_when_configured():
    app = create_app(
        store=SQLiteSocStore(),
        api_token="soc-write-secret",
        verifier_token="separate-verifier-secret",
    )
    with TestClient(app) as client:
        general_token_only = client.post(
            "/api/v1/records",
            json={
                "record_type": "sandbox_verdict",
                "payload": sandbox_payload(),
            },
            headers={"Authorization": "Bearer soc-write-secret"},
        )
        wrong_verifier_token = client.post(
            "/api/v1/records",
            json={
                "record_type": "sandbox_verdict",
                "payload": sandbox_payload(),
            },
            headers={
                "Authorization": "Bearer soc-write-secret",
                "X-Chain2Wire-Verifier-Token": "not-the-verifier-secret",
            },
        )
        ordinary_write = client.post(
            "/api/v1/records",
            json={"record_type": "code_alert", "payload": code_payload()},
            headers={"Authorization": "Bearer soc-write-secret"},
        )
    with TestClient(app, client=("203.0.113.20", 43123)) as remote_client:
        authorised_verifier_write = remote_client.post(
            "/api/v1/records",
            json={
                "record_type": "sandbox_verdict",
                "payload": sandbox_payload(),
            },
            headers={
                "Authorization": "Bearer soc-write-secret",
                "X-Chain2Wire-Verifier-Token": "separate-verifier-secret",
            },
        )

    assert general_token_only.status_code == 401
    assert wrong_verifier_token.status_code == 401
    assert ordinary_write.status_code == 200
    assert authorised_verifier_write.status_code == 200


def test_remote_sandbox_verdict_submission_fails_closed_without_verifier_token():
    app = create_app(
        store=SQLiteSocStore(),
        api_token="soc-write-secret",
        verifier_token="",
    )
    with TestClient(app, client=("198.51.100.17", 43122)) as client:
        response = client.post(
            "/api/v1/records",
            json={
                "record_type": "sandbox_verdict",
                "payload": sandbox_payload(),
            },
            headers={"Authorization": "Bearer soc-write-secret"},
        )

    assert response.status_code == 503
    assert "SOC_VERIFIER_TOKEN" in response.json()["detail"]



def static_candidate_payload(
    event_suffix: str = "a",
    evidence_suffix: str = "d",
) -> dict:
    graph_id = "b" * 64
    candidate_hash = evidence_suffix * 64
    return {
        "event_id": "static-candidate:" + event_suffix * 64,
        "event_type": "code_static_candidate",
        "scenario_id": "candidate-scenario",
        "pr_id": "PR-17",
        "commit_sha": "c" * 40,
        "build_id": "build-17",
        "container_id": "container-17",
        "source": "npm_pkg",
        "repository": "owner/repo",
        "file_path": "packages/demo/index.js",
        "language": "javascript",
        "rule_id": "JS-EXEC-001",
        "sink_symbol": "child_process.exec",
        "category": "process_execution",
        "code_graph_id": graph_id,
        "code_node_id": "call-node-17",
        "line_start": 12,
        "source_sha256": "e" * 64,
        "candidate_evidence_sha256": candidate_hash,
        "extractor_version": "tree-sitter-language-pack@1.25.0",
        "candidate_status": "static_candidate_not_a_verdict",
        "model_scored": False,
        "verified": False,
        "evidence_refs": [
            f"codegraph:{graph_id}",
            "rule:JS-EXEC-001",
            f"candidate-evidence-sha256:{candidate_hash}",
        ],
    }


def test_static_candidates_use_dedicated_atomic_batch_and_safe_read_model():
    app = create_app(
        store=SQLiteSocStore(),
        candidate_write_token="candidate-write-secret",
        api_token="",
        read_api_token="",
        enable_write_rate_limit=False,
    )
    payload = static_candidate_payload()
    headers = {"Authorization": "Bearer candidate-write-secret"}
    with TestClient(app) as client:
        missing_token = client.post(
            "/api/v1/code-candidates/batch",
            json={"candidates": [payload]},
        )
        wrong_token = client.post(
            "/api/v1/code-candidates/batch",
            json={"candidates": [payload]},
            headers={"Authorization": "Bearer general-api-secret"},
        )
        first = client.post(
            "/api/v1/code-candidates/batch",
            json={"candidates": [payload]},
            headers=headers,
        )
        duplicate = client.post(
            "/api/v1/code-candidates/batch",
            json={"candidates": [payload]},
            headers=headers,
        )
        listing = client.get("/api/v1/code-candidates")

    assert missing_token.status_code == 401
    assert wrong_token.status_code == 401
    assert first.status_code == 200
    assert first.json() == {
        "record_type": "code_static_candidate",
        "inserted": 1,
        "duplicates": 0,
        "total": 1,
        "alerts_created": 0,
        "candidate_status": "static_candidate_not_a_verdict",
    }
    assert duplicate.status_code == 200
    assert duplicate.json()["inserted"] == 0
    assert duplicate.json()["duplicates"] == 1
    assert listing.status_code == 200
    assert listing.json()["record_count"] == 1
    record = listing.json()["records"][0]
    assert record["record_type"] == "code_static_candidate"
    assert record["details"]["candidate_status"] == "static_candidate_not_a_verdict"
    assert record["details"]["model_scored"] is False
    assert record["details"]["verified"] is False
    assert "evidence" not in record["details"]
    assert "sliced_code" not in record["details"]
    assert "source_code" not in record["details"]


def test_static_candidate_batch_conflict_rolls_back_entire_batch():
    app = create_app(
        store=SQLiteSocStore(),
        candidate_write_token="candidate-write-secret",
        api_token="",
        read_api_token="",
        enable_write_rate_limit=False,
    )
    headers = {"Authorization": "Bearer candidate-write-secret"}
    first_candidate = static_candidate_payload()
    changed_same_id = static_candidate_payload()
    changed_same_id["file_path"] = "packages/changed/index.js"
    second_candidate = static_candidate_payload("b", "f")

    with TestClient(app) as client:
        accepted = client.post(
            "/api/v1/code-candidates/batch",
            json={"candidates": [first_candidate]},
            headers=headers,
        )
        conflict = client.post(
            "/api/v1/code-candidates/batch",
            json={"candidates": [changed_same_id, second_candidate]},
            headers=headers,
        )
        listing = client.get("/api/v1/code-candidates")

    assert accepted.status_code == 200
    assert conflict.status_code == 409
    assert listing.status_code == 200
    assert listing.json()["record_count"] == 1
    assert [
        item["record_id"] for item in listing.json()["records"]
    ] == [first_candidate["event_id"]]


def test_static_candidate_cannot_bypass_dedicated_route_or_create_incident():
    app = create_app(
        store=SQLiteSocStore(),
        candidate_write_token="candidate-write-secret",
        api_token="",
        read_api_token="",
        enable_write_rate_limit=False,
    )
    payload = static_candidate_payload()
    headers = {"Authorization": "Bearer candidate-write-secret"}
    with TestClient(app) as client:
        generic_write = client.post(
            "/api/v1/records",
            json={
                "record_type": "code_static_candidate",
                "payload": payload,
            },
            headers=headers,
        )
        stored = client.post(
            "/api/v1/code-candidates/batch",
            json={"candidates": [payload]},
            headers=headers,
        )
        correlate = client.post(
            "/api/v1/incidents/correlate",
            json={"scenario_id": "candidate-scenario"},
        )

    assert generic_write.status_code == 403
    assert stored.status_code == 200
    assert correlate.status_code == 422
    assert "at least one code or encrypted-flow alert" in correlate.json()["detail"]


def test_static_candidate_ingestion_is_disabled_in_read_only_mode():
    app = create_app(
        store=SQLiteSocStore(),
        candidate_write_token="candidate-write-secret",
        api_token="",
        read_api_token="",
        read_only=True,
        enable_write_rate_limit=False,
    )
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/code-candidates/batch",
            json={"candidates": [static_candidate_payload()]},
            headers={"Authorization": "Bearer candidate-write-secret"},
        )

    assert response.status_code == 405


def test_static_candidate_payload_rejects_verifier_or_alert_claims():
    app = create_app(
        store=SQLiteSocStore(),
        candidate_write_token="candidate-write-secret",
        api_token="",
        read_api_token="",
        enable_write_rate_limit=False,
    )
    headers = {"Authorization": "Bearer candidate-write-secret"}
    forged_verification = static_candidate_payload()
    forged_verification["verified"] = True
    forged_alert = static_candidate_payload("b", "f")
    forged_alert["alert_id"] = "detector-alert"

    with TestClient(app) as client:
        verified_response = client.post(
            "/api/v1/code-candidates/batch",
            json={"candidates": [forged_verification]},
            headers=headers,
        )
        alert_response = client.post(
            "/api/v1/code-candidates/batch",
            json={"candidates": [forged_alert]},
            headers=headers,
        )

    assert verified_response.status_code == 422
    assert alert_response.status_code == 422


def test_remote_candidate_ingestion_does_not_fall_back_to_general_soc_token():
    app = create_app(
        store=SQLiteSocStore(),
        api_token="general-soc-write-secret",
        candidate_write_token="",
        enable_write_rate_limit=False,
    )
    with TestClient(app, client=("203.0.113.24", 43123)) as client:
        response = client.post(
            "/api/v1/code-candidates/batch",
            json={"candidates": [static_candidate_payload()]},
            headers={"Authorization": "Bearer general-soc-write-secret"},
        )

    assert response.status_code == 503
    assert "SOC_CANDIDATE_WRITE_TOKEN" in response.json()["detail"]


def test_remote_candidate_read_requires_private_read_token_even_in_read_only_demo():
    app = create_app(
        store=SQLiteSocStore(),
        api_token="",
        read_api_token="",
        read_only=True,
        seed_demo=False,
        enable_write_rate_limit=False,
    )
    with TestClient(app, client=("198.51.100.44", 43123)) as client:
        response = client.get("/api/v1/code-candidates")

    assert response.status_code == 503
    assert "SOC_API_READ_TOKEN" in response.json()["detail"]


def test_remote_candidate_read_accepts_configured_read_token():
    app = create_app(
        store=SQLiteSocStore(),
        api_token="",
        read_api_token="candidate-read-secret",
        enable_write_rate_limit=False,
    )
    with TestClient(app, client=("198.51.100.45", 43123)) as client:
        unauthorised = client.get("/api/v1/code-candidates")
        authorised = client.get(
            "/api/v1/code-candidates",
            headers={"Authorization": "Bearer candidate-read-secret"},
        )

    assert unauthorised.status_code == 401
    assert authorised.status_code == 200
    assert authorised.json()["record_count"] == 0
