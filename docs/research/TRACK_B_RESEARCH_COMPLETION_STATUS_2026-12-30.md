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

The CI audit processed all 82,094 publisher step-event rows. It resolved the source-file paths to archive members and performed exact timestamp plus shared-field matching against raw CSV/JSONL records. The audit requires unique forward matches and rejects reverse collisions; it does not use timestamp-only joins.

| Outcome | Rows | Share |
|---|---:|---:|
| Unique exact-field candidate links, with no reverse collision | 2,619 | 3.1902% |
| No exact raw-record candidate | 77,157 | 93.98% |
| Insufficient shared identifiers | 2,312 | 2.82% |
| Unsupported raw source format/schema | 6 | 0.0073% |
| Reverse collisions | 0 | 0% |

All 2,619 candidates are SC4 `OUTBOUND_CONN` step rows linked to Zeek DNS/HTTP/file records; no AUTH, INSTALL, DOWNLOAD or EXFIL step row was linked. A shared-precision fallback (truncation only, no rounding) requiring the complete five-field network tuple was also tested for OUTBOUND_CONN; it recovered no additional unique links. No exact candidate was established for the large Suricata `eve.json`-referencing cohort. Azure event/process/syslog schemas are now indexed using source-specific aliases, but the shared step fields are insufficient for most rows. Six `auth.log` rows remain unsupported by the structured CSV/JSONL matcher.

Per-source diagnostics from the exact-head lineage-only workflow [#52769825658](https://github.com/Shrulex/chain2wire-soc/actions/runs/52769825658), artifact [#18248419457](https://github.com/Shrulex/chain2wire-soc/actions/runs/52769825658/artifacts/18248419457) (ZIP SHA-256 `3b28d536da7e6a17d80f1a924d3885e75a8b52ffd2832b22fcecfd45a04f93e4`):

| Raw source member | Step rows | Exact unique candidates | Diagnostic |
|---|---:|---:|---|
| SC4 `zeek_dns.csv` | 1,798 | 1,798 | Exact timestamp + complete network tuple |
| SC4 `zeek_files.csv` | 424 | 424 | Exact timestamp + four shared tuple fields |
| SC4 `zeek_http.csv` | 397 | 397 | Exact timestamp + four shared tuple fields |
| SC4 `eve.json` | 74,257 | 0 | All 74,257 exact timestamp lookups missed; all shared-precision buckets missed |
| SC2 `azure_syslog.csv` | 2,880 | 0 | 2,879 exact timestamp misses; one row lacked shared identifiers |
| SC2 `azure_events.csv` | 2,306 | 0 | All 2,306 lacked sufficient shared identifiers |
| SC1 `azure_events.csv` | 4 | 0 | All four lacked sufficient shared identifiers |
| SC1 `azure_process.csv` | 4 | 0 | Four exact timestamp misses |
| SC4 `azure_syslog.csv` | 18 | 0 | 17 exact timestamp misses; one lacked shared identifiers |
| SC4 `auth.log` | 6 | 0 | Unsupported raw format |

The 2,619 candidates are therefore entirely concentrated in three Zeek source members within SC4. They do not provide broad scenario or source coverage. The lineage JSON now retains these per-member diagnostics, rather than only aggregate counts. Audit JSON SHA-256: `ca53c8e813bb9cacd08e7da1c8141d8966734f244537199ae25944acb004fdde`.

These are **candidate links**, not independently adjudicated lineage. The 3.19% result is not full event-level lineage and is not a detector metric. The remaining 79,475 rows are not treated as benign or as confirmed negatives.

### Independent reviewer packet separation

The exact-head R1 workflow [#52771496684](https://github.com/Shrulex/chain2wire-soc/actions/runs/52771496684), artifact [#18248094375](https://github.com/Shrulex/chain2wire-soc/actions/runs/52771496684/artifacts/18248094375), now emits two separate 200-row CSV files. Reviewer 1's file contains only `reviewer_1_verdict` (SHA-256 `77ea92ad2acf1bf23b15076fb96504675c52a9a8e5b631ce8588bccfea11d60b`); reviewer 2's file contains only `reviewer_2_verdict` (SHA-256 `dfea19052056f128afcccd1ab51df2d2d0631fd5a8799c1a3a7e4a5cd62473b7`). Both contain the same 100 proposed-link and 100 unresolved tasks. The two verdict columns are not present together in either reviewer-facing file.

### Review and experiment decision

The R1 workflow run [#52768558444](https://github.com/Shrulex/chain2wire-soc/actions/runs/52768558444) generated the hash-only, deterministic review packet containing 100 proposed unique links and 100 unresolved rows. The packet and manifest are included in the run artifact. Two independent reviewers must verify the proposed raw-line locators while blinded to detector outputs; a custodian must confirm the publisher source semantics and unresolved mappings.

The paired graph/tabular effectiveness experiment is **not admitted**. The available exact-link subset is highly incomplete and concentrated in one network-source family; it does not provide complete scenario coverage or an independent benign cohort. No event-level FPR, specificity, precision, graph lift or detection improvement is claimed.

**R1 status: PARTIALLY RECOVERED / NOT ADMITTED.** Required external handoff: two blinded reviewer decisions plus publisher/custodian crosswalk or attestation resolving the remaining event lineage and label semantics.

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
