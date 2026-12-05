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
        "event_id": "api-flow-event",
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
