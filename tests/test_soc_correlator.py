import json

import pytest

from services.soc.correlator import ProvenanceCorrelator
from services.ingestion.normalization import normalize_batch
from shared.schemas import (
    ApplicationProtocol,
    CodeSliceAlert,
    EncryptedFlowAlert,
    FlowDriftObservation,
    SandboxVerdict,
    SecurityTelemetryEvent,
    ZeekConnectionEvent,
    SigmaRuleMatchEvent,
    VerificationVerdict,
)


def code_alert(**overrides):
    values = {
        "event_id": "code-event-001",
        "alert_id": "code-alert-001",
        "scenario_id": "scenario-001",
        "pr_id": "PR-12",
        "commit_sha": "a" * 40,
        "source": "npm_pkg",
        "repository": "owner/repo",
        "file_path": "package/index.js",
        "language": "javascript",
        "sink_symbol": "child_process.exec",
        "gnn_score": 0.83,
        "sliced_code": "exec(userInput)",
        "evidence_refs": ["artifact://code/slice-001"],
    }
    values.update(overrides)
    return CodeSliceAlert(**values)


def flow_alert(**overrides):
    values = {
        "event_id": "flow-event-001",
        "alert_id": "flow-alert-001",
        "scenario_id": "scenario-001",
        "commit_sha": "a" * 40,
        "source": "wire_flow",
        "transport_protocol": "quic",
        "application_protocol": ApplicationProtocol.DOH,
        "anomaly_score": 0.91,
        "model_version": "test-model",
        "flow_feature_ref": "feature://capture/window",
        "evidence_refs": ["artifact://flow/window-001"],
    }
    values.update(overrides)
    return EncryptedFlowAlert(**values)


def sandbox_verdict(**overrides):
    values = {
        "verdict_id": "sandbox-verdict-001",
        "event_id": "flow-event-001",
        "scenario_id": "scenario-001",
        "alert_id": "flow-alert-001",
        "sandbox_type": "synthetic-test",
        "verdict": VerificationVerdict.PASS_EXPLOIT,
        "harness_version": "test-harness",
        "execution_ms": 20,
        "transferred_bytes": 48,
        "evidence_refs": ["artifact://sandbox/evidence-001"],
    }
    values.update(overrides)
    return SandboxVerdict(**values)


def test_same_scenario_without_shared_provenance_does_not_create_edge():
    code = code_alert(commit_sha="b" * 40, pr_id="PR-12")
    flow = flow_alert(commit_sha="c" * 40, alert_id="other-alert")

    incident = ProvenanceCorrelator().correlate(
        [code, flow], "scenario-001"
    )

    assert incident.edges == []
    assert incident.linked_alert_ids == ["code-alert-001", "other-alert"]


def test_shared_commit_sha_creates_explicit_code_to_flow_edge():
    incident = ProvenanceCorrelator().correlate(
        [code_alert(), flow_alert()], "scenario-001"
    )

    assert len(incident.edges) == 1
    assert "commit_sha" in incident.edges[0].matched_keys
    assert incident.edges[0].relation == "explicit_provenance_match"
    assert incident.edges[0].relation_type == "source_lineage"


def test_exact_shared_evidence_reference_can_create_edge():
    code = code_alert(evidence_refs=["artifact://shared/evidence"])
    flow = flow_alert(commit_sha="c" * 40, evidence_refs=["artifact://shared/evidence"])

    incident = ProvenanceCorrelator().correlate([code, flow], "scenario-001")

    assert len(incident.edges) == 1
    assert incident.edges[0].matched_keys == ["evidence_refs"]
    assert incident.edges[0].relation_type == "evidence_reference"
    assert incident.edges[0].evidence_refs == ["artifact://shared/evidence"]


def test_sandbox_verdict_links_only_to_its_explicit_event_or_alert():
    code = code_alert(pr_id="owner/repo#pr-12")
    flow = flow_alert()
    verdict = sandbox_verdict()

    incident = ProvenanceCorrelator().correlate(
        [code, flow, verdict], "scenario-001"
    )

    sandbox_edges = [
        edge for edge in incident.edges
        if "sandbox.event_id" in edge.matched_keys or "sandbox.alert_id" in edge.matched_keys
    ]
    assert len(sandbox_edges) == 1
    assert sandbox_edges[0].relation_type == "verifier_binding"
    assert incident.sandbox_verdict_ids == ["sandbox-verdict-001"]


def test_records_from_another_scenario_are_excluded():
    code = code_alert()
    flow = flow_alert(scenario_id="scenario-002")

    incident = ProvenanceCorrelator().correlate(
        [code, flow], "scenario-001"
    )

    assert incident.record_ids == ["code-event-001"]
    assert incident.edges == []


def test_correlation_requires_at_least_one_detector_alert():
    with pytest.raises(ValueError, match="code or encrypted-flow"):
        ProvenanceCorrelator().correlate(
            [sandbox_verdict()], "scenario-001"
        )

def test_build_or_container_identity_is_classified_as_execution_lineage():
    incident = ProvenanceCorrelator().correlate(
        [code_alert(build_id="build-42"), flow_alert(build_id="build-42")],
        "scenario-001",
    )

    assert len(incident.edges) == 1
    assert incident.edges[0].relation_type == "execution_lineage"
    assert "build_id" in incident.edges[0].matched_keys


def test_execution_lineage_takes_precedence_but_retains_all_matched_keys():
    incident = ProvenanceCorrelator().correlate(
        [
            code_alert(build_id="build-42", container_id="container-42"),
            flow_alert(
                build_id="build-42",
                container_id="container-42",
                commit_sha="a" * 40,
            ),
        ],
        "scenario-001",
    )

    assert len(incident.edges) == 1
    assert incident.edges[0].relation_type == "execution_lineage"
    assert {"commit_sha", "build_id", "container_id"}.issubset(
        set(incident.edges[0].matched_keys)
    )


def test_legacy_serialized_edge_without_relation_type_remains_valid():
    from services.soc.models import CorrelationEdge

    edge = CorrelationEdge(
        edge_id="edge-legacy",
        scenario_id="scenario-001",
        source_record_id="code-event-001",
        target_record_id="flow-event-001",
        source_record_type="code_alert",
        target_record_type="flow_alert",
        matched_keys=["commit_sha"],
    )

    assert edge.relation == "explicit_provenance_match"
    assert edge.relation_type is None


def flow_drift_observation(**overrides):
    values = {
        "event_id": "drift-event-001",
        "scenario_id": "scenario-001",
        "window_id": "quic-week-44-000001",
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
    }
    values.update(overrides)
    return FlowDriftObservation(**values)


def test_drift_observation_is_preserved_as_context_without_becoming_an_alert():
    observation = flow_drift_observation()
    code = code_alert()
    flow = flow_alert()
    incident = ProvenanceCorrelator().correlate(
        [code, flow, observation], "scenario-001"
    )

    assert incident.drift_observation_ids == ["drift-event-001"]
    assert incident.linked_alert_ids == ["code-alert-001", "flow-alert-001"]
    assert len(incident.edges) == 1
    assert all(
        "drift-event-001" not in {edge.source_record_id, edge.target_record_id}
        for edge in incident.edges
    )


def test_drift_observation_alone_cannot_create_an_incident():
    with pytest.raises(ValueError, match="at least one code or encrypted-flow alert"):
        ProvenanceCorrelator().correlate(
            [flow_drift_observation()], "scenario-001"
        )


def test_drift_observation_links_only_with_explicit_provenance():
    observation = flow_drift_observation(commit_sha="a" * 40)
    incident = ProvenanceCorrelator().correlate(
        [code_alert(), flow_alert(), observation], "scenario-001"
    )

    drift_edges = [
        edge for edge in incident.edges
        if "drift-event-001" in {edge.source_record_id, edge.target_record_id}
    ]
    assert len(drift_edges) == 2
    assert all("commit_sha" in edge.matched_keys for edge in drift_edges)
    assert incident.drift_observation_ids == ["drift-event-001"]




def imported_build_telemetry(**overrides):
    values = {
        "repository": {"full_name": "owner/repo"},
        "github": {"pull_request": {"number": 12, "id": 987654321}},
        "git": {"commit": {"id": "a" * 40}},
        "build": {"id": "build-42"},
        "container": {"id": "container-42"},
        "host": {"name": "runner-17"},
        "event": {"category": "process", "action": "start"},
    }
    values.update(overrides)
    parsed = normalize_batch(
        json.dumps(values),
        file_format="json",
        source_name="ci-runner-security-event.json",
        scenario_id="scenario-001",
    )
    assert len(parsed.events) == 1
    return parsed.events[0]


def test_real_format_telemetry_joins_incident_only_through_exact_provenance():
    telemetry = imported_build_telemetry()
    code = code_alert(pr_id="owner/repo#pr-12", build_id="build-42", container_id="container-42")
    flow = flow_alert(build_id="build-42", container_id="container-42")

    incident = ProvenanceCorrelator().correlate(
        [code, flow, telemetry], "scenario-001"
    )

    telemetry_edges = [
        edge for edge in incident.edges
        if telemetry.event_id in {edge.source_record_id, edge.target_record_id}
    ]
    assert len(telemetry_edges) == 2
    assert all(edge.relation_type == "execution_lineage" for edge in telemetry_edges)
    assert all({"build_id", "container_id"}.issubset(set(edge.matched_keys)) for edge in telemetry_edges)
    assert any("pr_id" in edge.matched_keys and "commit_sha" in edge.matched_keys for edge in telemetry_edges)
    assert telemetry.event_id in incident.record_ids
    assert incident.linked_alert_ids == ["code-alert-001", "flow-alert-001"]


def test_same_scenario_and_close_timestamps_do_not_link_unrelated_telemetry():
    telemetry = imported_build_telemetry(
        github={"pull_request": {"number": 999}},
        git={"commit": {"id": "f" * 40}},
        build={"id": "unrelated-build"},
        container={"id": "unrelated-container"},
    )
    code = code_alert()
    flow = flow_alert()

    incident = ProvenanceCorrelator().correlate(
        [code, flow, telemetry], "scenario-001"
    )

    telemetry_edges = [
        edge for edge in incident.edges
        if telemetry.event_id in {edge.source_record_id, edge.target_record_id}
    ]
    assert telemetry_edges == []
    # The existing code-to-flow edge is supported by the exact shared commit,
    # not by the shared scenario or event time.
    assert len(incident.edges) == 1
    assert incident.edges[0].matched_keys == ["commit_sha"]


def test_external_telemetry_and_build_metadata_without_alerts_cannot_create_incident():
    from shared.schemas import BuildScenarioEvent

    telemetry = imported_build_telemetry()
    build = BuildScenarioEvent(
        event_id="build-event-42",
        scenario_id="scenario-001",
        repository="owner/repo",
        commit_sha="a" * 40,
        build_id="build-42",
        container_id="container-42",
        package_manager="npm",
        scenario_kind="benign",
    )
    with pytest.raises(ValueError, match="at least one code or encrypted-flow alert"):
        ProvenanceCorrelator().correlate([build, telemetry], "scenario-001")


def sigma_match(source_event_id="source-telemetry-001", **overrides):
    values = {
        "event_id": "sigma-match-001",
        "alert_id": "sigma-match-001",
        "source_event_id": source_event_id,
        "scenario_id": "scenario-001",
        "rule_id": "9eb99343-d336-4020-a3cd-67f3819e68ee",
        "rule_version": 1,
        "rule_title": "Account Tampering",
        "rule_level": "medium",
        "rule_status": "test",
        "rule_sha256": "a" * 64,
        "rule_tags": ["attack.initial-access"],
        "matched_selections": ["selection_eid"],
        "source_name": "security-export.xml",
        "source_format": "windows_event_xml",
        "source_category": "authentication",
    }
    values.update(overrides)
    return SigmaRuleMatchEvent(**values)


def test_sigma_match_correlates_only_to_its_exact_source_event():
    from shared.schemas import SecurityTelemetryEvent

    source = SecurityTelemetryEvent(
        event_id="source-telemetry-001",
        scenario_id="scenario-001",
        source_name="security-export.xml",
        source_format="xml",
        canonical_record_sha256="1" * 64,
        category="authentication",
    )
    unrelated = SecurityTelemetryEvent(
        event_id="source-telemetry-002",
        scenario_id="scenario-001",
        source_name="other.xml",
        source_format="xml",
        canonical_record_sha256="2" * 64,
        category="authentication",
    )
    match = sigma_match()

    incident = ProvenanceCorrelator().correlate(
        [source, unrelated, match], "scenario-001"
    )

    assert incident.sigma_match_ids == ["sigma-match-001"]
    assert incident.linked_alert_ids == ["sigma-match-001"]
    assert len(incident.edges) == 1
    assert incident.edges[0].matched_keys == ["sigma.source_event_id"]
    assert incident.edges[0].relation_type == "evidence_reference"
    assert {incident.edges[0].source_record_id, incident.edges[0].target_record_id} == {
        "source-telemetry-001", "sigma-match-001"
    }


def test_sigma_match_with_missing_source_event_remains_unlinked_context():
    from shared.schemas import SecurityTelemetryEvent

    source = SecurityTelemetryEvent(
        event_id="actual-source-event",
        scenario_id="scenario-001",
        source_name="security-export.xml",
        source_format="xml",
        canonical_record_sha256="3" * 64,
        category="authentication",
    )
    match = sigma_match(source_event_id="different-event-id")

    incident = ProvenanceCorrelator().correlate([source, match], "scenario-001")

    assert incident.edges == []
    assert incident.sigma_match_ids == ["sigma-match-001"]


def _telemetry(**overrides):
    values = {
        "event_id": "telemetry-001",
        "scenario_id": "scenario-001",
        "timestamp": "2026-12-20T10:00:00Z",
        "source_name": "suricata",
        "source_format": "suricata-eve-json",
        "canonical_record_sha256": "a" * 64,
        "timestamp_quality": "source",
        "category": "network",
        "src_ip": "192.0.2.10",
        "src_port": 53000,
        "dst_ip": "198.51.100.20",
        "dst_port": 443,
        "protocol": "tcp",
    }
    values.update(overrides)
    return SecurityTelemetryEvent(**values)


def _zeek(**overrides):
    values = {
        "event_id": "zeek-001",
        "scenario_id": "scenario-001",
        "timestamp": "2026-12-20T10:00:02Z",
        "zeek_uid": "Ctest001",
        "src_ip": "192.0.2.10",
        "src_port": 53000,
        "dst_ip": "198.51.100.20",
        "dst_port": 443,
        "transport_protocol": "tcp",
        "application_protocol": "https",
    }
    values.update(overrides)
    return ZeekConnectionEvent(**values)


def test_endpoint_and_time_match_is_context_not_causal_edge():
    incident = ProvenanceCorrelator(context_window_seconds=5).correlate(
        [code_alert(commit_sha="b" * 40), flow_alert(commit_sha="c" * 40),
         _telemetry(), _zeek()],
        "scenario-001",
    )
    assert incident.edges == []
    assert len(incident.contextual_associations) == 1
    association = incident.contextual_associations[0]
    assert association.status == "matched"
    assert association.target_record_id == "zeek-001"
    assert association.relation == "endpoint_tuple_within_time_window_non_causal"
    assert association.time_delta_seconds == pytest.approx(2.0)


def test_context_match_rejects_ingest_time_as_source_causality():
    incident = ProvenanceCorrelator().correlate(
        [code_alert(), _telemetry(timestamp_quality="ingest_time"), _zeek()],
        "scenario-001",
    )
    assert incident.contextual_associations == []


def test_context_match_reports_ambiguous_port_reuse_without_selecting_target():
    second = _zeek(
        event_id="zeek-002",
        zeek_uid="Ctest002",
        timestamp="2026-12-20T10:00:03Z",
    )
    incident = ProvenanceCorrelator().correlate(
        [code_alert(), _telemetry(), _zeek(), second],
        "scenario-001",
    )
    assert len(incident.contextual_associations) == 1
    association = incident.contextual_associations[0]
    assert association.status == "ambiguous"
    assert association.target_record_id is None
    assert set(association.candidate_record_ids) == {"zeek-001", "zeek-002"}


def test_context_match_requires_full_endpoint_tuple_and_transport():
    partial = _telemetry(dst_port=None)
    incident = ProvenanceCorrelator().correlate(
        [code_alert(), partial, _zeek()],
        "scenario-001",
    )
    assert incident.contextual_associations == []


def test_context_window_must_be_bounded_and_finite():
    for value in (0, -1, 301, float("nan"), float("inf"), True):
        with pytest.raises(ValueError, match="context_window_seconds"):
            ProvenanceCorrelator(context_window_seconds=value)



def test_context_match_does_not_join_nat_translated_endpoint_without_explicit_mapping():
    translated = _zeek(src_ip="203.0.113.77", src_port=62000)
    incident = ProvenanceCorrelator(context_window_seconds=5).correlate(
        [code_alert(), _telemetry(), translated],
        "scenario-001",
    )
    assert incident.contextual_associations == []


def test_context_match_accepts_reversed_endpoint_direction_as_non_causal_context():
    reversed_direction = _zeek(
        src_ip="198.51.100.20", src_port=443,
        dst_ip="192.0.2.10", dst_port=53000,
    )
    incident = ProvenanceCorrelator(context_window_seconds=5).correlate(
        [code_alert(), _telemetry(), reversed_direction],
        "scenario-001",
    )
    assert len(incident.contextual_associations) == 1
    association = incident.contextual_associations[0]
    assert association.status == "matched"
    assert association.target_record_id == "zeek-001"
    assert association.relation == "endpoint_tuple_within_time_window_non_causal"
    assert incident.edges == []


def test_context_match_rejects_clock_skew_outside_the_source_time_window():
    skewed = _zeek(timestamp="2026-12-20T10:05:00Z")
    incident = ProvenanceCorrelator(context_window_seconds=5).correlate(
        [code_alert(), _telemetry(), skewed],
        "scenario-001",
    )
    assert incident.contextual_associations == []


def test_context_match_does_not_select_between_duplicate_zeek_rows():
    duplicate = _zeek(event_id="zeek-duplicate", zeek_uid="Ctest001")
    incident = ProvenanceCorrelator(context_window_seconds=5).correlate(
        [code_alert(), _telemetry(), _zeek(), duplicate],
        "scenario-001",
    )
    assert len(incident.contextual_associations) == 1
    association = incident.contextual_associations[0]
    assert association.status == "ambiguous"
    assert association.target_record_id is None
    assert set(association.candidate_record_ids) == {"zeek-001", "zeek-duplicate"}
