from __future__ import annotations

from shared.schemas import SecurityTelemetryEvent
from services.soc.correlator import ProvenanceCorrelator
from services.soc.models import get_record_type, summarize_record
from services.soc.store import SQLiteSocStore
from services.soc.main import create_app
from fastapi.testclient import TestClient


def make_telemetry(**overrides):
    values = {
        "event_id": "telemetry-abc123",
        "scenario_id": "batch-1",
        "source_name": "zeek-conn.log",
        "source_format": "zeek-jsonl",
        "canonical_record_sha256": "a" * 64,
        "timestamp_quality": "source",
        "category": "network",
        "action": "connection",
        "severity": None,
        "outcome": "unknown",
        "host_name": "sensor-1",
        "pr_id": "PR-417",
        "commit_sha": "a" * 40,
        "build_id": "build-42",
        "container_id": "container-42",
        "src_ip": "192.168.4.76",
        "dst_ip": "31.3.245.133",
        "src_port": 46378,
        "dst_port": 80,
        "protocol": "tcp",
        "attributes": {"zeek_uid": "C5bLoe2Mvxqhawzqqd"},
    }
    values.update(overrides)
    return SecurityTelemetryEvent(**values)


def test_telemetry_event_round_trips_through_soc_store_and_summary():
    store = SQLiteSocStore()
    record = make_telemetry()
    assert get_record_type(record) == "security_telemetry"
    assert store.add_record("security_telemetry", record) is True
    stored = store.records_by_type("security_telemetry", limit=10)
    assert stored == [record]
    summary = summarize_record(stored[0])
    assert summary["record_type"] == "security_telemetry"
    assert summary["details"]["destination_ip"] == "31.3.245.133"
    assert summary["details"]["timestamp_quality"] == "source"
    assert summary["provenance"] == {
        "pr_id": "PR-417", "commit_sha": "a" * 40,
        "build_id": "build-42", "container_id": "container-42",
    }


def test_raw_telemetry_alone_does_not_create_a_security_incident():
    record = make_telemetry()
    try:
        ProvenanceCorrelator().correlate([record], record.scenario_id)
    except ValueError as exc:
        assert "alert" in str(exc).lower() or "correlat" in str(exc).lower()
    else:
        raise AssertionError("raw telemetry must not be promoted to an incident")



def test_soc_api_accepts_and_lists_normalized_security_telemetry():
    store = SQLiteSocStore()
    app = create_app(store=store, read_only=False, seed_demo=False)
    record = make_telemetry()
    with TestClient(app) as client:
        written = client.post(
            "/api/v1/records",
            json={"record_type": "security_telemetry", "payload": record.model_dump(mode="json")},
        )
        listed = client.get("/api/v1/telemetry/events?limit=50")
        incidents = client.get("/api/v1/incidents?limit=50")
    assert written.status_code == 200
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert listed.json()[0]["record_type"] == "security_telemetry"
    assert listed.json()[0]["provenance"]["build_id"] == "build-42"
    assert incidents.json() == []
