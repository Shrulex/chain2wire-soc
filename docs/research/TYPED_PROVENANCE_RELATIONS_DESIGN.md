# Typed Provenance Relationship Design (Implementation Branch)

**Status:** additive implementation prototype; not merged to `main` and not deployed.  
**Branch:** `implementation/typed-provenance-relations`  
**Purpose:** preserve existing commit-only source-lineage behavior while preventing weak or untrusted matches from being presented as verified execution causality.

## 1. Motivation from the code and research

The current `ProvenanceCorrelator` creates one `explicit_provenance_match` edge when PR, commit, build, container or exact evidence references match. The tests intentionally allow commit-only code-to-flow linking. Therefore, removing commit matching outright is not backward-compatible.

The v0.3 synthetic study shows why every match should not have the same meaning: current OR matching produces false links under deliberately reused/conflicting identifiers; strict build/container matching improves precision but misses PR-only and commit-only pairs; weak fallback recovers recall but admits some unrelated pairs. The research solution is to preserve relationship *type* and *trust status*.

## 2. Proposed relation vocabulary

| Relation | Intended meaning | May create verified causal edge? |
|---|---|---|
| `SOURCE_LINEAGE` | Same PR or source commit; indicates common source ancestry. | No, not by itself. |
| `EXECUTION_PROVENANCE` | Same build/container execution lineage. | Only with producer/namespace attestation and no conflicting strong ID. |
| `EVIDENCE_REFERENCE` | Same immutable evidence object, capture, artifact or verifier evidence. | Only after reference authenticity, immutability and scope are validated. |
| `VERIFIER_BINDING` | A verifier result binds to a specific alert/event and harness/version. | Yes, for that exact tested target and harness scope only. |
| `CONTEXT_HINT` | Tuple/time proximity, scenario grouping, drift or analyst context. | No. Review prioritisation only. |

## 3. Three dispositions

- `VERIFIED_LINK`: a structurally valid strong association with independent trust evidence for the producer or immutable reference.
- `NEEDS_HUMAN`: source-lineage-only, contextual, untrusted or conflicting associations.
- `NO_LINK`: no explicit association clue. Scenario ID and timestamp are not read as causal evidence.

A strong-ID conflict with a second association clue must not be silently accepted. A conflict without any shared clue does not, on its own, prove that two records are related; it remains `NO_LINK`.

## 4. Prototype implementation

`services/soc/typed_relations.py` is a pure classifier returning a `RelationAssessment`. It is deliberately not wired into the current correlator or API. The caller must independently supply `trusted_execution_producers` or `trusted_evidence_reference`; defaults are false. This avoids treating a syntactically equal identifier as cryptographic proof.

The implementation:
1. Detects matching and conflicting build/container fields.
2. Identifies shared PR/commit source lineage separately.
3. Detects exact shared evidence references.
4. Classifies context-only hints as review-only.
5. Never reads scenario IDs or timestamps to create a relationship.
6. Returns a disposition and rationale code without mutating or persisting source records.

## 5. Backward-compatible integration plan

Do not replace the current `CorrelationEdge` immediately. Proposed migration:
1. Add a new `ProvenanceRelation` record alongside the legacy edge schema.
2. Include `relation_type`, `disposition`, `matched_fields`, `conflicting_fields`, `evidence_refs`, `producer_id`, `producer_trust_state`, `policy_version`, and deterministic relation ID.
3. Dual-write legacy explicit edges and typed relation assessments during a compatibility period.
4. Keep source-lineage associations visible in the API/dashboard but visually distinguish them from verified execution edges.
5. Do not change historical edge meaning retroactively; add new relation records with policy version and assessment time.
6. Add read-only API projections and migration tests before altering decision policy.
7. Only after producer contracts and reviewer study are approved should any new policy become the default. Keep rollback to legacy projection.

## 6. Acceptance tests

The branch test suite covers:
- authenticated matching build/container IDs -> verified;
- matching execution IDs with no trust attestation -> review;
- PR/commit-only association -> source lineage / review;
- weak commit cannot override conflicting build;
- shared build cannot override conflicting container;
- shared evidence reference requires independent integrity validation;
- trusted immutable reference -> verified;
- tuple/time context -> review, not edge;
- same scenario and timestamp alone -> no link;
- missing one strong ID on both records is not a conflict.

The prototype is not an authentication or provenance attestation system. Its trust booleans are integration seams, not implemented trust infrastructure.

## 7. Security and deployment gates

- No schema migration, API response change, UI change or production correlator replacement in this prototype.
- No deployment is triggered from this branch. Render remains on `main`.
- Before production: define producer identities and namespaces; authenticate ingestion; bind evidence references to immutable hashes; specify build fan-out and container lifecycle; sign/attest build provenance where feasible; test spoofing, replay, collision and one-sided missing data; measure reviewer precision and workload.
