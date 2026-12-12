from fastapi.testclient import TestClient

from services.soc.main import create_app
from services.soc.store import SQLiteSocStore


def code_payload():
    return {
        "event_id": "dash-code-event",
        "alert_id": "dash-code-alert",
        "scenario_id": "dash-scenario",
        "pr_id": "PR-42",
        "commit_sha": "a" * 40,
        "source": "npm_pkg",
        "repository": "owner/repo",
        "file_path": "src/worker.js",
        "language": "javascript",
        "sink_symbol": "child_process.exec",
        "gnn_score": 0.92,
        "sliced_code": "exec(untrustedInput)",
        "evidence_refs": ["code://dash/slice"],
    }


def flow_payload():
    return {
        "event_id": "dash-flow-event",
        "alert_id": "dash-flow-alert",
        "scenario_id": "dash-scenario",
        "pr_id": "PR-42",
        "commit_sha": "a" * 40,
        "source": "wire_flow",
        "transport_protocol": "quic",
        "application_protocol": "doh",
        "anomaly_score": 0.9,
        "model_version": "m3-test",
        "flow_feature_ref": "feature://dash/flow",
        "evidence_refs": ["flow://dash/window"],
    }


def sandbox_payload():
    return {
        "verdict_id": "dash-sandbox-verdict",
        "event_id": "dash-code-event",
        "scenario_id": "dash-scenario",
        "alert_id": "dash-flow-alert",
        "sandbox_type": "synthetic-fixture",
        "verdict": "PASS_EXPLOIT",
        "harness_version": "m4-test",
        "execution_ms": 15,
        "transferred_bytes": 39,
        "evidence_refs": ["sandbox://dash/run"],
    }


def test_incident_detail_exposes_sanitized_typed_evidence_and_provenance():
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
            json={"scenario_id": "dash-scenario"},
        )
        assert correlated.status_code == 200
        incident_id = correlated.json()["incident_id"]

        triaged = client.post(f"/api/v1/incidents/{incident_id}/triage")
        assert triaged.status_code == 200

        detail = client.get(f"/api/v1/incidents/{incident_id}")
        assert detail.status_code == 200
        body = detail.json()
        assert len(body["records"]) == 3

        code = next(item for item in body["records"] if item["record_type"] == "code_alert")
        assert code["provenance"]["pr_id"] == "PR-42"
        assert code["details"]["sink_symbol"] == "child_process.exec"
        assert code["details"]["sliced_code"] == "exec(untrustedInput)"

        flow = next(item for item in body["records"] if item["record_type"] == "flow_alert")
        assert flow["details"]["transport_protocol"] == "quic"
        assert flow["details"]["application_protocol"] == "doh"

        sandbox = next(item for item in body["records"] if item["record_type"] == "sandbox_verdict")
        assert sandbox["details"]["verdict"] == "PASS_EXPLOIT"
        assert sandbox["details"]["transferred_bytes"] == 39


def test_incident_list_includes_triage_disposition_after_triage():
    app = create_app(store=SQLiteSocStore())
    with TestClient(app) as client:
        client.post("/api/v1/records", json={
            "record_type": "code_alert", "payload": code_payload()
        })
        client.post("/api/v1/records", json={
            "record_type": "flow_alert", "payload": flow_payload()
        })
        client.post("/api/v1/records", json={
            "record_type": "sandbox_verdict", "payload": sandbox_payload()
        })
        incident = client.post(
            "/api/v1/incidents/correlate",
            json={"scenario_id": "dash-scenario"},
        ).json()
        incident_id = incident["incident_id"]
        client.post(f"/api/v1/incidents/{incident_id}/triage")

        listed = client.get("/api/v1/incidents")
        assert listed.status_code == 200
        row = next(item for item in listed.json() if item["incident_id"] == incident_id)
        assert row["decision"]["final_verdict"] == "ESCALATE_BLOCK"


def test_soc_write_api_requires_configured_bearer_token():
    app = create_app(
        store=SQLiteSocStore(),
        read_only=False,
        seed_demo=False,
        api_token="soc-test-secret",
    )
    with TestClient(app) as client:
        body = {"record_type": "code_alert", "payload": code_payload()}
        missing = client.post("/api/v1/records", json=body)
        wrong = client.post(
            "/api/v1/records",
            json=body,
            headers={"Authorization": "Bearer wrong-secret"},
        )
        missing_correlate = client.post(
            "/api/v1/incidents/correlate",
            json={"scenario_id": "dash-scenario"},
        )
        missing_triage = client.post("/api/v1/incidents/not-an-incident/triage")
        allowed = client.post(
            "/api/v1/records",
            json=body,
            headers={"Authorization": "Bearer soc-test-secret"},
        )
    assert missing.status_code == 401
    assert wrong.status_code == 401
    assert missing_correlate.status_code == 401
    assert missing_triage.status_code == 401
    assert allowed.status_code == 200


def test_read_only_mode_rejects_writes_before_token_validation():
    app = create_app(
        store=SQLiteSocStore(),
        read_only=True,
        seed_demo=False,
        api_token="soc-test-secret",
    )
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/records",
            json={"record_type": "code_alert", "payload": code_payload()},
        )
    assert response.status_code == 405

