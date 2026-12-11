from __future__ import annotations

import pytest
from pydantic import ValidationError

from services.soc.policy import (
    DEFAULT_TRIAGE_POLICY_SETTINGS,
    TriagePolicySettings,
    default_triage_policy,
)
from services.soc.store import SQLiteSocStore


def test_default_policy_preserves_original_fixed_score_cutoffs():
    snapshot = default_triage_policy()
    assert snapshot.version == 1
    assert snapshot.settings.model_dump(mode="json") == {
        "code_dismiss_score_max": 0.5,
        "flow_dismiss_score_max": 0.5,
    }
    assert snapshot.sha256 == default_triage_policy().sha256


@pytest.mark.parametrize(
    "payload",
    [
        {"code_dismiss_score_max": -0.01, "flow_dismiss_score_max": 0.5},
        {"code_dismiss_score_max": 0.5, "flow_dismiss_score_max": 1.01},
        {"code_dismiss_score_max": float("nan"), "flow_dismiss_score_max": 0.5},
        {"code_dismiss_score_max": float("inf"), "flow_dismiss_score_max": 0.5},
        {"code_dismiss_score_max": 0.5, "flow_dismiss_score_max": 0.5, "escalation_confidence": 0.1},
    ],
)
def test_policy_rejects_out_of_range_nonfinite_and_unapproved_settings(payload):
    with pytest.raises(ValidationError):
        TriagePolicySettings.model_validate(payload)


def test_store_keeps_immutable_policy_history_and_idempotent_activation():
    store = SQLiteSocStore()
    try:
        initial = store.get_active_triage_policy()
        assert initial["version"] == 1
        assert initial["settings"] == DEFAULT_TRIAGE_POLICY_SETTINGS

        updated = store.set_active_triage_policy({
            "code_dismiss_score_max": 0.72,
            "flow_dismiss_score_max": 0.68,
        })
        assert updated["version"] == 2
        assert updated["settings"] == {
            "code_dismiss_score_max": 0.72,
            "flow_dismiss_score_max": 0.68,
        }
        assert updated["sha256"] != initial["sha256"]

        repeated = store.set_active_triage_policy(updated["settings"])
        assert repeated["version"] == 2
        assert repeated["sha256"] == updated["sha256"]

        changed_again = store.set_active_triage_policy({
            "code_dismiss_score_max": 0.8,
            "flow_dismiss_score_max": 0.8,
        })
        assert changed_again["version"] == 3

        history = store.list_triage_policy_versions(limit=10)
        assert [item["version"] for item in history] == [3, 2, 1]
        assert [item["active"] for item in history] == [True, False, False]
        assert history[-1]["settings"] == DEFAULT_TRIAGE_POLICY_SETTINGS
        assert history[-1]["sha256"] == initial["sha256"]
    finally:
        store.close()


def test_policy_history_limit_is_bounded():
    store = SQLiteSocStore()
    try:
        with pytest.raises(ValueError, match="between 1 and 100"):
            store.list_triage_policy_versions(limit=0)
        with pytest.raises(ValueError, match="between 1 and 100"):
            store.list_triage_policy_versions(limit=101)
    finally:
        store.close()
