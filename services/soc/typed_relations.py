"""Research prototype for typed provenance relations.

This module is intentionally not wired into ProvenanceCorrelator yet. It
preserves the distinction between source lineage, execution provenance,
evidence-reference binding, and contextual review hints while retaining the
existing production API unchanged.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping


class RelationKind(str, Enum):
    EXECUTION_PROVENANCE = "EXECUTION_PROVENANCE"
    SOURCE_LINEAGE = "SOURCE_LINEAGE"
    EVIDENCE_REFERENCE = "EVIDENCE_REFERENCE"
    CONTEXT_HINT = "CONTEXT_HINT"


class RelationDisposition(str, Enum):
    VERIFIED_LINK = "VERIFIED_LINK"
    NEEDS_HUMAN = "NEEDS_HUMAN"
    NO_LINK = "NO_LINK"


STRONG_FIELDS = ("build_id", "container_id")
WEAK_FIELDS = ("pr_id", "commit_sha")


@dataclass(frozen=True)
class RelationAssessment:
    """Non-persistent classification; consumers decide how to store it."""

    disposition: RelationDisposition
    relation_kinds: tuple[RelationKind, ...]
    matching_fields: tuple[str, ...]
    conflicting_fields: tuple[str, ...]
    shared_evidence_refs: tuple[str, ...]
    rationale: str

    @property
    def creates_verified_edge(self) -> bool:
        return self.disposition is RelationDisposition.VERIFIED_LINK


def _read(record: Any, name: str) -> Any:
    if isinstance(record, Mapping):
        return record.get(name)
    return getattr(record, name, None)


def assess_relation(
    left: Any,
    right: Any,
    *,
    trusted_execution_producers: bool = False,
    trusted_evidence_reference: bool = False,
    contextual_candidate: bool = False,
) -> RelationAssessment:
    """Assess the relationship between two records without creating an edge.

    Strong IDs (build/container) can support execution provenance only when
    they match and no strong field conflicts. They become VERIFIED_LINK only
    when the caller has independently authenticated the producing system.
    Exact shared evidence references need their own integrity/trust decision.
    PR/commit-only matches remain SOURCE_LINEAGE and NEEDS_HUMAN; they are not
    promoted to execution causality. Contextual hints are review-only.

    Scenario IDs and timestamp proximity are deliberately not read here.
    """
    matching_strong = tuple(
        field for field in STRONG_FIELDS
        if _read(left, field) and _read(left, field) == _read(right, field)
    )
    conflicting = tuple(
        field for field in STRONG_FIELDS
        if _read(left, field) and _read(right, field)
        and _read(left, field) != _read(right, field)
    )
    matching_weak = tuple(
        field for field in WEAK_FIELDS
        if _read(left, field) and _read(left, field) == _read(right, field)
    )
    left_refs = set(_read(left, "evidence_refs") or ())
    right_refs = set(_read(right, "evidence_refs") or ())
    shared_refs = tuple(sorted(left_refs & right_refs))

    kinds: list[RelationKind] = []
    matching_fields = tuple(sorted((*matching_strong, *matching_weak)))
    has_association_clue = bool(matching_fields or shared_refs)
    strong_conflict = bool(conflicting)

    if matching_strong:
        kinds.append(RelationKind.EXECUTION_PROVENANCE)
    if matching_weak:
        kinds.append(RelationKind.SOURCE_LINEAGE)
    if shared_refs:
        kinds.append(RelationKind.EVIDENCE_REFERENCE)

    if strong_conflict and has_association_clue:
        return RelationAssessment(
            RelationDisposition.NEEDS_HUMAN,
            tuple(kinds),
            matching_fields,
            conflicting,
            shared_refs,
            "STRONG_ID_CONFLICT_WITH_ASSOCIATION_CLUE",
        )

    if matching_strong:
        disposition = (
            RelationDisposition.VERIFIED_LINK
            if trusted_execution_producers
            else RelationDisposition.NEEDS_HUMAN
        )
        rationale = (
            "TRUSTED_EXECUTION_PROVENANCE_MATCH"
            if trusted_execution_producers
            else "EXECUTION_MATCH_WITHOUT_TRUSTED_PRODUCER_ATTESTATION"
        )
        return RelationAssessment(
            disposition, tuple(kinds), matching_fields, conflicting,
            shared_refs, rationale
        )

    if shared_refs:
        disposition = (
            RelationDisposition.VERIFIED_LINK
            if trusted_evidence_reference
            else RelationDisposition.NEEDS_HUMAN
        )
        rationale = (
            "TRUSTED_IMMUTABLE_EVIDENCE_REFERENCE"
            if trusted_evidence_reference
            else "SHARED_EVIDENCE_REFERENCE_REQUIRES_INTEGRITY_VALIDATION"
        )
        return RelationAssessment(
            disposition, tuple(kinds), matching_fields, conflicting,
            shared_refs, rationale
        )

    if matching_weak:
        return RelationAssessment(
            RelationDisposition.NEEDS_HUMAN,
            tuple(kinds),
            matching_fields,
            conflicting,
            shared_refs,
            "SOURCE_LINEAGE_ONLY_NOT_EXECUTION_CAUSALITY",
        )

    if contextual_candidate:
        kinds.append(RelationKind.CONTEXT_HINT)
        return RelationAssessment(
            RelationDisposition.NEEDS_HUMAN,
            tuple(kinds),
            matching_fields,
            conflicting,
            shared_refs,
            "CONTEXTUAL_CANDIDATE_REQUIRES_CORROBORATION",
        )

    return RelationAssessment(
        RelationDisposition.NO_LINK,
        (),
        (),
        conflicting,
        (),
        "NO_EXPLICIT_ASSOCIATION_EVIDENCE",
    )
