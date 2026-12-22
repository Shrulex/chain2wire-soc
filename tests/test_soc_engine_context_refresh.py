from __future__ import annotations

from services.soc.engine import SharedSocEngine
from services.soc.store import SQLiteSocStore
from shared.schemas import (
    CodeSliceAlert,
    EncryptedFlowAlert,
    SecurityTelemetryEvent,
    ZeekConnectionEvent,
)


def test_late_telemetry_and_zeek_context_refresh_one_existing_incident():
    store = SQLiteSocStore(":memory:")
    engine = SharedSocEngine(store)
    scenario_id = "live-investigation-417"

    code = CodeSliceAlert(
        event_id="code-417",
        alert_id="code-alert-417",
        scenario_id=scenario_id,
        pr_id="owner/repo#pr-417",
        commit_sha="a" * 40,
        source="npm_pkg",
        repository="owner/repo",
        file_path="package/index.js",
        language="javascript",
        sink_symbol="child_process.exec",
        gnn_score=0.8,
        sliced_code="exec(userInput)",
        evidence_refs=["artifact://code/417"],
    )
    flow = EncryptedFlowAlert(
        event_id="flow-417",
        alert_id="flow-alert-417",
        scenario_id=scenario_id,
        commit_sha="b" * 40,
        source="wire_flow",
        transport_protocol="tcp",
        application_protocol="https",
        anomaly_score=0.9,
        model_version="test-model",
        flow_feature_ref="feature://flow/417",
        evidence_refs=["artifact://flow/417"],
    )

    engine.ingest("code_alert", code.model_dump(mode="json"))
    initial = engine.ingest("flow_alert", flow.model_dump(mode="json"))["incident"]
    initial_id = initial["incident_id"]
    assert initial["contextual_associations"] == []
    assert len(store.list_incidents()) == 1

    telemetry = SecurityTelemetryEvent(
        event_id="telemetry-417",
        scenario_id=scenario_id,
        timestamp="2026-12-20T10:00:00Z",
        source_name="suricata-east",
        source_format="suricata-eve-json",
        canonical_record_sha256="c" * 64,
        timestamp_quality="source",
        category="network",
        src_ip="192.0.2.10",
        src_port=53000,
        dst_ip="198.51.100.20",
        dst_port=443,
        protocol="tcp",
    )
    after_telemetry = engine.ingest(
        "security_telemetry", telemetry.model_dump(mode="json")
    )["incident"]
    assert after_telemetry["incident_id"] == initial_id
    assert after_telemetry["contextual_associations"] == []

    zeek = ZeekConnectionEvent(
        event_id="zeek-417",
        scenario_id=scenario_id,
        timestamp="2026-12-20T10:00:02Z",
        zeek_uid="C417",
        src_ip="192.0.2.10",
        src_port=53000,
        dst_ip="198.51.100.20",
        dst_port=443,
        transport_protocol="tcp",
        application_protocol="https",
    )
    refreshed = engine.ingest(
        "zeek_connection", zeek.model_dump(mode="json")
    )["incident"]

    assert refreshed["incident_id"] == initial_id
    assert len(refreshed["contextual_associations"]) == 1
    association = refreshed["contextual_associations"][0]
    assert association["status"] == "matched"
    assert association["source_record_id"] == "telemetry-417"
    assert association["target_record_id"] == "zeek-417"
    assert len(store.list_incidents()) == 1
    stored = store.get_incident_by_scenario(scenario_id)
    assert stored is not None
    assert stored.incident_id == initial_id
    assert "zeek-417" in stored.record_ids
    store.close()
