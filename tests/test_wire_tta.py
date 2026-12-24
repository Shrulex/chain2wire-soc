import pytest

from services.wire_ml.drift import KSWINMonitor
from services.wire_ml.tta import GatedFeatureAdapter
from services.wire_ml.tta_quarantine import SQLitePseudoLabelQuarantine


class FakeKSWIN:
    def __init__(self):
        self.p_value = 1.0
        self.drift_detected = False
        self.values = []

    def update(self, value):
        self.values.append(value)
        self.p_value = 0.001 if value > 10 else 0.5
        self.drift_detected = value > 10


def test_kswin_monitor_uses_uppercase_class_adapter_and_warmup_gate():
    detector = FakeKSWIN()
    monitor = KSWINMonitor(
        alpha=0.005, window_size=3, stat_size=2, detector=detector
    )
    first = monitor.update(1.0)
    second = monitor.update(11.0)
    third = monitor.update(12.0)

    assert first.warmed_up is False
    assert first.drift_detected is False
    assert second.drift_detected is False
    assert third.warmed_up is True
    assert third.drift_detected is True
    assert third.p_value == 0.001


def test_kswin_monitor_rejects_invalid_values_and_parameters():
    monitor = KSWINMonitor(
        alpha=0.005, window_size=4, stat_size=2, detector=FakeKSWIN()
    )
    with pytest.raises(ValueError, match="finite"):
        monitor.update(float("nan"))
    with pytest.raises(ValueError, match="alpha"):
        KSWINMonitor(alpha=0.05, detector=FakeKSWIN())


def test_adaptation_requires_drift_trust_and_low_anomaly_score():
    adapter = GatedFeatureAdapter(feature_count=2, max_updates=1)
    adapter.initialize([1.0, 2.0])

    no_drift = adapter.observe(
        [2.0, 3.0], drift_detected=False,
        anomaly_score=0.0, analyst_confirmed_benign=True,
    )
    no_trust = adapter.observe(
        [2.0, 3.0], drift_detected=True,
        anomaly_score=0.0, analyst_confirmed_benign=False,
    )
    suspicious = adapter.observe(
        [2.0, 3.0], drift_detected=True,
        anomaly_score=0.9, analyst_confirmed_benign=True,
    )
    accepted = adapter.observe(
        [2.0, 3.0], drift_detected=True,
        anomaly_score=0.05, analyst_confirmed_benign=True,
    )
    exhausted = adapter.observe(
        [2.1, 3.1], drift_detected=True,
        anomaly_score=0.05, analyst_confirmed_benign=True,
    )

    assert no_drift.reason == "no_drift"
    assert no_trust.reason == "missing_trusted_benign_feedback"
    assert suspicious.reason == "anomaly_score_above_threshold"
    assert accepted.accepted is True
    assert exhausted.reason == "adaptation_budget_exhausted"
    assert adapter.adaptation_count == 1


def test_adaptation_does_not_learn_from_untrusted_stream():
    adapter = GatedFeatureAdapter(feature_count=1)
    adapter.initialize([0.0])
    before = adapter.state["mean"][:]
    adapter.observe(
        [100.0], drift_detected=True,
        anomaly_score=0.99, analyst_confirmed_benign=False,
    )
    assert adapter.state["mean"] == before


def test_sqlite_quarantine_persists_pending_review_audit_and_rollback(tmp_path):
    database = tmp_path / "quarantine" / "tta.sqlite3"
    quarantine = SQLitePseudoLabelQuarantine(database, feature_count=2, max_pending=4)
    staged = quarantine.stage([1.0, 2.0], confidence=0.05, source_event_id="event-1")
    assert staged.status == "quarantined"
    assert quarantine.pending_count == 1
    assert quarantine.baseline == ()

    reopened = SQLitePseudoLabelQuarantine(database, feature_count=2, max_pending=4)
    assert reopened.pending_count == 1
    denied = reopened.approve(
        staged.candidate_id, reviewer_id="", benign_confirmed=True,
        reviewer_authorized=False,
    )
    assert denied.reason == "reviewer_not_authorized"
    assert reopened.pending_count == 1
    assert reopened.baseline == ()

    rejected = reopened.approve(
        staged.candidate_id, reviewer_id="reviewer-1", benign_confirmed=False,
        reviewer_authorized=True,
    )
    assert rejected.reason == "reviewer_did_not_confirm_benign"
    assert reopened.pending_count == 0
    assert reopened.baseline == ()

    second = reopened.stage([3.0, 4.0], confidence=0.01, source_event_id="event-2")
    approved = reopened.approve(
        second.candidate_id, reviewer_id="reviewer-2", benign_confirmed=True,
        reviewer_authorized=True,
    )
    assert approved.status == "committed"
    assert approved.features == (3.0, 4.0)
    assert reopened.baseline == ((3.0, 4.0),)
    assert reopened.committed_count == 1

    after_restart = SQLitePseudoLabelQuarantine(database, feature_count=2, max_pending=4)
    assert after_restart.committed == ({
        "candidate_id": second.candidate_id,
        "source_event_id": "event-2",
        "features": (3.0, 4.0),
        "confidence": 0.01,
        "reviewer_id": "reviewer-2",
    },)
    pending = after_restart.stage([9.0, 9.0], confidence=0.02, source_event_id="event-pending")
    assert pending.status == "quarantined"
    denied_rollback = after_restart.rollback(reviewer_id="", reviewer_authorized=False)
    assert denied_rollback.reason == "reviewer_not_authorized"
    assert after_restart.baseline == ((3.0, 4.0),)
    assert after_restart.pending_count == 1
    rolled_back = after_restart.rollback(reviewer_id="security-operator", reviewer_authorized=True)
    assert rolled_back.status == "rolled_back"
    assert rolled_back.committed_count == 0
    assert after_restart.pending_count == 0
    assert SQLitePseudoLabelQuarantine(database, feature_count=2).baseline == ()
    actions = [row["action"] for row in after_restart.audit_log]
    assert "quarantined" in actions
    assert "approval_denied" in actions
    assert "approved_benign" in actions
    assert "rollback_all" in actions


def test_sqlite_quarantine_is_idempotent_and_bounds_pending_capacity(tmp_path):
    database = tmp_path / "quarantine.sqlite3"
    quarantine = SQLitePseudoLabelQuarantine(database, feature_count=1, max_pending=1)
    first = quarantine.stage([1.0], confidence=0.2, source_event_id="same-event")
    duplicate = quarantine.stage([1.0], confidence=0.2, source_event_id="same-event")
    overflow = quarantine.stage([2.0], confidence=0.2, source_event_id="other-event")
    assert first.status == "quarantined"
    assert duplicate.status == "duplicate"
    assert overflow.reason == "quarantine_capacity_exhausted"
    assert quarantine.pending_count == 1
    import stat
    assert stat.S_IMODE(database.stat().st_mode) == 0o600


def test_quarantined_adapter_requires_trusted_review_and_rehydrates_after_restart(tmp_path):
    from services.wire_ml.tta import QuarantinedFeatureAdapter

    database = tmp_path / "durable-tta.sqlite3"
    ledger = SQLitePseudoLabelQuarantine(database, feature_count=1, max_pending=8)
    adapter = GatedFeatureAdapter(feature_count=1, learning_rate=0.1, max_mean_step=1.0)
    adapter.initialize([0.0])
    gated = QuarantinedFeatureAdapter(adapter, ledger)

    staged = gated.stage_candidate(
        [5.0], drift_detected=True, anomaly_score=0.05, source_event_id="evt-benign-1",
    )
    assert staged.status == "quarantined"
    assert gated.state["mean"] == [0.0]
    assert ledger.pending_count == 1

    denied = gated.review_candidate(
        staged.candidate_id, reviewer_id="", reviewer_authorized=False,
        benign_confirmed=True,
    )
    assert denied.reason == "reviewer_not_authorized"
    assert gated.state["mean"] == [0.0]
    assert ledger.pending_count == 1

    committed = gated.review_candidate(
        staged.candidate_id, reviewer_id="analyst-42", reviewer_authorized=True,
        benign_confirmed=True,
    )
    assert committed.status == "committed"
    assert gated.state["mean"] != [0.0]
    assert ledger.committed_count == 1

    restarted_ledger = SQLitePseudoLabelQuarantine(database, feature_count=1, max_pending=8)
    restarted_adapter = GatedFeatureAdapter(feature_count=1, learning_rate=0.1, max_mean_step=1.0)
    restarted_adapter.initialize([0.0])
    restarted = QuarantinedFeatureAdapter(restarted_adapter, restarted_ledger)
    assert restarted.state["mean"] == gated.state["mean"]
    assert restarted.state["adaptation_count"] == 1

    rollback_denied = restarted.rollback(reviewer_id="", reviewer_authorized=False)
    assert rollback_denied.reason == "reviewer_not_authorized"
    assert restarted.state["mean"] == gated.state["mean"]
    rollback = restarted.rollback(reviewer_id="security-operator", reviewer_authorized=True)
    assert rollback.status == "rolled_back"
    assert restarted.state["mean"] == [0.0]
    assert restarted.state["adaptation_count"] == 0
    assert SQLitePseudoLabelQuarantine(database, feature_count=1).baseline == ()


def test_quarantined_adapter_never_applies_unreviewed_or_suspicious_candidates(tmp_path):
    from services.wire_ml.tta import QuarantinedFeatureAdapter

    ledger = SQLitePseudoLabelQuarantine(tmp_path / "fail-closed.sqlite3", feature_count=1)
    adapter = GatedFeatureAdapter(feature_count=1)
    adapter.initialize([0.0])
    gated = QuarantinedFeatureAdapter(adapter, ledger)
    no_drift = gated.stage_candidate(
        [1.0], drift_detected=False, anomaly_score=0.01, source_event_id="evt-1",
    )
    suspicious = gated.stage_candidate(
        [1.0], drift_detected=True, anomaly_score=0.9, source_event_id="evt-2",
    )
    staged = gated.stage_candidate(
        [1.0], drift_detected=True, anomaly_score=0.01, source_event_id="evt-3",
    )
    rejected = gated.review_candidate(
        staged.candidate_id, reviewer_id="analyst-42", reviewer_authorized=True,
        benign_confirmed=False,
    )
    assert no_drift.reason == "no_drift"
    assert suspicious.reason == "anomaly_score_above_threshold"
    assert rejected.reason == "reviewer_did_not_confirm_benign"
    assert gated.state["mean"] == [0.0]
    assert gated.state["adaptation_count"] == 0


def test_quarantined_adapter_replays_commits_in_review_order(tmp_path):
    from services.wire_ml.tta import QuarantinedFeatureAdapter

    database = tmp_path / "review-order.sqlite3"
    ledger = SQLitePseudoLabelQuarantine(database, feature_count=1)
    adapter = GatedFeatureAdapter(feature_count=1, learning_rate=0.1, max_mean_step=0.25)
    adapter.initialize([0.0])
    gated = QuarantinedFeatureAdapter(adapter, ledger)
    first = gated.stage_candidate(
        [5.0], drift_detected=True, anomaly_score=0.01, source_event_id="review-first",
    )
    second = gated.stage_candidate(
        [10.0], drift_detected=True, anomaly_score=0.01, source_event_id="review-second",
    )
    gated.review_candidate(
        first.candidate_id, reviewer_id="analyst", reviewer_authorized=True,
        benign_confirmed=True,
    )
    gated.review_candidate(
        second.candidate_id, reviewer_id="analyst", reviewer_authorized=True,
        benign_confirmed=True,
    )
    assert [row["source_event_id"] for row in ledger.committed] == ["review-first", "review-second"]
    expected_state = gated.state

    restarted_adapter = GatedFeatureAdapter(feature_count=1, learning_rate=0.1, max_mean_step=0.25)
    restarted_adapter.initialize([0.0])
    restarted = QuarantinedFeatureAdapter(
        restarted_adapter, SQLitePseudoLabelQuarantine(database, feature_count=1),
    )
    assert restarted.state == expected_state
