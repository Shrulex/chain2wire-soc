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

def test_versioned_triage_policy_api_requires_write_auth_and_preserves_history():
    store = SQLiteSocStore()
    app = soc_main.create_app(store=store, read_only=False, api_token="triage-policy-test-token")
    with TestClient(app) as client:
        current = client.get("/api/v1/policy/triage")
        assert current.status_code == 200
        assert current.json()["version"] == 1
        assert current.json()["settings"] == {
            "code_dismiss_score_max": 0.5,
            "flow_dismiss_score_max": 0.5,
        }

        payload = {
            "code_dismiss_score_max": 0.72,
            "flow_dismiss_score_max": 0.66,
        }
        unauthenticated = client.put("/api/v1/policy/triage", json=payload)
        wrong_token = client.put(
            "/api/v1/policy/triage",
            json=payload,
            headers={"Authorization": "Bearer wrong-token"},
        )
        assert unauthenticated.status_code == 401
        assert wrong_token.status_code == 401

        updated = client.put(
            "/api/v1/policy/triage",
            json=payload,
            headers={"Authorization": "Bearer triage-policy-test-token"},
        )
        assert updated.status_code == 200
        assert updated.json()["version"] == 2
        assert updated.json()["settings"] == payload
        assert len(updated.json()["sha256"]) == 64

        repeated = client.put(
            "/api/v1/policy/triage",
            json=payload,
            headers={"Authorization": "Bearer triage-policy-test-token"},
        )
        assert repeated.status_code == 200
        assert repeated.json()["version"] == 2

        history = client.get("/api/v1/policy/triage/history?limit=10")
        assert history.status_code == 200
        assert [entry["version"] for entry in history.json()] == [2, 1]
        assert [entry["active"] for entry in history.json()] == [True, False]
    store.close()


def test_triage_policy_api_rejects_invalid_settings_and_read_only_updates():
    store = SQLiteSocStore()
    app = soc_main.create_app(store=store, read_only=False, api_token="triage-policy-test-token")
    with TestClient(app) as client:
        invalid_range = client.put(
            "/api/v1/policy/triage",
            json={"code_dismiss_score_max": 1.2, "flow_dismiss_score_max": 0.5},
            headers={"Authorization": "Bearer triage-policy-test-token"},
        )
        unexpected_setting = client.put(
            "/api/v1/policy/triage",
            json={
                "code_dismiss_score_max": 0.5,
                "flow_dismiss_score_max": 0.5,
                "escalation_confidence": 0.01,
            },
            headers={"Authorization": "Bearer triage-policy-test-token"},
        )
        assert invalid_range.status_code == 422
        assert unexpected_setting.status_code == 422
    store.close()

    readonly_store = SQLiteSocStore()
    readonly_app = soc_main.create_app(store=readonly_store, read_only=True)
    with TestClient(readonly_app) as client:
        response = client.put(
            "/api/v1/policy/triage",
            json={"code_dismiss_score_max": 0.5, "flow_dismiss_score_max": 0.5},
        )
        assert response.status_code == 405
    readonly_store.close()
