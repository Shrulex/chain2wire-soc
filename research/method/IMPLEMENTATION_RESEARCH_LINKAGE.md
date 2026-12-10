# Parallel typed-provenance implementation status

This note records the progression from research prototype to the additive edge-taxonomy release. It distinguishes deployed relation labels from the still-unimplemented producer-trust/disposition policy.

## A. Additive relation taxonomy (merged and live)

- Original branch: `experiment/provenance-edge-taxonomy`
- Merged commit on `main`: `48c4aae0ec5a4b912c5671199841810593a0ea07`
- Original PR: https://github.com/Shrulex/chain2wire-soc/pull/46
- Main CI: https://github.com/Shrulex/chain2wire-soc/actions/runs/48617580077
- Main CI result: **277 passed, 11 skipped, 1 warning**; dashboard production build and local read-only full-stack smoke steps passed.
- Main commit changes six files: API edge models, correlator, dashboard type/rendering, M5 implementation note and correlator tests.
- The API retains legacy `relation=explicit_provenance_match` and adds optional `relation_type` values:
  - `source_lineage`
  - `execution_lineage`
  - `evidence_reference`
  - `verifier_binding`
- Existing OR matching behaviour is preserved. A commit-only code-to-flow association remains a real source-lineage relation; the taxonomy does not turn it into execution proof.
- Older stored records remain valid when `relation_type` is absent. The dashboard has a fallback for historical records.
- The new field labels which type of explicit key matched; it does **not** authenticate a producer, establish ID uniqueness/lifecycle, validate evidence-reference immutability, or make an edge a `VERIFIED_LINK`.

## B. Post-merge live deployment verification

- Existing API service: `chain2wire-soc-api-y299`, plan Free, branch `main`.
- Existing dashboard service: `chain2wire-soc-dashboard-y299`, plan Free, branch `main`.
- Both Render services report commit `48c4aae0ec5a4b912c5671199841810593a0ea07` as live.
- Post-merge live smoke workflow: https://github.com/Shrulex/chain2wire-soc/actions/runs/48618626651
- Result: **17/17 checks passed** against the public API and dashboard: 13 GET requests returned HTTP 200, including the new relation taxonomy route; four negative mutation probes returned HTTP 405.
- Artifact ID: `16439184694`; archive SHA-256 `88b142562173e12c977ff1ca878d4a5ce818f5e37c4fbc8235752f40e4d77506`; report JSON SHA-256 `9f46670ab8568e34d2e631dd54355fbe852f68d77c504795472486c239d80135`.
- The live response still uses fixed synthetic seeded records. This is an HTTP contract and read-only boundary check, not evidence of real-world detection.

## C. Trust-aware classifier prototype (still isolated)

- Branch: `implementation/typed-provenance-relations`
- Commit: `247d3194e9b591c6f93aa4251c13c130cc8aa696`
- CI run: https://github.com/Shrulex/chain2wire-soc/actions/runs/48615817032
- Result: **10/10 isolated standard-library tests passed**.
- Change: a pure classifier exposes relation kinds and dispositions; trusted producer/evidence attestation defaults to false. Source-lineage-only matches remain review candidates; strong-ID conflicts with another association clue remain review; scenario/timestamp alone create no relation.
- State: not wired into the production correlator or API and not deployed.

## Integration boundary and next gate

The deployed relation taxonomy preserves what kind of explicit evidence matched. The isolated classifier proposes how trust and evidence strength should affect disposition. They must remain separate: a source-lineage relationship can be real while still being insufficient evidence for execution causality.

Before integrating trust/disposition into the API or Judge:
1. Define producer identities, cryptographic/authenticated source guarantees and namespaces.
2. Specify build fan-out, container lifecycle/restart/reuse and one-sided missing-field semantics.
3. Bind evidence references to immutable content hashes, producer scope and retention/access controls.
4. Add a separate relation disposition and policy version without redefining legacy edges.
5. Test replay, collision, untrusted producers, conflicting build/container IDs, reference mismatch, orphaned verifier and missing lineage.
6. Evaluate review-queue precision, analyst agreement and handling time on independently adjudicated evidence.

No additional production behavior change is proposed by this note. The services remain on their existing Free plans; no paid resources, billing changes or new infrastructure were introduced.
