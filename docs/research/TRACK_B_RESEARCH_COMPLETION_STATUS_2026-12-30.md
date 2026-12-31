# Track B — research completion status (30 December 2026)

**Verdict: repository-side research work substantially complete; scientific Track B remains externally blocked.** No positive claim is forced where independent labels or validation are absent.

## R1 — event-level lineage and paired graph/tabular experiment

**Archive integrity and member mapping are complete.** All 82,094 SynthChain v4 step-event rows map by source-file suffix to exactly one archive member, with no ambiguous or missing member paths.

The latest reproducible two-policy audit is workflow [#52776958182](https://github.com/Shrulex/chain2wire-soc/actions/runs/52776958182), artifact [#18251906308](https://github.com/Shrulex/chain2wire-soc/actions/runs/52776958182/artifacts/18251906308). The pinned archive SHA-256 is `b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893`; the artifact ZIP SHA-256 is `5cdadd9d69ee831743c61e2bb8322b22eccef01449301a1b7a44acae04f0d903`.

| Status | Conservative: naive timestamps distinct | UTC-normalized policy |
|---|---:|---:|
| Unique candidates | 2,623 | 28,910 |
| Ambiguous matches | 0 | 5,144 |
| No exact candidate | 77,153 | 45,722 |
| Insufficient shared identifiers | 2,312 | 2,312 |
| Unsupported raw schema | 6 | 6 |

The conservative candidates comprise 2,619 SC4 Zeek rows (1,798 DNS, 424 file and 397 HTTP) plus four SC1 Azure process rows. This corrects the earlier 2,619-only count: the latest audit passes the timestamp policy into raw CSV normalization and recovers those four process records. The UTC policy adds 26,287 SC4 Suricata EVE unique candidates and exposes 5,144 ambiguous Suricata rows. All 2,623 conservative candidates are included in the UTC set; there are zero distinct-only candidates and zero reverse collisions. UTC interpretation remains an explicit assumption because the publisher's parser implementation is absent from the public archive.

**Independent review packet is prepared.** The artifact contains separate reviewer CSVs, each with 300 tasks: 100 proposed links, 100 ambiguous matches and 100 unresolved rows. Reviewer 1 SHA-256: `6abffc376af66ac4ae24c2f1b43fd6a5836bcf430dd33915e7382aacaf8f4e7e`. Reviewer 2 SHA-256: `e6493d6f08bffb7516a2257204e8b0aeb493b967de0a2e8bfec28f794c7b4c19`. The two files contain only their own verdict column; the manifest binds them to the source archive, audit schema and generation code. Distribute them separately and keep model outputs hidden from reviewers.

**Admission remains NOT_ADMITTED.** Independent reviewer decisions, third-party adjudication where needed, and publisher/custodian attestation are still missing. The paired graph/tabular detector experiment has not run on an admitted cohort. Candidate links do not create benign labels. No event-level FPR, specificity, precision or detection lift may be claimed. See [R1 timestamp-policy comparison and review handoff](R1_TIMESTAMP_SEMANTICS_SENSITIVITY_2026-12-30.md).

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

The latest exact-main evaluation [#52828356720](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356720) reran the frozen four-fold predictions and paired 20,000-replicate repository-group bootstrap (seed 20261230; identical resamples across all methods). It retained the same negative ordering:

| Paired difference | Mean Macro-F1 delta | Paired 95% CI | P(delta > 0) |
|---|---:|---:|---:|
| ICJ − TF-IDF | −0.2797343 | −0.3387454 to −0.2313217 | 0.0000 |
| ICJ − text-only Qwen | −0.0907843 | −0.1370974 to −0.0498280 | 0.0000 |
| Text-only Qwen − TF-IDF | −0.1889500 | −0.2545648 to −0.1244508 | 0.0000 |

This reinforces the negative result on the existing corpus; it is not a new independent cohort. The source annotation-count discrepancy and missing reviewer metadata remain unresolved. ICJ is safe referral on this test, not automated triage success.

## R4 and graph transfer

- **R4 TTA:** no validated adaptation improvement. Latest exact-main workflow [#52828356775](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356775) found identical frozen/gated/quarantine-only detection metrics (recall 2.2912%, FPR 1.3384%, precision 26.01%, F1 0.0421); forced-drift confidence-only self-training accepted 100 malicious updates, durable quarantine staged 256 and committed zero, and trusted-feedback accepted zero malicious updates. See [R4 revalidation](R4_TTA_REVALIDATION_2026-12-30.md). TTA remains disabled from scorer use.
- **GraphSAGE:** the latest exact-main run [#52828356828](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356828) found no general graph advantage over the edge-logistic baseline on the evaluated benign drift cohort. CESNET-QUIC22 provides benign background/chronological drift, not attack labels.

## Final scientific boundary

The central cross-layer provenance hypothesis is **not established**. R1 has partial candidate lineage but no independent review or admitted paired experiment; R2 has no independent runtime ground truth. R3 and R4 remain negative in their evaluated settings. Do not infer benign labels from unmatched events, force a positive result, or claim false-positive reduction.

**Repository-side work complete:** protocols, lineage audit, isolated reviewer packets/templates, R2 statistical scorer, paired R3 uncertainty analysis, dataset screen and paper/report/presentation reconciliation.

**External work still required:** R1 independent review and publisher/custodian attestation; R2 independent execution groups, blinded adjudication and custodian attestation. These are human/data provenance requirements and cannot be truthfully completed by repository automation.
