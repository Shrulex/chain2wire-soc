import pytest

from services.soc.correlator import ProvenanceCorrelator
from shared.schemas import (
    ApplicationProtocol,
    CodeSliceAlert,
    EncryptedFlowAlert,
    FlowDriftObservation,
    SandboxVerdict,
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
    code = code_alert()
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

