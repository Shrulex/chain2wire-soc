import pytest

pytest.importorskip("langgraph")

from services.soc.correlator import ProvenanceCorrelator
from services.soc.triage import run_dialectical_triage
from shared.schemas import CodeSliceAlert, EncryptedFlowAlert, SandboxVerdict, VerificationVerdict


def test_langgraph_backend_matches_deterministic_fallback():
    code = CodeSliceAlert(
        event_id="lg-code",
        alert_id="lg-code-alert",
        scenario_id="lg-scenario",
        commit_sha="d" * 40,
        source="npm_pkg",
        repository="owner/repo",
        file_path="index.js",
        language="javascript",
        sink_symbol="exec",
        gnn_score=0.9,
        sliced_code="exec(input)",
    )
    flow = EncryptedFlowAlert(
        event_id="lg-flow",
        alert_id="lg-flow-alert",
        scenario_id="lg-scenario",
        commit_sha="d" * 40,
        source="wire_flow",
        transport_protocol="quic",
        application_protocol="doh",
        anomaly_score=0.9,
        model_version="test",
        flow_feature_ref="feature://lg",
    )
    verdict = SandboxVerdict(
        event_id="lg-flow",
        alert_id="lg-flow-alert",
        scenario_id="lg-scenario",
        sandbox_type="fixture",
        verdict=VerificationVerdict.PASS_EXPLOIT,
        harness_version="test",
        execution_ms=1,
    )
    records = [code, flow, verdict]
    incident = ProvenanceCorrelator().correlate(records, "lg-scenario")
    direct = run_dialectical_triage(incident, records, use_langgraph=False)
    graph = run_dialectical_triage(incident, records, use_langgraph=True)

    assert graph.final_verdict == direct.final_verdict
    assert graph.linked_alert_ids == direct.linked_alert_ids
    assert graph.challenger_rebuttal == direct.challenger_rebuttal
