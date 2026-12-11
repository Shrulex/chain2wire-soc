"""Versioned, validated configuration for deterministic SOC triage.

Only detector-score thresholds used by the automatic-dismissal branch are
configurable. Cross-layer provenance, deterministic-verification, contradiction
and human-review gates remain fixed in code.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from pydantic import ConfigDict, Field

from shared.schemas import StrictModel


DEFAULT_TRIAGE_POLICY_SETTINGS = {
    "code_dismiss_score_max": 0.5,
    "flow_dismiss_score_max": 0.5,
}


class TriagePolicySettings(StrictModel):
    """Operator-adjustable score cutoffs for the conservative dismissal branch."""

    model_config = ConfigDict(extra="forbid")

    code_dismiss_score_max: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        allow_inf_nan=False,
        description="Code detector score must be strictly below this value for automatic dismissal.",
    )
    flow_dismiss_score_max: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        allow_inf_nan=False,
        description="Encrypted-flow detector score must be strictly below this value for automatic dismissal.",
    )


class TriagePolicySnapshot(StrictModel):
    """Immutable active policy version and the digest used by a triage decision."""

    version: int = Field(ge=1)
    settings: TriagePolicySettings
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    created_at: datetime

    @classmethod
    def build(
        cls,
        *,
        version: int,
        settings: TriagePolicySettings | dict[str, Any],
        created_at: datetime | str,
    ) -> "TriagePolicySnapshot":
        parsed = (
            settings
            if isinstance(settings, TriagePolicySettings)
            else TriagePolicySettings.model_validate(settings)
        )
        canonical = json.dumps(
            parsed.model_dump(mode="json"),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        timestamp = (
            created_at
            if isinstance(created_at, datetime)
            else datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        )
        return cls(
            version=version,
            settings=parsed,
            sha256=digest,
            created_at=timestamp,
        )


def default_triage_policy() -> TriagePolicySnapshot:
    """Return version 1 using the pre-existing fixed score defaults."""
    return TriagePolicySnapshot.build(
        version=1,
        settings=DEFAULT_TRIAGE_POLICY_SETTINGS,
        created_at=datetime.now(timezone.utc),
    )
