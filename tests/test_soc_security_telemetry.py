from __future__ import annotations

from shared.schemas import SecurityTelemetryEvent
from services.soc.correlator import ProvenanceCorrelator
from services.soc.models import get_record_type, summarize_record
from services.soc.store import SQLiteSocStore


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


def test_raw_telemetry_alone_does_not_create_a_security_incident():
    record = make_telemetry()
    try:
        ProvenanceCorrelator().correlate([record], record.scenario_id)
    except ValueError as exc:
        assert "alert" in str(exc).lower() or "correlat" in str(exc).lower()
    else:
        raise AssertionError("raw telemetry must not be promoted to an incident")
