from services.soc.correlator import ProvenanceCorrelator
from services.soc.sarif import build_sarif
from services.soc.triage import run_dialectical_triage
from shared.schemas import (
    CodeSliceAlert,
    DialecticalDecision,
    EncryptedFlowAlert,
    FlowDriftObservation,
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



def test_versioned_policy_thresholds_are_recorded_and_used_by_challenger_and_judge():
    from services.soc.policy import TriagePolicySnapshot

    records = [
        code_alert(0.65),
        flow_alert(0.60),
        verifier(VerificationVerdict.NO_EXPLOIT),
    ]
    incident = ProvenanceCorrelator().correlate(records, "scenario")

    _, default_decision = run(records)
    assert default_decision.final_verdict == "NEEDS_HUMAN"
    assert default_decision.triage_policy_version == 1
    assert default_decision.triage_policy_sha256 is not None

    custom_policy = TriagePolicySnapshot.build(
        version=2,
        settings={
            "code_dismiss_score_max": 0.8,
            "flow_dismiss_score_max": 0.8,
        },
        created_at="2026-12-11T12:00:00+00:00",
    )
    custom_decision = run_dialectical_triage(
        incident,
        records,
        use_langgraph=False,
        policy_snapshot=custom_policy.model_dump(mode="json"),
    )
    assert custom_decision.final_verdict == "DISMISS_FP"
    assert custom_decision.confidence == 0.90
    assert custom_decision.triage_policy_version == 2
    assert custom_decision.triage_policy_sha256 == custom_policy.sha256


def test_wider_score_thresholds_do_not_bypass_verification_or_provenance_gates():
    from services.soc.policy import TriagePolicySnapshot

    policy = TriagePolicySnapshot.build(
        version=3,
        settings={
            "code_dismiss_score_max": 1.0,
            "flow_dismiss_score_max": 1.0,
        },
        created_at="2026-12-11T12:00:00+00:00",
    )
    records_without_verification = [code_alert(0.1), flow_alert(0.1)]
    incident = ProvenanceCorrelator().correlate(records_without_verification, "scenario")
    decision = run_dialectical_triage(
        incident,
        records_without_verification,
        use_langgraph=False,
        policy_snapshot=policy.model_dump(mode="json"),
    )
    assert decision.final_verdict == "NEEDS_HUMAN"
    assert decision.triage_policy_version == 3
    assert decision.triage_policy_sha256 == policy.sha256


def test_detector_score_equal_to_configured_cutoff_is_not_eligible_for_dismissal():
    from services.soc.policy import TriagePolicySnapshot

    records = [
        code_alert(0.8),
        flow_alert(0.6),
        verifier(VerificationVerdict.NO_EXPLOIT),
    ]
    incident = ProvenanceCorrelator().correlate(records, "scenario")
    policy = TriagePolicySnapshot.build(
        version=4,
        settings={
            "code_dismiss_score_max": 0.8,
            "flow_dismiss_score_max": 0.8,
        },
        created_at="2026-12-11T12:00:00+00:00",
    )
    decision = run_dialectical_triage(
        incident,
        records,
        use_langgraph=False,
        policy_snapshot=policy.model_dump(mode="json"),
    )
    assert decision.final_verdict == "NEEDS_HUMAN"
