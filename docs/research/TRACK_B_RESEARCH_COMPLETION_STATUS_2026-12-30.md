# Track B — research completion and evidence closeout

**Assessment date:** 30 December 2026  
**Evidence baseline:** Chain2Wire-SOC RC.7, plus the R1 exact-field feasibility audit described below.  
**Overall research verdict:** not complete; the central hypothesis is not established.

## Executive verdict

Repository-side research engineering has been strengthened: the R2 scorer now uses a class-stratified paired group bootstrap; R1 has a deterministic exact-field lineage feasibility audit and a hash-only blinded review packet; the manuscript, final-year report and presentation have been reconciled to the measured results. R3 and R4 negative findings remain unchanged.

Scientific Track B cannot be honestly closed because R1 has only partial candidate lineage and R2 still lacks independent execution groups and blinded adjudication. No external labels, reviewer decisions, custodian approval or detection improvements have been fabricated.

## R1 — SynthChain event-level lineage and paired graph/tabular experiment

### Exact-field feasibility audit

Pinned archive SHA-256: `b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893`.

The latest UTC-normalized, lineage-only workflow [#52771915241](https://github.com/Shrulex/chain2wire-soc/actions/runs/52771915241) verified the pinned v4 archive and processed all 82,094 publisher step-event rows. Its artifact [#18249911341](https://github.com/Shrulex/chain2wire-soc/actions/runs/52771915241/artifacts/18249911341) has ZIP SHA-256 `d5f9a6897f10f148e90507a01b07e44c81a2df7ba5ca1f144d48b872010d288f`; the step-lineage JSON SHA-256 is `3df5e9a91d7cb58c8752ec7436d47b72a4d52799546565d91e60171be7d9a9c4`.

The audit normalizes timezone-naive ISO timestamps as UTC, consistent with the publisher's `ana/analysis/candidate_reduction.py` UTC parsing and UTC-designated Azure columns. For OUTBOUND_CONN rows with differing serialized precision, it truncates only to common precision (never rounds) and requires the complete five-field network tuple. Timestamp-only matches are prohibited. The audit preserves full fractional precision, reports timestamp ranges and match modes, and checks reverse uniqueness.

| Outcome | Rows | Share |
|---|---:|---:|
| Unique one-to-one candidate links, no reverse collision | 28,910 | 35.2157% |
| Ambiguous multiple raw-record candidates | 5,144 | 6.2660% |
| No timestamp/field candidate | 45,722 | 55.6947% |
| Insufficient shared identifiers | 2,312 | 2.8163% |
| Unsupported raw source format/schema | 6 | 0.0073% |
| Reverse collisions | 0 | 0% |

The 28,910 unique candidates comprise:
- 26,287 SC4 Suricata `eve.json` OUTBOUND_CONN rows: 25,463 exact-timestamp matches and 824 shared-precision matches.
- 2,619 SC4 Zeek OUTBOUND_CONN rows: 1,798 DNS, 424 file and 397 HTTP.
- Four SC1 Azure process rows.

All 5,144 ambiguous rows are in the SC4 Suricata `eve.json` cohort: 5,037 exact-timestamp and 107 shared-precision candidates. The shared-precision fallback therefore added 824 unique candidates but also exposed 107 ambiguous rows that must not be counted as linked. Of the 74,257 `eve.json`-referencing rows, 42,826 had no matching timestamp bucket at any permitted precision. The remaining Azure event/syslog rows mostly lack enough shared identifiers or have no exact candidate; six `auth.log` rows remain unsupported.

**Admission remains NOT_ADMITTED.** A unique candidate is not independently verified lineage. The 5,144 ambiguous rows, 45,722 no-candidate rows, 2,312 insufficient-identifier rows and six unsupported rows remain unresolved/unknown. No benign labels or detector metrics may be inferred.

### Independent reviewer packet separation and validation

[Merged PR #361](https://github.com/Shrulex/chain2wire-soc/pull/361) introduced separate blinded reviewer CSVs. Its generated artifact [#18249278245](https://github.com/Shrulex/chain2wire-soc/actions/runs/52772629560/artifacts/18249278245) contains 100 candidate and 100 unresolved samples and two 200-row files with identical blind IDs but only each reviewer's own verdict column. The unresolved sample was verified as 10 ambiguous, 83 no-candidate and seven insufficient-identifier rows (zero unsupported rows).

**Do not distribute artifact #18249278245.** It predates the final reviewer-submission schema and does not contain the verified-source-member, verified-line-number and verified-line-SHA fields required by the validator below. It is retained as an audit snapshot only.

The current Track B closeout branch upgrades the packet to schema 1.1.0 and adds:
- Verified source member, physical line number and exact raw-line SHA-256 fields.
- Sampled source-status and candidate match-mode counts in the manifest.
- Task-specific verdict enums and requirements for evidence.
- `eval/validate_synthchain_lineage_review.py`, which binds the submissions to the exact packet manifest and archive, checks immutable row identities and reviewer separation, verifies each claimed raw-line hash against the pinned archive, and reports inter-rater agreement/Cohen's kappa and disagreements for adjudication.
- Synthetic regression tests for correct/incorrect hashes, manifest mismatch, invalid verdicts, changed identity fields and cross-reviewer leakage.

The upgraded packet must be regenerated from the latest exact-head workflow after this branch is rebased and merged. Until that artifact exists, the external R1 handoff is **prepared but not distributable**. Once generated, distribute reviewer 1 and reviewer 2 files separately; never send the combined custodian-only file to either reviewer. No reviewer decisions or custodian attestation are available.

### Review and experiment decision

Two independent reviewers must verify the 28,910 proposed links and adjudicate the 5,144 ambiguous cases while blinded to detector outputs. Unresolved rows must remain unknown unless an exact source record is independently established. A publisher/custodian must confirm the timestamp semantics, source-file mappings and unresolved lineage; no reviewer or custodian response has been fabricated.

The paired graph/tabular effectiveness experiment remains **NOT ADMITTED**. Even after UTC normalization, 45,722 rows have no candidate, 2,312 lack sufficient shared identifiers, six use an unsupported format, and 5,144 remain ambiguous. The available labels are publisher annotations and positive-only IOC references, not an independently adjudicated benign cohort. No event-level FPR, specificity, precision, graph lift or detection improvement is claimed.

**R1 status: PARTIALLY RECOVERED / NOT ADMITTED.** External handoff still required: two blinded reviewers and publisher/custodian confirmation of source semantics and unresolved mappings.

## R2 — Independent execution groups and blinded adjudication

The four-case mechanism corpus still reuses two Forge and two package execution pairs, and its labels are derived from verifier evidence. It is not an independent effectiveness benchmark.

Repository-side improvement completed:
- Class-stratified cluster bootstrap over independent execution groups.
- Observed malicious/benign group counts preserved in every resample.
- Identical resampled groups reused across all four arms for paired deltas.
- Seed, resample count and class counts recorded.
- Deterministic regression tests passed in PR #354, now merged.

External dataset screening was completed. Datadog's malicious-package collection is manually triaged but positive-only and warns against running samples on a normal machine; Backstabber's Knife Collection is historical and positive-only; SmartBugs Curated is a vulnerable-source corpus; SmartBugs CGT has independent positive/negative source-level assessments but not runtime execution groups; HORUS requires historical archive-chain replay and is not a ready Foundry/host-execution cohort. None is a valid drop-in replacement for current R2.

**R2 status: BLOCKED_EXTERNAL.** Required handoff: independently sourced malicious and benign execution groups, non-circular label evidence, two blinded reviewers, adjudication of disagreements and custodian attestation. The bootstrap improvement does not create missing cases or labels.

## R2 public-corpus screening refresh — 30 December 2026

A further public-source screen was performed for executable, independently labelled malicious/benign cohorts. None currently satisfies the complete R2 intake contract.

| Candidate | Public evidence | Why it is not admitted as R2 |
|---|---|---|
| [Smart Contract Benchmark](https://github.com/bit-smartcontract-analysis/smartcontract-benchmark) | 389 source-level cases: 372 vulnerable and 17 safe; repository exposes Solidity sources and result CSVs. | No per-case independent execution manifest or reproducible exploit/benign runtime trace contract found in the repository tree; only 17 safe cases; not an independently executed cohort. |
| [SmartBugs CGT](https://github.com/gsalzer/cgt) | Manually consolidated source-level assessments with explicit per-property true/false values. | Labels concern source-level weakness properties, not independently executed attack/benign runtime groups. Useful as a source-level cross-check only. |
| [CVE Smart Contracts](https://github.com/smartbugs/CVE-Smart-Contracts) | 575 CVE records; 492 non-refuted contract claims with matching artifacts and function-level locations. | A matching artifact does not establish that a reported vulnerability exists; non-refuted claims may remain unverified. No balanced benign execution cohort. |
| [SCONE-bench](https://github.com/anthropics/scone-bench) | 417 historical exploit tasks with a reproducible forked-chain exploit objective; a 405-task snapshot was evaluated in 2025. | Positive-only historical incidents, no matched benign control groups; full execution depends on archive-node state, container resources and model-provider API access. Not compatible with zero-purchase R2 validation. |
| [PoPoC](https://zenodo.org/records/17865427) | Curated runnable exploit PoCs and vulnerable source; publisher summary reports only 28 of 58 with complete assertions. | Positive-heavy PoC material, incomplete oracle coverage and a 5.5 GB archive; no independent benign execution groups or two-reviewer adjudication. |
| [AEG-PoC](https://github.com/Crimson798/AEG-PoC) | Vulnerable Solidity source paired with proof-of-concept test files. | Positive-only exploit examples; no benign comparison cohort or custodian-backed independent labels. |

SmartBugs CGT and CVE corpora are useful for source-level label provenance and duplicate/lineage screening, not as substitutes for runtime execution groups. SCONE-bench and PoPoC may inform a future positive-only exploit-reconstruction stress test, but do not solve R2's missing benign cohort or independent adjudication.

**R2 decision unchanged: BLOCKED_EXTERNAL.** Do not combine heterogeneous source-level labels and runtime PoC outcomes into one binary ground-truth set. A valid future cohort needs unique execution groups, a frozen protocol, independently sourced malicious and benign evidence, two blinded reviewers, adjudication, and a custodian attestation.
## R3 — ICJ triage: negative result preserved

Bastet contains 166 eligible findings across 42 repository groups.

| Method | Macro-F1 | Group-bootstrap 95% CI |
|---|---:|---:|
| TF-IDF + LinearSVC | 0.2815 | 0.2291–0.3393 |
| Text-only Qwen 0.5B | 0.0895 | 0.0484–0.1300 |
| Calibrated ICJ Judge | 0.0000 | 0.0000–0.0000 |

ICJ coverage is 0%; all 166 findings were referred for human review. Fold-level stable validation precision ranged from 0.2222 to 0.4286; Wilson 95% lower bounds ranged from 0.0632 to 0.1582, below the frozen 0.70 acceptance target. Prompt-order Macro-F1 was 0.0708 forward and 0.1147 reverse; only 50/166 predictions were order-stable. A paired 20,000-replicate repository-cluster bootstrap on the same out-of-fold predictions estimated ICJ−TF-IDF Macro-F1 delta −0.27997 (95% CI −0.33779 to −0.23188) and ICJ−text-only delta −0.09082 (95% CI −0.13767 to −0.04942); no replicate favored ICJ. This is supplementary uncertainty analysis, not an independent cohort.

**R3 status: NEGATIVE.** Preserve the result; do not lower the acceptance gate or tune on the held-out test set to force coverage.

## R4 — TTA: no demonstrated adaptation benefit

TQH-C2 held-out profile D contains 11,528 flows: 9,564 benign and 1,964 malicious C2 flows.

| Metric | Result |
|---|---:|
| Recall | 2.2912% |
| False-positive rate | 1.3384% |
| Precision | 26.01% |
| F1 | 0.0421 |
| Median alert delay | 234.93 s |
| P95 alert delay | 955.57 s |

The frozen, pseudo-label-gated and quarantine-without-review scoring metrics were identical. Pseudo-label stress accepted three attack updates. Durable quarantine staged 23 candidates and applied zero without an authenticated reviewer.

**R4 status: NEGATIVE / SAFETY CONTROL PRESERVED.** TTA remains disabled from scorer use.

## Graph transfer result

On 80,013 benign CESNET-QUIC22 flows, frozen GraphSAGE FPR was 78.8984% and frozen edge-logistic FPR was 8.0074%. After temporal calibration on earlier days, held-out-week FPR was 4.8193% for GraphSAGE and 4.8143% for edge-logistic. The day-bootstrap intervals overlap. CESNET has no attack labels in this experiment, so attack recall is not estimable.

**Conclusion:** no demonstrated graph advantage over the simpler edge-logistic baseline.

## Statistical and reproducibility controls

- Group-aware splits and bootstrap units are preserved; correlated rows are not treated as independent samples.
- Paired arms use the same resampled groups.
- UNKNOWN and unmatched records are never converted to benign.
- The exact archive SHA, workflow run, code commit and derived artifact hashes are retained with the audit.
- Workflow success is an execution/reproducibility result, not model-performance evidence.

## Final research conclusion

The evidence does **not** establish that cross-layer provenance correlation plus deterministic verification improves multi-stage attack detection or reduces false-positive SOC decisions. The strongest defensible result is an evidence-aware SOC engineering architecture with explicit provenance uncertainty, deterministic evaluation controls, fail-closed triage and reproducible negative findings.

### Remaining external dependencies

1. R1: two independent blinded reviews of the generated hash-only review packet and publisher/custodian confirmation of the unresolved step-event-to-raw-record mappings and label semantics.
2. R2: independent execution groups, non-circular ground-truth evidence, two blinded reviewers, adjudication and custodian attestation.
3. Academic supervisor/reviewer validation of the final protocol and manuscript.

Until these are obtained, Track B remains scientifically incomplete. No additional model tuning can substitute for these independent evidence requirements.
