"""Fail-closed LIVE SOAR planning and approval policy.

This module creates auditable plans. It executes no actions unless an explicit
enforcement switch, an approved adapter, and appropriate approvals are supplied.
No adapter is registered by the application today.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Protocol


ROLE_RANK = {
    "viewer": 0,
    "analyst": 1,
    "incident_commander": 2,
    "security_admin": 3,
}
TARGET_REF_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:@/-]{0,127}$")
ALLOWED_ACTIONS = {
    "collect_evidence",
    "notify_operator",
    "isolate_endpoint",
    "block_indicator",
}
HIGH_IMPACT_ACTIONS = {"isolate_endpoint", "block_indicator"}


class SoarPolicyError(RuntimeError):
    """A playbook or approval policy rejected an action request."""


class SoarActionAdapter(Protocol):
    def execute(self, plan: dict[str, Any]) -> dict[str, Any]: ...


@dataclass(frozen=True, slots=True)
class PlaybookPolicy:
    playbook_id: str
    enabled: bool
    actions: tuple[str, ...]
    min_role: str = "analyst"
    max_targets: int = 1
    max_plans_per_hour: int = 30
    two_person_approval: bool = True

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[a-z][a-z0-9_-]{2,63}", self.playbook_id):
            raise ValueError("playbook_id has an invalid format")
        if type(self.enabled) is not bool:
            raise ValueError("playbook enabled must be boolean")
        if not self.actions or any(action not in ALLOWED_ACTIONS for action in self.actions):
            raise ValueError("playbook contains an unsupported action")
        if self.min_role not in ROLE_RANK:
            raise ValueError("playbook min_role is not a recognised LIVE operator role")
        if not 1 <= self.max_targets <= 10:
            raise ValueError("playbook max_targets must be between 1 and 10")
        if not 1 <= self.max_plans_per_hour <= 120:
            raise ValueError("playbook max_plans_per_hour must be between 1 and 120")
        if type(self.two_person_approval) is not bool:
            raise ValueError("two_person_approval must be boolean")


@dataclass(frozen=True, slots=True)
class SoarConfig:
    planning_enabled: bool
    enforcement_enabled: bool
    playbooks: dict[str, PlaybookPolicy]

    @classmethod
    def from_file(cls, path: str | Path) -> "SoarConfig":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("SOAR config must be a JSON object")
        planning = raw.get("planning_enabled", False)
        enforcement = raw.get("enforcement_enabled", False)
        if type(planning) is not bool or type(enforcement) is not bool:
            raise ValueError("SOAR planning/enforcement switches must be boolean")
        entries = raw.get("playbooks")
        if not isinstance(entries, list):
            raise ValueError("SOAR playbooks must be a list")
        policies: dict[str, PlaybookPolicy] = {}
        for entry in entries:
            if not isinstance(entry, dict):
                raise ValueError("SOAR playbook entries must be objects")
            policy = PlaybookPolicy(
                playbook_id=str(entry.get("playbook_id", "")),
                enabled=entry.get("enabled", False),
                actions=tuple(entry.get("actions", ())),
                min_role=entry.get("min_role", "analyst"),
                max_targets=entry.get("max_targets", 1),
                max_plans_per_hour=entry.get("max_plans_per_hour", 30),
                two_person_approval=entry.get("two_person_approval", True),
            )
            if policy.playbook_id in policies:
                raise ValueError(f"duplicate SOAR playbook_id: {policy.playbook_id}")
            policies[policy.playbook_id] = policy
        return cls(
            planning_enabled=planning,
            enforcement_enabled=enforcement,
            playbooks=policies,
        )


class SoarPolicyEngine:
    """Creates bounded DRY_RUN plans and only delegates execution to reviewed adapters."""

    def __init__(
        self,
        config: SoarConfig,
        *,
        audit_sink: Callable[[dict[str, Any]], None] | None = None,
        approval_verifier: Callable[[dict[str, Any], list[str]], bool] | None = None,
        rate_limit_consumer: Callable[[str, str, int, int], bool] | None = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.config = config
        self.audit_sink = audit_sink
        self.approval_verifier = approval_verifier
        self.rate_limit_consumer = rate_limit_consumer
        self.clock = clock
        self._issued_plans: dict[str, str] = {}

    def plan(
        self,
        *,
        playbook_id: str,
        incident_id: str,
        tenant_id: str,
        actor_id: str,
        actor_role: str,
        targets: list[str],
    ) -> dict[str, Any]:
        if not self.config.planning_enabled:
            raise SoarPolicyError("LIVE SOAR planning is disabled by the global switch")
        if tenant_id != "LIVE":
            raise SoarPolicyError("SOAR cannot plan actions outside the LIVE tenant")
        if actor_role not in ROLE_RANK:
            raise SoarPolicyError("actor role is not recognised")
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise SoarPolicyError("a non-empty operator identity is required")
        if not isinstance(incident_id, str) or not TARGET_REF_RE.fullmatch(incident_id):
            raise SoarPolicyError("incident_id is invalid")
        policy = self.config.playbooks.get(playbook_id)
        if policy is None:
            raise SoarPolicyError("requested playbook is not registered")
        if not policy.enabled:
            raise SoarPolicyError("requested playbook is disabled")
        if ROLE_RANK[actor_role] < ROLE_RANK[policy.min_role]:
            raise SoarPolicyError("operator role is below the playbook's minimum role")
        if not isinstance(targets, list) or not targets:
            raise SoarPolicyError("at least one explicit target reference is required")
        if len(targets) > policy.max_targets:
            raise SoarPolicyError("target count exceeds the configured playbook blast-radius limit")
        if any(
            not isinstance(target, str)
            or not TARGET_REF_RE.fullmatch(target)
            or target.lower() in {"all", "any", "wildcard"}
            or target in {"0.0.0.0/0", "::/0"}
            for target in targets
        ):
            raise SoarPolicyError("target reference is invalid or too broad")
        if len(set(targets)) != len(targets):
            raise SoarPolicyError("duplicate targets are not permitted")

        now = self.clock()
        if self.rate_limit_consumer is None:
            raise SoarPolicyError("SOAR requires a durable rate-limit store")
        if not self.rate_limit_consumer(
            playbook_id, "plan", int(now), policy.max_plans_per_hour
        ):
            raise SoarPolicyError("playbook planning rate limit exceeded")

        actions = [
            {
                "action": name,
                "target_refs": list(targets),
                "risk": "high" if name in HIGH_IMPACT_ACTIONS else "low",
                "execution": "NOT_EXECUTED",
            }
            for name in policy.actions
        ]
        high_impact = any(item["action"] in HIGH_IMPACT_ACTIONS for item in actions)
        plan = {
            "plan_id": str(uuid.uuid4()),
            "tenant_id": "LIVE",
            "incident_id": incident_id,
            "playbook_id": policy.playbook_id,
            "mode": "DRY_RUN",
            "status": "PROPOSED",
            "actor_id_sha256": hashlib.sha256(actor_id.encode("utf-8")).hexdigest(),
            "actor_role": actor_role,
            "target_count": len(targets),
            "target_refs": list(targets),
            "actions": actions,
            "requires_two_person_approval": high_impact or policy.two_person_approval,
            "approval_status": "PENDING" if high_impact or policy.two_person_approval else "NOT_REQUIRED",
            "enforcement_enabled": self.config.enforcement_enabled,
            "execution_occurred": False,
            "created_at": datetime.fromtimestamp(now, timezone.utc).isoformat(),
        }
        # Plan generation is fail-closed: a caller never receives an
        # unaudited plan, and only this process can later execute the issued ID.
        if self.audit_sink is None:
            raise SoarPolicyError("SOAR planning requires a durable audit sink")
        self.audit_sink(plan)
        self._issued_plans[plan["plan_id"]] = json.dumps(plan, sort_keys=True, separators=(",", ":"))
        return plan

    def execute(
        self,
        plan: dict[str, Any],
        *,
        actor_id: str,
        actor_role: str,
        approval_ids: list[str],
        adapter: SoarActionAdapter | None = None,
    ) -> dict[str, Any]:
        if not self.config.enforcement_enabled:
            raise SoarPolicyError("SOAR enforcement is disabled; this plan remains DRY_RUN")
        if actor_role != "security_admin":
            raise SoarPolicyError("only a security_admin can request SOAR enforcement")
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise SoarPolicyError("a non-empty executing operator identity is required")
        if not isinstance(plan, dict) or plan.get("tenant_id") != "LIVE":
            raise SoarPolicyError("only a LIVE plan can be enforced")
        plan_id = str(plan.get("plan_id", ""))
        issued = self._issued_plans.get(plan_id)
        if issued is None or issued != json.dumps(plan, sort_keys=True, separators=(",", ":")):
            raise SoarPolicyError("plan was not issued by this active policy engine or was modified")
        if plan.get("mode") != "DRY_RUN" or plan.get("execution_occurred") is not False:
            raise SoarPolicyError("plan is not in an enforceable pre-execution state")
        policy = self.config.playbooks.get(str(plan.get("playbook_id", "")))
        if policy is None or not policy.enabled:
            raise SoarPolicyError("plan playbook is unknown or disabled")
        if not isinstance(approval_ids, list):
            raise SoarPolicyError("approval_ids must be a list")
        distinct_approvals = {
            item.strip() for item in approval_ids
            if isinstance(item, str) and item.strip()
        }
        required = 2 if plan.get("requires_two_person_approval") else 1
        if len(distinct_approvals) < required:
            raise SoarPolicyError(f"at least {required} distinct operator approval(s) are required")
        if self.approval_verifier is None or not self.approval_verifier(plan, sorted(distinct_approvals)):
            raise SoarPolicyError("approvals must be verified by the configured approval authority")
        if adapter is None:
            raise SoarPolicyError("no reviewed SOAR action adapter is registered")
        if self.audit_sink is None:
            raise SoarPolicyError("SOAR enforcement requires a durable audit sink")

        now = self.clock()
        if self.rate_limit_consumer is None:
            raise SoarPolicyError("SOAR requires a durable rate-limit store")
        if not self.rate_limit_consumer(
            policy.playbook_id, "execute", int(now), policy.max_plans_per_hour
        ):
            raise SoarPolicyError("SOAR execution rate limit exceeded")

        actor_hash = hashlib.sha256(actor_id.encode("utf-8")).hexdigest()
        approval_hashes = sorted(
            hashlib.sha256(item.encode("utf-8")).hexdigest()
            for item in distinct_approvals
        )
        intent = {
            **plan,
            "mode": "ENFORCEMENT_REQUESTED",
            "status": "APPROVED_PENDING_EXECUTION",
            "executed_by_sha256": actor_hash,
            "approvals_sha256": approval_hashes,
            "execution_requested_at": datetime.now(timezone.utc).isoformat(),
        }
        # Persist the approved intent before invoking any external side effect.
        self.audit_sink(intent)
        # Consume the one-shot plan before the adapter call. Even if the adapter
        # partially executes and then times out, this plan cannot be replayed.
        self._issued_plans.pop(plan_id, None)
        try:
            result = adapter.execute(plan)
            if not isinstance(result, dict):
                raise TypeError("SOAR adapter must return a JSON object")
            result_digest = hashlib.sha256(
                json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
            ).hexdigest()
        except Exception as exc:
            self.audit_sink({
                **intent,
                "mode": "ENFORCEMENT_FAILED",
                "status": "FAILED",
                "adapter_error_class": type(exc).__name__,
                "failed_at": datetime.now(timezone.utc).isoformat(),
            })
            raise SoarPolicyError("SOAR adapter execution failed; inspect the durable action audit") from exc

        audited = {
            **intent,
            "mode": "ENFORCED",
            "status": "EXECUTED",
            "execution_occurred": True,
            "adapter_result_sha256": result_digest,
            "adapter_result_status": str(result.get("status", "unknown"))[:64],
            "executed_at": datetime.now(timezone.utc).isoformat(),
        }
        self.audit_sink(audited)
        return audited

def build_live_soar_engine(
    repository: Any,
    *,
    config_path: str | Path | None = None,
    approval_verifier: Callable[[dict[str, Any], list[str]], bool] | None = None,
) -> SoarPolicyEngine:
    """Bind SOAR planning to the LIVE DB audit/rate stores.

    No adapter or approval verifier is installed by default. Consequently,
    enforcement remains unavailable until a real identity approval authority
    and reviewed response adapter are explicitly injected.
    """
    path = Path(config_path) if config_path else (
        Path(__file__).resolve().parents[2] / "config" / "live-soar-playbooks.json"
    )
    return SoarPolicyEngine(
        SoarConfig.from_file(path),
        audit_sink=repository.record_soar_audit,
        rate_limit_consumer=repository.consume_soar_rate_limit,
        approval_verifier=approval_verifier,
    )
