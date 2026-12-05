import pytest

from services.soc.correlator import ProvenanceCorrelator
from shared.schemas import (
    ApplicationProtocol,
    CodeSliceAlert,
    EncryptedFlowAlert,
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


def test_exact_shared_evidence_reference_can_create_edge():
    code = code_alert(evidence_refs=["artifact://shared/evidence"])
    flow = flow_alert(commit_sha="c" * 40, evidence_refs=["artifact://shared/evidence"])

    incident = ProvenanceCorrelator().correlate([code, flow], "scenario-001")

    assert len(incident.edges) == 1
    assert incident.edges[0].matched_keys == ["evidence_refs"]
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
