# Parallel typed-provenance implementation experiments

This note links the synthetic evidence-strength study to additive implementation work. Both implementation lines are isolated from `main` and from the Free Render services.

## A. Edge relation taxonomy (draft PR #46)

- Branch: `experiment/provenance-edge-taxonomy`
- Commit: `590d03d75440ec1f6ac68f1c50c8d58a3fde773d`
- Draft PR: https://github.com/Shrulex/chain2wire-soc/pull/46
- CI run: https://github.com/Shrulex/chain2wire-soc/actions/runs/48615813275
- Full CPU-contract CI: **277 passed, 11 skipped**, with dashboard production build and read-only full-stack smoke passing.
- Change: additive `relation_type` on edges; preserves legacy `relation=explicit_provenance_match` and current OR matching behavior. The UI displays typed relation and falls back for stored legacy records.
- Types: `source_lineage`, `execution_lineage`, `evidence_reference`, `verifier_binding`.
- State: draft, unmerged, and not deployed. It does not authenticate source IDs or assign VERIFIED/NEEDS_HUMAN disposition.

## B. Trust-aware classifier prototype

- Branch: `implementation/typed-provenance-relations`
- Commit: `247d3194e9b591c6f93aa4251c13c130cc8aa696`
- CI run: https://github.com/Shrulex/chain2wire-soc/actions/runs/48615817032
- Result: **10/10 isolated standard-library tests passed**.
- Change: additive pure classifier exposes relation kinds and dispositions; trust attestation defaults to false. Source-lineage-only matches remain review candidates; strong-ID conflicts with another association clue remain review; scenario/timestamp alone do not create a relation.
- State: not wired into the production correlator or API, not merged and not deployed.

## Integration boundary

The two lines are complementary but not yet combined. The edge taxonomy preserves what kind of explicit evidence matched. The trust-aware classifier adds a policy decision about whether that relation can be verified, should be reviewed, or has no basis. Do not collapse them into a single enum: a source-lineage relationship may be a real relationship while still being insufficient evidence for an execution-causality edge.

Before merge, define producer identity and namespaces, build/container lifecycle and reuse, evidence-reference immutability/authenticity, one-sided missing-field semantics, schema migration and legacy record behaviour. Keep read paths backward compatible and preserve the current commit-only source-lineage behaviour until a replacement contract is designed and tested.
