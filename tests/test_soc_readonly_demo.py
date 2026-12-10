from fastapi.testclient import TestClient

from services.soc.main import create_app
from services.soc.store import SQLiteSocStore
from shared.schemas import FlowDriftObservation


def test_read_only_demo_seeds_synthetic_incidents_and_blocks_mutations():
    app = create_app(
        store=SQLiteSocStore(":memory:"),
        read_only=True,
        seed_demo=True,
    )

    with TestClient(app) as client:
        health = client.get("/healthz")
        assert health.status_code == 200
        assert health.json()["read_only"] is True
        assert health.json()["demo_mode"] is True
        assert health.json()["seed_summary"]["scenario_count"] == 8
        assert health.json()["seed_summary"]["incident_count"] == 7

        incidents = client.get("/api/v1/incidents?limit=100")
        assert incidents.status_code == 200
        assert len(incidents.json()) == 7
        verdicts = {row["decision"]["final_verdict"] for row in incidents.json()}
        assert verdicts == {"NEEDS_HUMAN", "ESCALATE_BLOCK", "DISMISS_FP"}

        drift_rows = client.get("/api/v1/telemetry/flow-drift?limit=50")
        assert drift_rows.status_code == 200
        assert len(drift_rows.json()) == 1
        drift = drift_rows.json()[0]
        assert drift["scenario_id"] == "m8-benign-no-alert"
        assert drift["details"]["interpretation"] == "distribution change only; not an attack verdict"
        incident_record_ids = {
            record_id for row in incidents.json() for record_id in row["record_ids"]
        }
        assert drift["record_id"] not in incident_record_ids

        # All three SOC mutations are disabled in the hosted demo.
        assert client.post(
            "/api/v1/records",
            json={"record_type": "code_alert", "payload": {}},
        ).status_code == 405
        assert client.post(
            "/api/v1/incidents/correlate",
            json={"scenario_id": "public-demo-attempt"},
        ).status_code == 405

        incident_id = incidents.json()[0]["incident_id"]
        assert client.post(
            f"/api/v1/incidents/{incident_id}/triage"
        ).status_code == 405

        # Read endpoints remain available, while interactive API docs are hidden.
        detail = client.get(f"/api/v1/incidents/{incident_id}")
        assert detail.status_code == 200
        assert client.get("/docs").status_code == 404
        assert client.get("/openapi.json").status_code == 404


def test_seeded_demo_is_idempotent_across_restarts_with_same_database():
    store = SQLiteSocStore(":memory:")
    first = create_app(store=store, read_only=True, seed_demo=True)
    second = create_app(store=store, read_only=True, seed_demo=True)

    with TestClient(first) as client:
        first_count = len(client.get("/api/v1/incidents").json())
    with TestClient(second) as client:
        second_count = len(client.get("/api/v1/incidents").json())
        seed_summary = client.get("/healthz").json()["seed_summary"]

    assert first_count == 7
    assert second_count == 7
    assert seed_summary["records_inserted"] == 0

def test_read_only_flow_drift_feed_exposes_context_without_creating_incident():
    store = SQLiteSocStore(":memory:")
    observation = FlowDriftObservation(
        event_id="orphan-drift-event",
        scenario_id="orphan-drift-scenario",
        window_id="quic-window-001",
        detector="river_kswin",
        sample_count=120,
        feature_names=["mean_packet_bytes", "p95_iat_ms"],
        drift_features=["mean_packet_bytes"],
        feature_p_values={"mean_packet_bytes": 0.001, "p95_iat_ms": 0.002},
        family_alpha=0.01,
        per_feature_alpha=0.005,
        dataset_id="synthetic-drift-test",
    )
    store.add_record(
        "flow_drift_observation",
        observation,
        idempotency_payload=observation.model_dump(mode="json"),
    )
    app = create_app(store=store, read_only=True, seed_demo=False)

    with TestClient(app) as client:
        response = client.get("/api/v1/telemetry/flow-drift?limit=10")
        assert response.status_code == 200
        rows = response.json()
        assert len(rows) == 1
        assert rows[0]["record_id"] == "orphan-drift-event"
        assert rows[0]["record_type"] == "flow_drift_observation"
        assert rows[0]["details"]["interpretation"] == (
            "distribution change only; not an attack verdict"
        )
        assert rows[0]["details"]["payload_bytes_used"] is False
        assert client.get("/api/v1/incidents").json() == []
        assert client.get("/api/v1/telemetry/flow-drift?limit=501").status_code == 422


