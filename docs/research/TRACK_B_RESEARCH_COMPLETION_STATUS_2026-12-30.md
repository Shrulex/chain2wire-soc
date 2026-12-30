# Track B — research completion status (30 December 2026)

**Verdict: repository-side research work substantially complete; scientific Track B remains externally blocked.** No positive claim is forced where independent labels or validation are absent.

## R1 — event-level lineage and paired graph/tabular experiment

**Archive integrity and member mapping are complete.** All 82,094 SynthChain v4 step-event rows map by source-file suffix to exactly one archive member, with no ambiguous or missing member paths.

The strict exact-field audit [workflow #52771496684](https://github.com/Shrulex/chain2wire-soc/actions/runs/52771496684), [artifact #18248094375](https://github.com/Shrulex/chain2wire-soc/actions/runs/52771496684/artifacts/18248094375), produced 2,619 unique raw-record candidates (3.1902%) with zero reverse collisions. All candidates are confined to three SC4 Zeek source members:

| Raw source member | Step rows | Unique candidates | Finding |
|---|---:|---:|---|
| SC4 `zeek_dns.csv` | 1,798 | 1,798 | Exact timestamp and complete network tuple |
| SC4 `zeek_files.csv` | 424 | 424 | Exact timestamp and four shared tuple fields |
| SC4 `zeek_http.csv` | 397 | 397 | Exact timestamp and four shared tuple fields |
| SC4 `eve.json` | 74,257 | 0 | Every exact timestamp and shared-precision bucket missed |
| SC2 `azure_syslog.csv` | 2,880 | 0 | 2,879 timestamp misses; one row lacked shared identifiers |
| SC2 `azure_events.csv` | 2,306 | 0 | Insufficient shared identifiers |
| SC1 `azure_events.csv` | 4 | 0 | Insufficient shared identifiers |
| SC1 `azure_process.csv` | 4 | 0 | Exact timestamp misses |
| SC4 `azure_syslog.csv` | 18 | 0 | 17 timestamp misses; one row lacked shared identifiers |
| SC4 `auth.log` | 6 | 0 | Unsupported raw format |

The 2,619 candidates are partial lineage, not broad scenario coverage. The remaining 79,475 rows have no exact candidate, insufficient shared identifiers or unsupported format. The 74,257 Suricata rows are a particularly important failure mode; no timestamp-proximity join is substituted.

**Independent review handoff is prepared.** The same 100 proposed links and 100 unresolved rows are distributed in two separate CSVs; neither reviewer-facing file contains the other reviewer's verdict field. Reviewer 1 SHA-256: `77ea92ad2acf1bf23b15076fb96504675c52a9a8e5b631ce8588bccfea11d60b`. Reviewer 2 SHA-256: `dfea19052056f128afcccd1ab51df2d2d0631fd5a8799c1a3a7e4a5cd62473b7`. The exact-head artifact includes the manifest and code/schema hashes.

**Admission remains NOT_ADMITTED.** Two independent reviewer decisions and publisher/custodian attestation are still missing. The paired graph/tabular detector experiment has not run on an admitted cohort. The 2,619 candidates do not create benign labels. No event-level FPR, specificity, precision or detection lift may be claimed.

## R2 — independent execution groups and blinded adjudication

The existing four-case mechanism corpus reuses two Forge and two package execution pairs; labels are derived from verifier evidence and therefore circular for an independent accuracy benchmark. The intake validator and scorer are present. The scorer now uses a class-stratified cluster bootstrap, preserving malicious/benign group counts and reusing identical sampled groups across all arms for paired comparisons. It fails closed below 10 independent test groups per class; 20+ per class and a prospective power analysis are the target for confirmatory use.

Two separate header-only reviewer templates are available:
- `R2_REVIEWER_1_INDEPENDENT_TEMPLATE.csv`
- `R2_REVIEWER_2_INDEPENDENT_TEMPLATE.csv`

Do not circulate the combined adjudication template to reviewers. Verifier outputs and provenance-match results must remain withheld until both independent submissions are frozen.

### Public-corpus eligibility screen

| Candidate | Why it does not satisfy R2 |
|---|---|
| [Smart Contract Benchmark](https://github.com/bit-smartcontract-analysis/smartcontract-benchmark) | 389 source-level cases (372 vulnerable, 17 safe); no per-case independent runtime execution manifests found in the repository. |
| [SmartBugs CGT](https://github.com/gsalzer/cgt) | Manually consolidated source-level weakness assessments, not independently executed malicious/benign runtime groups. |
| [CVE Smart Contracts](https://github.com/smartbugs/CVE-Smart-Contracts) | A matching artifact does not establish that the reported vulnerability exists; non-refuted claims may remain unverified; no balanced benign execution cohort. |
| [SCONE-bench](https://github.com/anthropics/scone-bench) | Positive-only historical exploit tasks; no matched benign controls; full reproduction requires archive-chain state, container resources and model-provider API access. |
| [PoPoC](https://zenodo.org/records/17865427) | Positive-heavy exploit PoCs, incomplete assertion coverage (28/58 complete) and a 5.5 GB archive; no independent benign groups. |
| [AEG-PoC](https://github.com/Crimson798/AEG-PoC) | Positive-only vulnerable-source/PoC pairs; no benign controls or custodian-backed independent labels. |

None is admitted as an R2 drop-in cohort. Each source would also require license/use-rights review before reuse.

**R2 remains BLOCKED_EXTERNAL.** Required inputs: distinct independently sourced malicious and benign execution groups; non-circular label evidence; frozen group-disjoint split; two blinded reviewers; third-party adjudication for disagreements; custodian attestation.

## R3 — ICJ triage: negative result preserved

The frozen corpus contains 166 single-tag findings across 42 repository groups. Four-fold repository-disjoint out-of-fold evaluation produced:

| Method | Macro-F1 | Group-bootstrap 95% CI | Coverage | Human review |
|---|---:|---:|---:|---:|
| TF-IDF + LinearSVC | 0.2815467 | 0.2290640–0.3392886 | 100% | 0% |
| Text-only Qwen 0.5B | 0.0895319 | 0.0484094–0.1299752 | 98.19% | 1.81% |
| Calibrated ICJ Judge | 0.0000000 | 0–0 | 0% | 100% |

All 166 calibrated Judge predictions abstained. Only 50/166 predictions (30.12%) were stable to prompt-order reversal.

A paired 20,000-replicate repository-cluster bootstrap (seed 20261230; same sampled groups across all methods) estimated:

| Paired difference | Mean Macro-F1 delta | Paired 95% CI | P(delta > 0) |
|---|---:|---:|---:|
| ICJ − TF-IDF | −0.27997 | −0.33779 to −0.23188 | 0.0000 |
| ICJ − text-only Qwen | −0.09082 | −0.13767 to −0.04942 | 0.0000 |
| Text-only Qwen − TF-IDF | −0.18915 | −0.25627 to −0.12496 | 0.0000 |

This reinforces the negative result on the existing corpus; it is not a new independent cohort. The source annotation-count discrepancy and missing reviewer metadata remain unresolved. ICJ is safe referral on this test, not automated triage success.

## R4 and graph transfer

- **R4 TTA:** no validated adaptation improvement. Latest exact-main workflow [#52773674114](https://github.com/Shrulex/chain2wire-soc/actions/runs/52773674114) found 100 malicious updates accepted by confidence-only self-training under forced drift; durable quarantine staged 256, committed zero, and cleared all pending candidates after rollback. Trusted-feedback accepted zero. See [R4 revalidation](R4_TTA_REVALIDATION_2026-12-30.md). TTA remains disabled from scorer use.
- **GraphSAGE:** no general graph advantage over the edge-logistic baseline on the evaluated benign drift cohort. CESNET-QUIC22 provides benign background/chronological drift, not attack labels.

## Final scientific boundary

The central cross-layer provenance hypothesis is **not established**. R1 has partial candidate lineage but no independent review or admitted paired experiment; R2 has no independent runtime ground truth. R3 and R4 remain negative in their evaluated settings. Do not infer benign labels from unmatched events, force a positive result, or claim false-positive reduction.

**Repository-side work complete:** protocols, lineage audit, isolated reviewer packets/templates, R2 statistical scorer, paired R3 uncertainty analysis, dataset screen and paper/report/presentation reconciliation.

**External work still required:** R1 independent review and publisher/custodian attestation; R2 independent execution groups, blinded adjudication and custodian attestation. These are human/data provenance requirements and cannot be truthfully completed by repository automation.
