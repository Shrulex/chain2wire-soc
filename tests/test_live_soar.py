from __future__ import annotations

import json
from pathlib import Path

import pytest

from services.live.soar import PlaybookPolicy, SoarConfig, SoarPolicyEngine, SoarPolicyError


CONFIG = Path(__file__).resolve().parents[1] / "config" / "live-soar-playbooks.json"


def _engine(*, audit=None, clock=lambda: 1000.0, enforcement=False, approval_verifier=None, rate_limit_consumer=None):
    config = SoarConfig(
        planning_enabled=True,
        enforcement_enabled=enforcement,
        playbooks={
            "evidence-enrichment": PlaybookPolicy(
                "evidence-enrichment", True, ("collect_evidence",),
                min_role="analyst", max_targets=2, max_plans_per_hour=2,
                two_person_approval=False,
            ),
            "endpoint-containment": PlaybookPolicy(
                "endpoint-containment", True, ("isolate_endpoint",),
                min_role="incident_commander", max_targets=1, max_plans_per_hour=2,
                two_person_approval=True,
            ),
            "indicator-blocking": PlaybookPolicy(
                "indicator-blocking", False, ("block_indicator",),
                min_role="incident_commander",
            ),
        },
    )
    return SoarPolicyEngine(
        config,
        audit_sink=audit if audit is not None else (lambda _plan: None),
        approval_verifier=approval_verifier,
        rate_limit_consumer=rate_limit_consumer or (lambda _playbook, _operation, _now, _limit: True),
        clock=clock,
    )


def test_checked_in_soar_config_is_dry_run_and_high_impact_playbooks_are_off():
    config = SoarConfig.from_file(CONFIG)
    assert config.planning_enabled is True
    assert config.enforcement_enabled is False
    assert config.playbooks["evidence-enrichment"].enabled is True
    assert config.playbooks["endpoint-containment"].enabled is False
    assert config.playbooks["indicator-blocking"].enabled is False


def test_dry_run_plan_is_tenant_pinned_and_audited_before_return():
    entries = []
    engine = _engine(audit=entries.append)
    plan = engine.plan(
        playbook_id="evidence-enrichment",
        incident_id="inc:123",
        tenant_id="LIVE",
        actor_id="analyst-user-1",
        actor_role="analyst",
        targets=["asset:host-123"],
    )
    assert plan["mode"] == "DRY_RUN"
    assert plan["tenant_id"] == "LIVE"
    assert plan["execution_occurred"] is False
    assert plan["actions"][0]["execution"] == "NOT_EXECUTED"
    assert plan["approval_status"] == "NOT_REQUIRED"
    assert entries == [plan]
    assert "analyst-user-1" not in json.dumps(plan)


def test_soar_planner_rejects_non_live_tenant_and_viewer():
    engine = _engine()
    kwargs = {
        "playbook_id": "evidence-enrichment",
        "incident_id": "inc-1",
        "tenant_id": "DEMO",
        "actor_id": "operator",
        "actor_role": "analyst",
        "targets": ["asset:host-1"],
    }
    with pytest.raises(SoarPolicyError, match="outside the LIVE tenant"):
        engine.plan(**kwargs)
    kwargs["tenant_id"] = "LIVE"
    kwargs["actor_role"] = "viewer"
    with pytest.raises(SoarPolicyError, match="minimum role"):
        engine.plan(**kwargs)


def test_disabled_playbook_and_large_blast_radius_are_denied():
    engine = _engine()
    with pytest.raises(SoarPolicyError, match="disabled"):
        engine.plan(
            playbook_id="indicator-blocking", incident_id="inc-1",
            tenant_id="LIVE", actor_id="operator", actor_role="incident_commander",
            targets=["ioc:sha256"],
        )
    with pytest.raises(SoarPolicyError, match="blast-radius"):
        engine.plan(
            playbook_id="evidence-enrichment", incident_id="inc-1",
            tenant_id="LIVE", actor_id="operator", actor_role="analyst",
            targets=["asset:a", "asset:b", "asset:c"],
        )


def test_broad_or_duplicate_targets_are_rejected():
    engine = _engine()
    for targets in (["all"], ["0.0.0.0/0"], ["asset:a", "asset:a"]):
        with pytest.raises(SoarPolicyError):
            engine.plan(
                playbook_id="evidence-enrichment", incident_id="inc-1",
                tenant_id="LIVE", actor_id="operator", actor_role="analyst",
                targets=targets,
            )


def test_playbook_plan_rate_limit_fails_closed():
    times = iter([1000.0, 1001.0, 1002.0])
    reservations = []
    def limiter(playbook_id, operation, now_epoch, limit):
        reservations.append((playbook_id, operation, now_epoch, limit))
        return sum(1 for item in reservations if item[0] == playbook_id and item[1] == operation) <= limit
    engine = _engine(clock=lambda: next(times), rate_limit_consumer=limiter)
    for _ in range(2):
        engine.plan(
            playbook_id="evidence-enrichment", incident_id="inc-1",
            tenant_id="LIVE", actor_id="operator", actor_role="analyst",
            targets=["asset:a"],
        )
    with pytest.raises(SoarPolicyError, match="rate limit"):
        engine.plan(
            playbook_id="evidence-enrichment", incident_id="inc-1",
            tenant_id="LIVE", actor_id="analyst", actor_role="analyst",
            targets=["asset:a"],
        )


def test_high_impact_plan_requires_two_distinct_approvals_and_adapter():
    audit = []
    engine = _engine(audit=audit.append, enforcement=True, approval_verifier=lambda _plan, _ids: True)
    plan = engine.plan(
        playbook_id="endpoint-containment",
        incident_id="inc-1",
        tenant_id="LIVE",
        actor_id="commander",
        actor_role="incident_commander",
        targets=["asset:host-1"],
    )
    assert plan["requires_two_person_approval"] is True
    assert plan["mode"] == "DRY_RUN"
    with pytest.raises(SoarPolicyError, match="two distinct"):
        engine.execute(
            plan,
            actor_id="admin",
            actor_role="security_admin",
            approval_ids=["approver-1", "approver-1"],
        )
    with pytest.raises(SoarPolicyError, match="no reviewed SOAR action adapter"):
        engine.execute(
            plan,
            actor_id="admin",
            actor_role="security_admin",
            approval_ids=["approver-1", "approver-2"],
        )


def test_default_enforcement_switch_blocks_execution_even_for_admin():
    engine = _engine(audit=lambda _plan: None, enforcement=False)
    plan = engine.plan(
        playbook_id="evidence-enrichment", incident_id="inc-1",
        tenant_id="LIVE", actor_id="analyst", actor_role="analyst",
        targets=["asset:host-1"],
    )
    with pytest.raises(SoarPolicyError, match="enforcement is disabled"):
        engine.execute(
            plan,
            actor_id="admin",
            actor_role="security_admin",
            approval_ids=["approver-1"],
            adapter=object(),
        )

def test_mutated_or_replayed_plan_is_rejected():
    engine = _engine(audit=lambda _plan: None, enforcement=True, approval_verifier=lambda _plan, _ids: True)
    plan = engine.plan(
        playbook_id="evidence-enrichment", incident_id="inc-2",
        tenant_id="LIVE", actor_id="analyst", actor_role="analyst",
        targets=["asset:host-1"],
    )
    plan["actions"][0]["target_refs"].append("asset:host-evil")
    with pytest.raises(SoarPolicyError, match="modified"):
        engine.execute(
            plan, actor_id="admin", actor_role="security_admin",
            approval_ids=["approver-1"], adapter=object(),
        )


def test_enforcement_audits_approval_before_side_effect_and_hashes_result():
    audit = []
    side_effects = []
    engine = _engine(
        audit=audit.append,
        enforcement=True,
        approval_verifier=lambda plan, approvals: approvals == ["approver-1", "approver-2"],
    )
    plan = engine.plan(
        playbook_id="endpoint-containment",
        incident_id="inc-3",
        tenant_id="LIVE",
        actor_id="commander",
        actor_role="incident_commander",
        targets=["asset:host-2"],
    )

    class Adapter:
        def execute(self, current_plan):
            side_effects.append((len(audit), current_plan["plan_id"]))
            return {"status": "accepted", "vendor_reference": "sensitive-ref"}

    result = engine.execute(
        plan,
        actor_id="security-admin",
        actor_role="security_admin",
        approval_ids=["approver-1", "approver-2"],
        adapter=Adapter(),
    )
    assert side_effects == [(2, plan["plan_id"])]
    assert audit[1]["status"] == "APPROVED_PENDING_EXECUTION"
    assert audit[2]["status"] == "EXECUTED"
    assert audit[2]["execution_occurred"] is True
    assert "sensitive-ref" not in json.dumps(audit[2])
    assert len(audit[2]["adapter_result_sha256"]) == 64
    assert result["mode"] == "ENFORCED"
    with pytest.raises(SoarPolicyError, match="not issued"):
        engine.execute(
            plan,
            actor_id="security-admin",
            actor_role="security_admin",
            approval_ids=["approver-1", "approver-2"],
            adapter=Adapter(),
        )


def test_enforcement_without_durable_audit_sink_is_blocked():
    config = SoarConfig(
        planning_enabled=True,
        enforcement_enabled=True,
        playbooks={
            "evidence-enrichment": PlaybookPolicy(
                "evidence-enrichment", True, ("collect_evidence",),
                two_person_approval=False,
            ),
        },
    )
    engine = SoarPolicyEngine(
        config,
        approval_verifier=lambda _plan, _ids: True,
        rate_limit_consumer=lambda _playbook, _operation, _now, _limit: True,
    )
    with pytest.raises(SoarPolicyError, match="durable audit sink"):
        engine.plan(
            playbook_id="evidence-enrichment", incident_id="inc-4",
            tenant_id="LIVE", actor_id="analyst", actor_role="analyst",
            targets=["asset:host-1"],
        )
