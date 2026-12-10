# Synthetic Cross-Source Correlation Stress Protocol

**Protocol version:** 0.3.0  
**Runner:** `correlation-stress-0.3.0`  
**Status:** executable synthetic mechanism experiment; no external dataset is used.  
**Latest execution:** 10 December 2026, seed 42, 2,400 pairs.  
**Production impact:** none. The production `ProvenanceCorrelator` is not modified.

## Research question

How do broad explicit-ID OR matching, execution-identity matching, weak-ID fallback and a three-state review policy behave when provenance identifiers are incomplete, reused, conflicting or semantically weaker than an execution identity?

The production event contract currently permits PR, commit, build and container fields. Main-branch tests also rely on commit-only code-to-flow associations. A strict build/container-only policy could therefore remove currently permitted associations where runtime lineage is absent. The research task must measure this trade-off rather than silently replace production behavior.

## Compared policies

1. **Current explicit OR rule:** an edge candidate is created when any non-empty `pr_id`, `commit_sha`, `build_id` or `container_id` matches, or an exact evidence reference is shared. This mirrors the current host/network policy in `services/soc/correlator.py`.
2. **Strict build/container conflict-aware:** reject when a build or container ID is present on both sides but differs; otherwise require an equal non-empty build/container ID or exact shared evidence reference. PR/commit equality alone does not create a verified edge.
3. **Conflict-aware with weak fallback:** use rule 2, but permit a shared PR/commit ID when neither side contains build/container metadata. This is a measured comparator, not a recommended automatic edge policy.
4. **Tuple-only:** require exact ordered source IP, source port, destination IP, destination port and transport protocol.
5. **Tuple plus time window:** tuple-only plus absolute timestamp difference less than or equal to 30 seconds. Thirty seconds is a synthetic parameter, not a reproduction of CrossHound's dataset-specific threshold.
6. **Scenario-only and timestamp-only controls:** intentionally unsafe negative controls; never permitted to create production causal edges.

The **three-state triage policy** is evaluated separately from pairwise matching:
- `VERIFIED_LINK`: common build/container identity or exact evidence reference, with no contradictory strong identity.
- `NEEDS_HUMAN`: weak PR/commit-only matches, conflicting strong IDs with another association clue, missing lineage with a close tuple/time hint, or ambiguous tuple reuse.
- `NO_LINK`: no shared association clue and no reason to retain the pair as a candidate.

A review candidate is not a graph edge. Scenario ID or timestamp proximity alone never creates a verified link. The exact-evidence-reference assumption remains provisional pending producer authentication, immutability, uniqueness and namespace review.

## Synthetic case matrix

Each of 100 groups has 24 conditions (12 oracle-linked and 12 unrelated). The default experiment therefore contains 2,400 pairs, balanced at 1,200 linked and 1,200 unrelated. All labels are researcher-authored scenario-oracle labels.

### Linked cases
- `clean_linked`: shared PR, commit, build and container; same tuple.
- `nat_rewritten_linked`: shared explicit identity with pre-/post-NAT tuples different.
- `clock_skew_linked`: shared explicit identity; 300-second timestamp difference.
- `delayed_telemetry_linked`: shared explicit identity; 1,800-second difference.
- `partial_ids_linked`: build/container shared; PR and commit absent on both sides.
- `evidence_reference_linked`: exact shared evidence reference; build/container absent.
- `missing_lineage_linked`: no shared IDs or evidence; tuple/time are present.
- `tuple_unavailable_linked`: explicit identity shared; tuple missing on one side.
- `build_only_linked`: build shared; container absent on both sides.
- `container_only_linked`: container shared; build absent on both sides.
- `commit_only_linked`: commit shared; all PR/build/container fields absent.
- `pr_only_linked`: PR shared; commit/build/container fields absent.

### Unrelated cases
- `unrelated_same_tuple_close`, `unrelated_same_tuple_far`: repeated tuple, near/far timestamps.
- `endpoint_reuse_close`, `endpoint_reuse_far`: endpoint tuple reused within/outside the time window.
- `reused_container_id_unrelated`: same container ID but conflicting build identity.
- `shared_commit_distinct_build_unrelated`: same commit, conflicting build/container.
- `shared_build_distinct_container_unrelated`: same build, conflicting container.
- `shared_evidence_conflicting_strong_ids_unrelated`: evidence ref shared while strong lineage conflicts.
- `commit_only_unrelated`, `pr_only_unrelated`: weak identifiers match across unrelated events, with strong IDs absent.
- `unrelated_near_different_tuple`: timestamps close but tuple and identifiers differ.
- `unrelated_same_tuple_clock_skew`: repeated tuple outside the time window.

Only RFC 5737 documentation IP ranges are used. No live host addresses, packets, payloads, exploit code or malware are involved.

## Reproduction

Python 3.11+ standard library only:

```bash
python -m unittest discover -s tests -p 'test_correlation_stress.py' -v
python -m eval.run_correlation_stress --seed 42 --replicates 100 --tuple-window-seconds 30 --output-dir artifacts/research/correlation
```

Outputs:
- `pairs.jsonl`: complete labelled pair fixture set.
- `results.json`: aggregate metrics, per-condition metrics, pair predictions, strong-ID conflicts and three-state disposition.
- `summary.md`: concise metrics and disposition table.

The dedicated workflow `.github/workflows/research-correlation-stress.yml` runs only on the research branch, executes unit tests and the 2,400-pair run, and uploads an artifact with 30-day retention.

## Latest results — v0.3.0, 10 December 2026

CI run [#12](https://github.com/Shrulex/chain2wire-soc/actions/runs/48599525566) passed **19/19 tests** and generated 2,400 pairs, 1,200 per class.

| Comparator | TP | FP | FN | TN | Precision | Recall | F1 | False-link rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Current explicit OR rule | 1,100 | 600 | 100 | 600 | 0.647 | 0.917 | 0.759 | 0.500 |
| Strict build/container conflict-aware | 900 | 0 | 300 | 1,200 | 1.000 | 0.750 | 0.857 | 0.000 |
| Conflict-aware + weak PR/commit fallback | 1,100 | 200 | 100 | 1,000 | 0.846 | 0.917 | 0.880 | 0.167 |
| Tuple only | 1,000 | 500 | 200 | 700 | 0.667 | 0.833 | 0.741 | 0.417 |
| Tuple + 30-second window | 800 | 200 | 400 | 1,000 | 0.800 | 0.667 | 0.727 | 0.167 |
| Scenario-only negative control | 1,200 | 1,200 | 0 | 0 | 0.500 | 1.000 | 0.667 | 1.000 |
| Timestamp-only negative control | 1,000 | 900 | 200 | 300 | 0.526 | 0.833 | 0.645 | 0.750 |

### Three-state disposition result

| Disposition | Pair count | Oracle-linked | Oracle-unrelated |
|---|---:|---:|---:|
| `VERIFIED_LINK` | 900 | 900 | 0 |
| `NEEDS_HUMAN` | 1,100 | 300 | 800 |
| `NO_LINK` | 400 | 0 | 400 |

All 900 automatically verified pairs were oracle-linked in this designed matrix. The 1,100 review candidates contained 300 oracle-linked and 800 unrelated pairs. All 400 no-link pairs were unrelated. This is a descriptive result on a balanced synthetic case set, not an operational review precision estimate.

### Interpretation

- The broad OR rule has 600 false links in this constructed matrix. These arise from weak-ID collisions, reused/conflicting execution IDs and shared evidence references despite contradictory strong lineage.
- The strict comparator eliminates those designed false links but loses the 200 commit-only/PR-only linked cases plus the 100 missing-lineage cases; its recall is 0.75.
- The weak fallback recovers the 200 weak-only positive cases but also falsely links the corresponding 200 weak-only unrelated cases. It raises recall to 0.917 while retaining a 0.167 false-link rate.
- The three-state policy keeps weak-only and conflicting candidates in review rather than turning them into graph edges. Missing lineage plus a close tuple/time hint goes to review; temporal proximity alone does not establish causality.
- A build/container ID is not inherently trustworthy. Issuer authentication, namespace scope, collision resistance, lifecycle, reuse, build fan-out, restart semantics and producer consistency must be established before any production use.
- The event schema already supports weak-only lineage and the production tests expect commit-only edges. Therefore, do not replace the deployed OR rule with strict matching based on this experiment alone. The research result motivates a richer edge taxonomy / tiered disposition contract and producer-aware validation, not an unreviewed production change.

## Validity limits

All fields, pairs, conditions and labels are synthetic. The set is deliberately balanced, the 100 groups are repeated designed cases rather than random operational samples, and the 30-second threshold is a chosen parameter. No population confidence interval or statistical significance is calculated. Zero false links is only an outcome on this matrix. No claim follows about real-world attack detection, SOC false-positive reduction, malware detection, analyst productivity or production correlation precision.

## Production gates

Before proposing a production policy:
1. Map real producers and event schemas for PR, commit, build, container, alert/event IDs and evidence refs.
2. Specify namespace and lifecycle guarantees for every identifier, including retries, build fan-out, container restart/reuse and multi-replica deployments.
3. Authenticate event producers and establish evidence-reference integrity/immutability.
4. Add graph edge types that distinguish source-lineage relations, execution relations and verifier-to-event relations; do not collapse these into one causal edge.
5. Run replay-based evaluation on rights-cleared, independently labelled event traces, including missing and contradictory fields.
6. Retain `NEEDS_HUMAN` for ambiguity, timeout, missing evidence and harness failure.

The experiment does not modify `services/soc/correlator.py`, API, dashboard, Render services or `main`.

## Historical versions

- v0.1.0: 16 conditions / 1,600 pairs; original run retained in [the historical evidence record](../evidence/correlation-stress-2026-12-10-seed42.json).
- v0.2.0: 20 conditions / 2,000 pairs; strict comparator and first conflict-aware result retained in the [reproducibility log](../REPRODUCIBILITY_LOG.md).
- v0.3.0: current 24-condition / 2,400-pair result and three-state disposition.
