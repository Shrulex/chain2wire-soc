import pytest

from services.soc.models import CorrelatedIncident
from services.soc.store import RecordConflictError, SQLiteSocStore
from shared.schemas import CodeSliceAlert, DialecticalDecision, SandboxVerdict, VerificationVerdict


def make_code(**overrides):
    values = {
        "event_id": "event-001",
        "scenario_id": "scenario-001",
        "source": "npm_pkg",
        "repository": "owner/repo",
        "file_path": "package/index.js",
        "language": "javascript",
        "sink_symbol": "exec",
        "gnn_score": 0.2,
        "sliced_code": "exec(x)",
    }
    values.update(overrides)
    return CodeSliceAlert(**values)


def test_record_insert_is_idempotent(tmp_path):
    store = SQLiteSocStore(tmp_path / "soc.sqlite")
    record = make_code()

    assert store.add_record("code_alert", record) is True
    assert store.add_record("code_alert", record) is False
    assert len(store.records_for_scenario("scenario-001")) == 1


def test_same_record_id_with_different_payload_conflicts():
    store = SQLiteSocStore()
    store.add_record("code_alert", make_code())

    with pytest.raises(RecordConflictError):
        store.add_record("code_alert", make_code(gnn_score=0.8))


def test_incident_and_decision_round_trip():
    store = SQLiteSocStore()
    incident = CorrelatedIncident(
        incident_id="incident-001",
        scenario_id="scenario-001",
        record_ids=["event-001"],
        linked_alert_ids=["event-001"],
    )
    store.save_incident(incident)
    assert store.get_incident("incident-001") == incident

    decision = DialecticalDecision(
        incident_id="incident-001",
        scenario_id="scenario-001",
        linked_alert_ids=["event-001"],
        investigator_hypothesis="test hypothesis",
        challenger_rebuttal="test rebuttal",
        final_verdict="NEEDS_HUMAN",
        confidence=0.5,
    )
    store.save_decision(decision)
    assert store.get_decision("incident-001") == decision


def test_record_type_is_part_of_idempotency_digest():
    store = SQLiteSocStore()
    record = make_code()
    store.add_record("code_alert", record)

    second_record_type = SandboxVerdict(
        verdict_id=record.event_id,
        event_id="source-event",
        scenario_id="scenario-001",
        alert_id="alert-001",
        sandbox_type="fixture",
        verdict=VerificationVerdict.NO_EXPLOIT,
        harness_version="test",
        execution_ms=1,
    )
    with pytest.raises(RecordConflictError):
        store.add_record("sandbox_verdict", second_record_type)


def test_record_type_must_match_validated_model():
    store = SQLiteSocStore()
    with pytest.raises(ValueError, match="does not match"):
        store.add_record("flow_alert", make_code())
