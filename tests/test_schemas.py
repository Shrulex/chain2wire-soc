from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from shared.schemas import (
    ApplicationProtocol,
    CodeSliceAlert,
    EncryptedFlowAlert,
    LayerSource,
    SandboxVerdict,
    TransportProtocol,
    VerificationVerdict,
)


def test_code_alert_has_shared_envelope_and_score_bounds():
    alert = CodeSliceAlert(
        scenario_id="scenario-001",
        pr_id="pr-42",
        commit_sha="a" * 40,
        source=LayerSource.NPM_PKG,
        repository="owner/repo",
        file_path="package/index.js",
        language="javascript",
        sink_symbol="child_process.exec",
        gnn_score=0.82,
        sliced_code="exec(command)",
    )
    assert alert.event_id
    assert alert.schema_version == "0.1.0"
    assert alert.timestamp.tzinfo is not None
    assert alert.gnn_score == 0.82


def test_code_alert_rejects_out_of_range_score():
    with pytest.raises(ValidationError):
        CodeSliceAlert(
            scenario_id="s1", source="npm_pkg", repository="a/b",
            file_path="x.js", language="javascript", sink_symbol="exec",
            gnn_score=1.2, sliced_code="x",
        )


def test_flow_separates_transport_from_application_protocol():
    alert = EncryptedFlowAlert(
        scenario_id="s1",
        transport_protocol=TransportProtocol.QUIC,
        application_protocol=ApplicationProtocol.DOH,
        anomaly_score=0.91,
        model_version="mock-0.1",
        flow_feature_ref="artifact://flow-001",
    )
    assert alert.transport_protocol == "quic"
    assert alert.application_protocol == "doh"


@pytest.mark.parametrize(
    "verdict",
    [
        VerificationVerdict.PASS_EXPLOIT,
        VerificationVerdict.NO_EXPLOIT,
        VerificationVerdict.HARNESS_ERROR,
        VerificationVerdict.TIMEOUT,
        VerificationVerdict.INCONCLUSIVE,
    ],
)
def test_all_verification_outcomes_are_preserved(verdict):
    result = SandboxVerdict(
        event_id="event-1",
        scenario_id="s1",
        alert_id="alert-1",
        sandbox_type="package_trace",
        verdict=verdict,
        harness_version="worker-0.1",
        execution_ms=25,
    )
    assert result.verdict == verdict.value


def test_naive_timestamp_is_rejected():
    with pytest.raises(ValidationError):
        CodeSliceAlert(
            event_id="event-1",
            scenario_id="s1",
            timestamp=datetime(2026, 12, 4),
            source="npm_pkg",
            repository="a/b",
            file_path="x.js",
            language="javascript",
            sink_symbol="exec",
            gnn_score=0.5,
            sliced_code="x",
        )
