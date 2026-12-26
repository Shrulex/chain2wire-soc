"""Real PostgreSQL integration tests for LIVE TTA.

Set LIVE_TTA_TEST_DATABASE_URL to an isolated disposable PostgreSQL database.
The dedicated GitHub Actions workflow provisions PostgreSQL and runs this file.
"""
from __future__ import annotations

import json
import os
from concurrent.futures import ThreadPoolExecutor

import pytest

DATABASE_URL = os.getenv("LIVE_TTA_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not DATABASE_URL, reason="requires disposable PostgreSQL service")

psycopg = pytest.importorskip("psycopg")
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from shared.jwt_rbac import SocPrincipal
from services.live.postgres import apply_migrations
from services.live.tta_quarantine import (
    PostgresTtaQuarantine,
    TtaAuthorizationError,
    TtaCandidateConflict,
    TtaStaleModelVersion,
)


@pytest.fixture()
def pool():
    assert DATABASE_URL
    apply_migrations(DATABASE_URL)
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("TRUNCATE live_tta_audit, live_tta_candidates, live_tta_model_state CASCADE")
    value = ConnectionPool(
        DATABASE_URL, min_size=1, max_size=8,
        kwargs={"autocommit": False, "row_factory": dict_row}, open=True,
    )
    try:
        yield value
    finally:
        value.close()


@pytest.fixture()
def gate(pool):
    value = PostgresTtaQuarantine(pool, model_id="wire-v1", initial_mean=[0.0, 0.0], feature_names=["mean_packet_bytes", "p95_iat_ms"])
    value.initialize()
    return value


def principal(subject="reviewer-1", role="Analyst", tenant="LIVE"):
    return SocPrincipal(subject, tenant, role, "jti-"+subject, "https://issuer.test", "chain2wire-live", 2_000_000_000)


def insert_source_event(gate, event_id, event_type="flow_alert"):
    with gate.pool.connection() as conn:
        conn.execute(
            """INSERT INTO live_events
               (tenant_id,event_id,event_type,scenario_id,occurred_at,payload,
                raw_bucket,raw_object_key,raw_sha256,raw_size_bytes)
               VALUES ('LIVE',%s,%s,'tta-test',now(),%s::jsonb,
                       'tta-test',%s,repeat('0',64),1)
               ON CONFLICT (tenant_id,event_id) DO NOTHING""",
            (event_id, event_type, json.dumps({"event_id": event_id, "event_type": event_type, "scenario_id": "tta-test", "anomaly_score": 0.01}),
             "sha256/" + ("0" * 64)),
        )


def insert_drift_event(gate, event_id="drift-1", *, scenario_id="tta-test", drift_features=None, feature_values=None):
    payload = {
        "event_id": event_id, "event_type": "flow_drift_observation",
        "scenario_id": scenario_id, "window_id": "window-tta-1", "sample_count": 120,
        "feature_names": ["mean_packet_bytes", "p95_iat_ms"],
        "feature_values": feature_values if feature_values is not None else {"mean_packet_bytes": 0.1, "p95_iat_ms": 0.2},
        "drift_features": drift_features if drift_features is not None else ["mean_packet_bytes"],
        "feature_p_values": {"mean_packet_bytes": 0.001, "p95_iat_ms": 0.5},
        "family_alpha": 0.01, "per_feature_alpha": 0.005,
        "payload_bytes_used": False, "attack_labels_present": False,
        "online_model_adaptation": False,
    }
    with gate.pool.connection() as conn:
        conn.execute(
            """INSERT INTO live_events
               (tenant_id,event_id,event_type,scenario_id,occurred_at,payload,
                raw_bucket,raw_object_key,raw_sha256,raw_size_bytes)
               VALUES ('LIVE',%s,'flow_drift_observation',%s,now(),%s::jsonb,
                       'tta-test',%s,repeat('1',64),1)
               ON CONFLICT (tenant_id,event_id) DO NOTHING""",
            (event_id, scenario_id, json.dumps(payload), "sha256/" + ("1" * 64)),
        )


def stage(gate, source="evt-1", actor=None, drift_event=None):
    drift_event = drift_event or f"drift-{source}"
    insert_source_event(gate, source)
    insert_drift_event(gate, drift_event)
    return gate.stage(
        [0.1, 0.2], feature_names=["mean_packet_bytes", "p95_iat_ms"],
        drift_event_id=drift_event, anomaly_score=0.01,
        source_event_id=source,
        principal=actor or principal(subject="stager-1", role="Analyst"),
    )


def test_unreviewed_candidate_does_not_change_model(gate):
    before = gate.state()
    candidate = stage(gate)
    assert candidate["status"] == "quarantined"
    assert gate.state() == before


def test_caller_cannot_forge_reviewer_authorized_boolean(gate):
    candidate = stage(gate)
    with pytest.raises(TypeError):
        gate.review(candidate["candidate_id"], reviewer_id="attacker",
                    reviewer_authorized=True, benign_confirmed=True, review_reason="independent reviewer checked persisted evidence and supporting context", expected_model_version=0)


def test_wrong_role_and_cross_tenant_cannot_stage_or_review(gate):
    with pytest.raises(TtaAuthorizationError):
        stage(gate, actor=principal(role="Read-Only"))
    candidate = stage(gate)
    with pytest.raises(TtaAuthorizationError):
        gate.review(candidate["candidate_id"], principal=principal(tenant="OTHER"),
                    benign_confirmed=True, review_reason="independent reviewer checked persisted evidence and supporting context", expected_model_version=0)


def test_unauthorized_role_cannot_approve(gate):
    candidate = stage(gate)
    with pytest.raises(TtaAuthorizationError):
        gate.review(candidate["candidate_id"], principal=principal(role="Ingestor"),
                    benign_confirmed=True, review_reason="independent reviewer checked persisted evidence and supporting context", expected_model_version=0)
    assert gate.state()["model_version"] == 0



def test_candidate_stager_cannot_approve_own_tta_candidate(gate):
    candidate = stage(gate, actor=principal(subject="same-operator", role="Analyst"))
    with pytest.raises(TtaAuthorizationError, match="different authenticated operators"):
        gate.review(
            candidate["candidate_id"],
            principal=principal(subject="same-operator", role="Analyst"),
            benign_confirmed=True, review_reason="independent reviewer checked persisted evidence and supporting context", expected_model_version=0,
        )
    assert gate.state()["model_version"] == 0
    assert gate.list_candidates(status="pending")[0]["candidate_id"] == candidate["candidate_id"]


def test_malicious_or_unconfirmed_candidate_is_rejected(gate):
    candidate = stage(gate)
    result = gate.review(candidate["candidate_id"], principal=principal(),
                         benign_confirmed=False, review_reason="independent reviewer checked persisted evidence and supporting context", expected_model_version=0)
    assert result["status"] == "rejected"
    assert gate.state()["model_version"] == 0


def test_duplicate_stage_is_idempotent_and_no_double_commit(gate):
    first = stage(gate)
    second = stage(gate)
    assert first["candidate_id"] == second["candidate_id"]
    assert second["status"] == "duplicate"
    result = gate.review(first["candidate_id"], principal=principal(),
                         benign_confirmed=True, review_reason="independent reviewer checked persisted evidence and supporting context", expected_model_version=0)
    assert result["model_version"] == 1
    with pytest.raises(TtaCandidateConflict):
        gate.review(first["candidate_id"], principal=principal(),
                    benign_confirmed=True, review_reason="independent reviewer checked persisted evidence and supporting context", expected_model_version=1)


def test_stale_model_version_is_rejected(gate):
    candidate = stage(gate)
    gate.review(candidate["candidate_id"], principal=principal(),
                benign_confirmed=True, review_reason="independent reviewer checked persisted evidence and supporting context", expected_model_version=0)
    next_candidate = stage(gate, source="evt-2")
    with pytest.raises(TtaStaleModelVersion):
        gate.review(next_candidate["candidate_id"], principal=principal(),
                    benign_confirmed=True, review_reason="independent reviewer checked persisted evidence and supporting context", expected_model_version=0)
    assert gate.state()["model_version"] == 1


def test_concurrent_approval_commits_exactly_once(gate):
    candidate = stage(gate)
    def approve():
        try:
            return gate.review(candidate["candidate_id"], principal=principal(),
                               benign_confirmed=True, review_reason="independent reviewer checked persisted evidence and supporting context", expected_model_version=0)["status"]
        except (TtaCandidateConflict, TtaStaleModelVersion):
            return "conflict"
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: approve(), range(2)))
    assert results.count("approved") == 1
    assert results.count("conflict") == 1
    assert gate.state()["model_version"] == 1


def test_rollback_requires_admin_and_restores_initial_model(gate):
    candidate = stage(gate)
    gate.review(candidate["candidate_id"], principal=principal(),
                benign_confirmed=True, review_reason="independent reviewer checked persisted evidence and supporting context", expected_model_version=0)
    with pytest.raises(TtaAuthorizationError):
        gate.rollback(principal=principal(), expected_model_version=1)
    result = gate.rollback(principal=principal(role="Admin"), expected_model_version=1)
    assert result["model_version"] == 2
    assert gate.state()["mean"] == [0.0, 0.0]
    assert gate.state()["variance"] == [1.0, 1.0]


def test_audit_hash_chain_and_restart_recovery(gate, pool):
    candidate = stage(gate)
    gate.review(candidate["candidate_id"], principal=principal(),
                benign_confirmed=True, review_reason="independent reviewer checked persisted evidence and supporting context", expected_model_version=0)
    before = gate.state()
    restarted = PostgresTtaQuarantine(pool, model_id="wire-v1", initial_mean=[0.0, 0.0], feature_names=["mean_packet_bytes", "p95_iat_ms"])
    assert restarted.state() == before
    rows = restarted.audit_entries()
    assert [row["action"] for row in rows] == ["staged", "approved"]
    assert restarted.verify_audit_chain()["valid"] is True
    previous = None
    import hashlib, json
    for row in rows:
        details = row["details"]
        if isinstance(details, str):
            details = json.loads(details)
        payload = {
            "tenant_id": row["tenant_id"], "candidate_id": row["candidate_id"],
            "action": row["action"], "actor_subject": row["actor_subject"],
            "actor_role": row["actor_role"], "model_version": row["model_version"],
            "details": details, "previous_hash": row["previous_hash"],
        }
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
        assert row["previous_hash"] == previous
        assert row["entry_hash"] == digest
        previous = digest


def test_transaction_rollback_preserves_candidate_and_model(gate, pool):
    candidate = stage(gate)
    with pytest.raises(Exception):
        with pool.connection() as conn:
            with conn.transaction():
                conn.execute("UPDATE live_tta_candidates SET status='approved' WHERE candidate_id=%s",
                             (candidate["candidate_id"],))
                raise RuntimeError("injected failure")
    state = gate.state()
    assert state["model_version"] == 0
    with pool.connection() as conn:
        row = conn.execute("SELECT status FROM live_tta_candidates WHERE candidate_id=%s",
                           (candidate["candidate_id"],)).fetchone()
    assert row["status"] == "pending"


def test_transform_reads_persisted_approved_model_and_rollback_restores_baseline(gate):
    sample = [0.5, 0.25]
    before = gate.transform(sample)
    candidate = stage(gate)
    gate.review(candidate["candidate_id"], principal=principal(),
                benign_confirmed=True, review_reason="independent reviewer checked persisted evidence and supporting context", expected_model_version=0)
    adapted = gate.transform(sample)
    assert adapted != before
    gate.rollback(principal=principal(role="Admin"), expected_model_version=1)
    assert gate.transform(sample) == before


def test_audit_insert_failure_rolls_back_approval_and_model(gate, pool):
    candidate = stage(gate)
    with pool.connection() as conn:
        conn.execute("""
            CREATE OR REPLACE FUNCTION fail_live_tta_audit_insert() RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'injected audit persistence failure';
            END;
            $$ LANGUAGE plpgsql
        """)
        conn.execute("""
            CREATE TRIGGER fail_live_tta_audit_insert_trigger
            BEFORE INSERT ON live_tta_audit
            FOR EACH ROW EXECUTE FUNCTION fail_live_tta_audit_insert()
        """)
    try:
        with pytest.raises(Exception, match="injected audit persistence failure"):
            gate.review(candidate["candidate_id"], principal=principal(),
                        benign_confirmed=True, review_reason="independent reviewer checked persisted evidence and supporting context", expected_model_version=0)
    finally:
        with pool.connection() as conn:
            conn.execute("DROP TRIGGER IF EXISTS fail_live_tta_audit_insert_trigger ON live_tta_audit")
            conn.execute("DROP FUNCTION IF EXISTS fail_live_tta_audit_insert()")
    assert gate.state()["model_version"] == 0
    with pool.connection() as conn:
        row = conn.execute("SELECT status FROM live_tta_candidates WHERE candidate_id=%s",
                           (candidate["candidate_id"],)).fetchone()
        audit_count = conn.execute("SELECT count(*) AS n FROM live_tta_audit").fetchone()["n"]
    assert row["status"] == "pending"
    assert audit_count == 1


def test_review_queue_is_bounded_and_tenant_scoped(gate):
    staged = stage(gate)
    items = gate.list_candidates(status="pending", limit=10)
    assert len(items) == 1
    assert items[0]["candidate_id"] == staged["candidate_id"]
    assert items[0]["features"] == [0.1, 0.2]
    assert gate.list_candidates(status="approved") == []
    with pytest.raises(ValueError):
        gate.list_candidates(status="pending", limit=501)
    with pytest.raises(ValueError):
        gate.list_candidates(status="other")


def test_candidate_requires_a_persisted_drift_observation(gate):
    insert_source_event(gate, "flow-no-drift-event")
    with pytest.raises(TtaCandidateConflict, match="persisted LIVE flow_drift_observation"):
        gate.stage([0.1, 0.2], feature_names=["mean_packet_bytes", "p95_iat_ms"], drift_event_id="missing-drift-event", anomaly_score=0.01,
                   source_event_id="flow-no-drift-event", principal=principal())
    assert gate.list_candidates(status="pending") == []


def test_candidate_requires_existing_flow_alert_provenance(gate):
    with pytest.raises(TtaCandidateConflict, match="persisted LIVE flow_alert"):
        gate.stage([0.1, 0.2], feature_names=["mean_packet_bytes", "p95_iat_ms"], drift_event_id="drift-1", anomaly_score=0.01,
                   source_event_id="missing-event", principal=principal())
    insert_source_event(gate, "code-event", event_type="code_alert")
    insert_drift_event(gate, "drift-code")
    with pytest.raises(TtaCandidateConflict, match="persisted LIVE flow_alert"):
        gate.stage([0.1, 0.2], feature_names=["mean_packet_bytes", "p95_iat_ms"], drift_event_id="drift-code", anomaly_score=0.01,
                   source_event_id="code-event", principal=principal())
    assert gate.list_candidates(status="pending") == []


def test_candidate_score_must_match_persisted_flow_alert(gate):
    insert_source_event(gate, "score-mismatch-event")
    insert_drift_event(gate, "score-mismatch-drift")
    with pytest.raises(TtaCandidateConflict, match="match the persisted flow-alert score"):
        gate.stage([0.1, 0.2], feature_names=["mean_packet_bytes", "p95_iat_ms"], drift_event_id="score-mismatch-drift", anomaly_score=0.02,
                   source_event_id="score-mismatch-event", principal=principal())
    assert gate.list_candidates(status="pending") == []



def test_candidate_rejects_drift_from_another_scenario_or_without_detected_features(gate):
    insert_source_event(gate, "flow-other-scenario")
    insert_drift_event(gate, "drift-other-scenario", scenario_id="other-scenario")
    with pytest.raises(TtaCandidateConflict, match="same-scenario"):
        gate.stage([0.1, 0.2], feature_names=["mean_packet_bytes", "p95_iat_ms"], drift_event_id="drift-other-scenario",
                   anomaly_score=0.01, source_event_id="flow-other-scenario",
                   principal=principal())

    insert_source_event(gate, "flow-no-drift-features")
    insert_drift_event(gate, "drift-no-features", drift_features=[])
    with pytest.raises(TtaCandidateConflict, match="same-scenario"):
        gate.stage([0.1, 0.2], feature_names=["mean_packet_bytes", "p95_iat_ms"], drift_event_id="drift-no-features",
                   anomaly_score=0.01, source_event_id="flow-no-drift-features",
                   principal=principal())
    assert gate.list_candidates(status="pending") == []


def test_candidate_staging_requires_analyst_or_admin(gate):
    with pytest.raises(TtaAuthorizationError, match="role is not authorized"):
        stage(gate, source="ingestor-stage-event",
              actor=principal(subject="ingestor-1", role="Ingestor"))
    assert gate.list_candidates(status="pending") == []

def test_candidate_vector_must_match_persisted_drift_snapshot(gate):
    insert_source_event(gate, "vector-mismatch-event")
    insert_drift_event(gate, "vector-mismatch-drift")
    with pytest.raises(TtaCandidateConflict, match="exactly match the persisted drift-observation snapshot"):
        gate.stage(
            [0.9, 0.2],
            feature_names=["mean_packet_bytes", "p95_iat_ms"],
            drift_event_id="vector-mismatch-drift",
            anomaly_score=0.01,
            source_event_id="vector-mismatch-event",
            principal=principal(subject="stager-1"),
        )
    assert gate.list_candidates(status="pending") == []


def test_candidate_feature_order_must_match_persisted_model_contract(gate):
    insert_source_event(gate, "feature-order-event")
    insert_drift_event(gate, "feature-order-drift")
    with pytest.raises(TtaCandidateConflict, match="feature names/order"):
        gate.stage(
            [0.1, 0.2],
            feature_names=["p95_iat_ms", "mean_packet_bytes"],
            drift_event_id="feature-order-drift",
            anomaly_score=0.01,
            source_event_id="feature-order-event",
            principal=principal(subject="stager-1"),
        )
    assert gate.list_candidates(status="pending") == []


def test_review_requires_a_nontrivial_audit_reason(gate):
    candidate = stage(gate)
    with pytest.raises(ValueError, match="review_reason"):
        gate.review(
            candidate["candidate_id"],
            principal=principal(),
            benign_confirmed=True,
            review_reason="  ",
            expected_model_version=0,
        )
    assert gate.state()["model_version"] == 0


def test_candidate_requires_persisted_numeric_feature_snapshot(gate):
    insert_source_event(gate, "no-feature-snapshot-event")
    insert_drift_event(gate, "no-feature-snapshot-drift", feature_values={})
    with pytest.raises(TtaCandidateConflict, match="ordered model feature contract"):
        gate.stage(
            [0.1, 0.2],
            feature_names=["mean_packet_bytes", "p95_iat_ms"],
            drift_event_id="no-feature-snapshot-drift",
            anomaly_score=0.01,
            source_event_id="no-feature-snapshot-event",
            principal=principal(subject="stager-1"),
        )
    assert gate.list_candidates(status="pending") == []

def test_direct_tta_stage_rejects_boolean_feature_values_and_anomaly_scores(gate):
    insert_source_event(gate, "bool-feature-event")
    insert_drift_event(gate, "bool-feature-drift")
    with pytest.raises(ValueError, match="not boolean"):
        gate.stage(
            [True, 0.2],
            feature_names=["mean_packet_bytes", "p95_iat_ms"],
            drift_event_id="bool-feature-drift",
            anomaly_score=0.01,
            source_event_id="bool-feature-event",
            principal=principal(subject="stager-1"),
        )
    with pytest.raises(ValueError, match="not boolean"):
        gate.stage(
            [0.1, 0.2],
            feature_names=["mean_packet_bytes", "p95_iat_ms"],
            drift_event_id="bool-feature-drift",
            anomaly_score=True,
            source_event_id="bool-feature-event",
            principal=principal(subject="stager-1"),
        )
