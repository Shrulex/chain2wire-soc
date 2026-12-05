from services.soc.correlator import ProvenanceCorrelator
from services.soc.sarif import build_sarif
from services.soc.triage import run_dialectical_triage
from shared.schemas import (
    CodeSliceAlert,
    DialecticalDecision,
    EncryptedFlowAlert,
    SandboxVerdict,
    VerificationVerdict,
)


def code_alert(score=0.9):
    return CodeSliceAlert(
        event_id="code-event",
        alert_id="code-alert",
        scenario_id="scenario",
        commit_sha="a" * 40,
        source="npm_pkg",
        repository="owner/repo",
        file_path="index.js",
        language="javascript",
        sink_symbol="child_process.exec",
        gnn_score=score,
        sliced_code="exec(input)",
        evidence_refs=["code://slice/1"],
    )


def flow_alert(score=0.9):
    return EncryptedFlowAlert(
        event_id="flow-event",
        alert_id="flow-alert",
        scenario_id="scenario",
        commit_sha="a" * 40,
        source="wire_flow",
        transport_protocol="quic",
        application_protocol="doh",
        anomaly_score=score,
        model_version="flow-model",
        flow_feature_ref="feature://capture/window",
        evidence_refs=["flow://window/1"],
    )


def verifier(verdict):
    return SandboxVerdict(
        verdict_id=f"sandbox-{verdict.value.lower()}",
        event_id="flow-event",
        alert_id="flow-alert",
        scenario_id="scenario",
        sandbox_type="fixture",
        verdict=verdict,
        harness_version="fixture-v1",
        execution_ms=25,
        transferred_bytes=64 if verdict == VerificationVerdict.PASS_EXPLOIT else 0,
        evidence_refs=["sandbox://result/1"],
    )


def run(records):
    incident = ProvenanceCorrelator().correlate(records, "scenario")
    decision = run_dialectical_triage(
        incident, records, use_langgraph=False
    )
    return incident, decision


def test_cross_layer_link_plus_positive_verification_escalates():
    records = [code_alert(), flow_alert(), verifier(VerificationVerdict.PASS_EXPLOIT)]
    incident, decision = run(records)

    assert decision.final_verdict == "ESCALATE_BLOCK"
    assert decision.confidence == 0.95
    assert len(incident.edges) == 2


def test_low_detector_scores_plus_only_no_exploit_can_dismiss():
    records = [
        code_alert(0.2),
        flow_alert(0.3),
        verifier(VerificationVerdict.NO_EXPLOIT),
    ]
    incident, decision = run(records)

    assert decision.final_verdict == "DISMISS_FP"
    assert decision.confidence == 0.90


def test_missing_explicit_cross_layer_link_blocks_auto_dismissal():
    records = [
        code_alert(0.2),
        flow_alert(0.3).model_copy(update={"commit_sha": "b" * 40}),
        verifier(VerificationVerdict.NO_EXPLOIT),
    ]
    _, decision = run(records)
    assert decision.final_verdict == "NEEDS_HUMAN"


def test_missing_verification_requires_human():
    records = [code_alert(), flow_alert()]
    _, decision = run(records)
    assert decision.final_verdict == "NEEDS_HUMAN"


def test_harness_error_timeout_and_inconclusive_never_become_benign():
    for verdict in (
        VerificationVerdict.HARNESS_ERROR,
        VerificationVerdict.TIMEOUT,
        VerificationVerdict.INCONCLUSIVE,
    ):
        _, decision = run([code_alert(), flow_alert(), verifier(verdict)])
        assert decision.final_verdict == "NEEDS_HUMAN"


def test_positive_sandbox_verdict_without_code_flow_edge_requires_human():
    records = [
        code_alert(),
        flow_alert().model_copy(update={"commit_sha": "c" * 40}),
        verifier(VerificationVerdict.PASS_EXPLOIT),
    ]
    _, decision = run(records)
    assert decision.final_verdict == "NEEDS_HUMAN"


def test_unrelated_sandbox_verdict_cannot_escalate_a_linked_code_flow_pair():
    records = [
        code_alert(),
        flow_alert(),
        verifier(VerificationVerdict.PASS_EXPLOIT).model_copy(
            update={
                "event_id": "unrelated-event",
                "alert_id": "unrelated-alert",
            }
        ),
    ]
    _, decision = run(records)
    assert decision.final_verdict == "NEEDS_HUMAN"


def test_unrelated_no_exploit_verdict_cannot_dismiss_low_score_alerts():
    records = [
        code_alert(0.2),
        flow_alert(0.3),
        verifier(VerificationVerdict.NO_EXPLOIT).model_copy(
            update={
                "event_id": "unrelated-event",
                "alert_id": "unrelated-alert",
            }
        ),
    ]
    _, decision = run(records)
    assert decision.final_verdict == "NEEDS_HUMAN"


def test_conflicting_exploit_and_no_exploit_verdicts_require_human():
    records = [
        code_alert(),
        flow_alert(),
        verifier(VerificationVerdict.PASS_EXPLOIT),
        verifier(VerificationVerdict.NO_EXPLOIT).model_copy(update={"verdict_id": "sandbox-no"}),
    ]
    _, decision = run(records)
    assert decision.final_verdict == "NEEDS_HUMAN"


def test_sarif_contains_code_flow_and_verification_results():
    records = [code_alert(), flow_alert(), verifier(VerificationVerdict.PASS_EXPLOIT)]
    incident, decision = run(records)
    sarif = build_sarif(incident, decision, records)

    assert sarif["version"] == "2.1.0"
    assert len(sarif["runs"][0]["results"]) == 3
    assert sarif["runs"][0]["properties"]["finalVerdict"] == "ESCALATE_BLOCK"


def test_sarif_schema_and_decision_model_are_json_serializable():
    records = [code_alert(), flow_alert(), verifier(VerificationVerdict.PASS_EXPLOIT)]
    _, decision = run(records)
    assert DialecticalDecision.model_validate_json(decision.model_dump_json()) == decision
