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
    denied_rollback = after_restart.rollback(reviewer_id="", reviewer_authorized=False)
    assert denied_rollback.reason == "reviewer_not_authorized"
    assert after_restart.baseline == ((3.0, 4.0),)
    rolled_back = after_restart.rollback(reviewer_id="security-operator", reviewer_authorized=True)
    assert rolled_back.status == "rolled_back"
    assert rolled_back.committed_count == 0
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
