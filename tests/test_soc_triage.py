from services.soc.correlator import ProvenanceCorrelator
from services.soc.sarif import build_sarif
from services.soc.triage import run_dialectical_triage
from shared.schemas import (
    CodeSliceAlert,
    DialecticalDecision,
    EncryptedFlowAlert,
    FlowDriftObservation,
    SandboxVerdict,
    SigmaRuleMatchEvent,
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
        # Bind the same deterministic verifier result to both sides of the
        # exact code<->flow chain, rather than only to the flow alert.
        event_id="code-event",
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
    assert len(incident.edges) == 3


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

def flow_drift_observation():
    return FlowDriftObservation(
        event_id="triage-drift-context",
        scenario_id="scenario",
        window_id="quic-window-001",
        sample_count=120,
        feature_names=[
            "mean_packet_bytes",
            "p95_iat_ms",
            "source_destination_byte_ratio",
            "packets_per_second",
        ],
        drift_features=["mean_packet_bytes", "p95_iat_ms"],
        feature_p_values={
            "mean_packet_bytes": 0.001,
            "p95_iat_ms": 0.002,
            "source_destination_byte_ratio": 0.5,
            "packets_per_second": 0.5,
        },
        family_alpha=0.01,
        per_feature_alpha=0.0025,
        dataset_id="CESNET-QUIC22",
    )


def test_drift_context_does_not_change_escalation_or_dismissal_decisions():
    escalation_records = [
        code_alert(),
        flow_alert(),
        verifier(VerificationVerdict.PASS_EXPLOIT),
    ]
    _, escalation_without_drift = run(escalation_records)
    _, escalation_with_drift = run(
        [*escalation_records, flow_drift_observation()]
    )
    assert escalation_with_drift.final_verdict == escalation_without_drift.final_verdict == "ESCALATE_BLOCK"
    assert escalation_with_drift.confidence == escalation_without_drift.confidence
    assert "distribution-change context only" in escalation_with_drift.challenger_rebuttal

    dismissal_records = [
        code_alert(0.2),
        flow_alert(0.3),
        verifier(VerificationVerdict.NO_EXPLOIT),
    ]
    _, dismissal_without_drift = run(dismissal_records)
    _, dismissal_with_drift = run(
        [*dismissal_records, flow_drift_observation()]
    )
    assert dismissal_with_drift.final_verdict == dismissal_without_drift.final_verdict == "DISMISS_FP"
    assert dismissal_with_drift.confidence == dismissal_without_drift.confidence
    assert "distribution-change context only" in dismissal_with_drift.challenger_rebuttal


def test_sarif_exports_drift_as_note_with_explicit_context_only_flags():
    records = [
        code_alert(),
        flow_alert(),
        verifier(VerificationVerdict.PASS_EXPLOIT),
        flow_drift_observation(),
    ]
    incident, decision = run(records)
    sarif = build_sarif(incident, decision, records)
    results = sarif["runs"][0]["results"]
    drift_results = [
        result for result in results
        if result["ruleId"] == "C2W.FLOW.DISTRIBUTION_DRIFT_CONTEXT"
    ]

    assert len(drift_results) == 1
    assert drift_results[0]["level"] == "note"
    assert drift_results[0]["properties"]["contextOnly"] is True
    assert drift_results[0]["properties"]["maliciousnessVerdict"] is False
    assert "not an attack or benign verdict" in drift_results[0]["message"]["text"]



def test_sigma_only_signal_always_requires_human_review():
    match = SigmaRuleMatchEvent(
        event_id="sigma-only-event",
        alert_id="sigma-only-event",
        source_event_id="missing-source-event",
        scenario_id="scenario",
        rule_id="rule-1",
        rule_version=1,
        rule_title="Test Sigma signal",
        rule_level="critical",
        rule_status="stable",
        rule_sha256="b" * 64,
        rule_tags=["attack.execution"],
        matched_selections=["selection"],
        source_name="security.xml",
        source_format="windows_event_xml",
        source_category="authentication",
    )
    incident, decision = run([match])

    assert incident.sigma_match_ids == ["sigma-only-event"]
    assert decision.final_verdict == "NEEDS_HUMAN"
    assert "rule-based telemetry signal" in decision.challenger_rebuttal
    assert decision.final_verdict not in {"ESCALATE_BLOCK", "DISMISS_FP"}

    sarif = build_sarif(incident, decision, [match])
    sigma_results = [
        result for result in sarif["runs"][0]["results"]
        if result["ruleId"] == "C2W.SIGMA.RULE_MATCH_CONTEXT"
    ]
    assert len(sigma_results) == 1
    assert sigma_results[0]["level"] == "note"
    assert sigma_results[0]["properties"]["contextOnly"] is True
    assert sigma_results[0]["properties"]["independentMaliciousnessVerdict"] is False

def test_partial_verifier_coverage_cannot_escalate_other_unverified_alerts():
    extra_code = code_alert().model_copy(
        update={
            "event_id": "additional-code-event",
            "alert_id": "additional-code-alert",
        }
    )
    records = [
        code_alert(),
        extra_code,
        flow_alert(),
        # This verifier binds the original code event and flow alert, but it
        # does not bind the additional code alert in the same incident.
        verifier(VerificationVerdict.PASS_EXPLOIT),
    ]
    _, decision = run(records)

    assert decision.final_verdict == "NEEDS_HUMAN"
    assert "additional-code-alert" in decision.challenger_rebuttal


def test_partial_verifier_coverage_cannot_dismiss_other_unverified_alerts():
    extra_flow = flow_alert(0.2).model_copy(
        update={
            "event_id": "additional-flow-event",
            "alert_id": "additional-flow-alert",
        }
    )
    records = [
        code_alert(0.2),
        flow_alert(0.2),
        extra_flow,
        # This verifier binds the code and original flow alert only.
        verifier(VerificationVerdict.NO_EXPLOIT),
    ]
    _, decision = run(records)

    assert decision.final_verdict == "NEEDS_HUMAN"
    assert "additional-flow-alert" in decision.challenger_rebuttal

