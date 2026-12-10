"""Tests for the additive typed-provenance assessment prototype."""
import unittest

from services.soc.typed_relations import (
    RelationDisposition,
    RelationKind,
    assess_relation,
)


class TypedRelationAssessmentTests(unittest.TestCase):
    def base(self):
        return {
            "scenario_id": "same-scenario",
            "timestamp": "2030-01-01T00:00:00Z",
            "build_id": "build-a",
            "container_id": "container-a",
            "commit_sha": "a" * 40,
            "pr_id": "org/repo#12",
            "evidence_refs": [],
        }

    def test_trusted_matching_execution_ids_are_verified(self):
        left, right = self.base(), self.base()
        result = assess_relation(left, right, trusted_execution_producers=True)
        self.assertEqual(result.disposition, RelationDisposition.VERIFIED_LINK)
        self.assertIn(RelationKind.EXECUTION_PROVENANCE, result.relation_kinds)
        self.assertTrue(result.creates_verified_edge)

    def test_untrusted_execution_ids_are_review_only(self):
        result = assess_relation(self.base(), self.base())
        self.assertEqual(result.disposition, RelationDisposition.NEEDS_HUMAN)
        self.assertFalse(result.creates_verified_edge)
        self.assertEqual(
            result.rationale,
            "EXECUTION_MATCH_WITHOUT_TRUSTED_PRODUCER_ATTESTATION",
        )

    def test_commit_only_is_source_lineage_not_execution_provenance(self):
        left, right = self.base(), self.base()
        for record in (left, right):
            record["build_id"] = None
            record["container_id"] = None
            record["pr_id"] = None
        result = assess_relation(left, right)
        self.assertEqual(result.disposition, RelationDisposition.NEEDS_HUMAN)
        self.assertEqual(result.relation_kinds, (RelationKind.SOURCE_LINEAGE,))

    def test_shared_commit_does_not_override_conflicting_builds(self):
        left, right = self.base(), self.base()
        right["build_id"] = "build-b"
        result = assess_relation(left, right, trusted_execution_producers=True)
        self.assertEqual(result.disposition, RelationDisposition.NEEDS_HUMAN)
        self.assertEqual(result.conflicting_fields, ("build_id",))
        self.assertEqual(
            result.rationale,
            "STRONG_ID_CONFLICT_WITH_ASSOCIATION_CLUE",
        )

    def test_shared_build_does_not_override_conflicting_containers(self):
        left, right = self.base(), self.base()
        right["container_id"] = "container-b"
        result = assess_relation(left, right, trusted_execution_producers=True)
        self.assertEqual(result.disposition, RelationDisposition.NEEDS_HUMAN)
        self.assertEqual(set(result.conflicting_fields), {"container_id"})

    def test_evidence_reference_needs_independent_integrity_validation(self):
        left, right = self.base(), self.base()
        for record in (left, right):
            record["build_id"] = None
            record["container_id"] = None
            record["pr_id"] = None
            record["commit_sha"] = None
            record["evidence_refs"] = ["sha256:abc123"]
        result = assess_relation(left, right)
        self.assertEqual(result.disposition, RelationDisposition.NEEDS_HUMAN)
        self.assertEqual(result.relation_kinds, (RelationKind.EVIDENCE_REFERENCE,))

    def test_trusted_reference_can_verify_without_execution_ids(self):
        left, right = self.base(), self.base()
        for record in (left, right):
            record["build_id"] = None
            record["container_id"] = None
            record["pr_id"] = None
            record["commit_sha"] = None
            record["evidence_refs"] = ["sha256:abc123"]
        result = assess_relation(
            left, right, trusted_evidence_reference=True
        )
        self.assertEqual(result.disposition, RelationDisposition.VERIFIED_LINK)
        self.assertEqual(result.shared_evidence_refs, ("sha256:abc123",))

    def test_context_hint_is_review_only_not_a_graph_edge(self):
        left, right = self.base(), self.base()
        for record in (left, right):
            for key in ("build_id", "container_id", "pr_id", "commit_sha"):
                record[key] = None
        result = assess_relation(left, right, contextual_candidate=True)
        self.assertEqual(result.disposition, RelationDisposition.NEEDS_HUMAN)
        self.assertEqual(result.relation_kinds, (RelationKind.CONTEXT_HINT,))
        self.assertFalse(result.creates_verified_edge)

    def test_scenario_and_timestamp_alone_are_not_read_as_evidence(self):
        left, right = self.base(), self.base()
        for record in (left, right):
            for key in ("build_id", "container_id", "pr_id", "commit_sha"):
                record[key] = None
        result = assess_relation(left, right)
        self.assertEqual(result.disposition, RelationDisposition.NO_LINK)

    def test_missing_strong_id_on_both_sides_is_not_a_conflict(self):
        left, right = self.base(), self.base()
        for record in (left, right):
            record["container_id"] = None
        result = assess_relation(
            left, right, trusted_execution_producers=True
        )
        self.assertEqual(result.disposition, RelationDisposition.VERIFIED_LINK)
        self.assertEqual(result.conflicting_fields, ())


if __name__ == "__main__":
    unittest.main()
