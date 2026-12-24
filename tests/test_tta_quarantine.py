from services.wire_ml.tta_quarantine import PseudoLabelQuarantine


def test_untrusted_candidate_stays_quarantined_and_does_not_change_baseline():
    gate = PseudoLabelQuarantine(2)
    decision = gate.stage([0.1, 0.2], confidence=0.99, source_event_id="evt-1")
    assert decision.status == "quarantined"
    assert gate.pending_count == 1
    assert gate.baseline == ()


def test_unauthorized_reviewer_cannot_commit_candidate():
    gate = PseudoLabelQuarantine(1)
    candidate = gate.stage([0.4], confidence=0.98, source_event_id="evt-2")
    result = gate.approve(candidate.candidate_id, reviewer_id="attacker",
                          benign_confirmed=True, reviewer_authorized=False)
    assert result.status == "rejected"
    assert gate.baseline == ()
    assert gate.pending_count == 1


def test_authorized_benign_review_commits_candidate():
    gate = PseudoLabelQuarantine(1)
    candidate = gate.stage([0.4], confidence=0.98, source_event_id="evt-3")
    result = gate.approve(candidate.candidate_id, reviewer_id="analyst-7",
                          benign_confirmed=True, reviewer_authorized=True)
    assert result.status == "committed"
    assert gate.baseline == ((0.4,),)


def test_malicious_or_unconfirmed_candidate_is_rejected():
    gate = PseudoLabelQuarantine(1)
    candidate = gate.stage([0.4], confidence=0.99, source_event_id="evt-4")
    result = gate.approve(candidate.candidate_id, reviewer_id="analyst-7",
                          benign_confirmed=False, reviewer_authorized=True)
    assert result.status == "rejected"
    assert gate.baseline == ()


def test_rollback_removes_all_committed_updates_and_audits_action():
    gate = PseudoLabelQuarantine(1)
    candidate = gate.stage([0.4], confidence=0.99, source_event_id="evt-5")
    gate.approve(candidate.candidate_id, reviewer_id="analyst-7",
                 benign_confirmed=True, reviewer_authorized=True)
    result = gate.rollback(reviewer_id="incident-commander", reviewer_authorized=True)
    assert result.status == "rolled_back"
    assert gate.baseline == ()
    assert gate.audit_log[-1]["action"] == "rollback_all"


def test_duplicate_candidates_and_capacity_fail_closed():
    gate = PseudoLabelQuarantine(1, max_pending=1)
    first = gate.stage([0.1], confidence=0.9, source_event_id="evt-6")
    duplicate = gate.stage([0.1], confidence=0.9, source_event_id="evt-6")
    overflow = gate.stage([0.2], confidence=0.9, source_event_id="evt-7")
    assert duplicate.reason == "candidate_already_seen"
    assert overflow.reason == "quarantine_capacity_exhausted"
    assert gate.pending_count == 1
