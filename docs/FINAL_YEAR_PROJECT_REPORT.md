# Chain2Wire-SOC — final-year project report

## Abstract

Chain2Wire-SOC is a dual-mode security operations platform designed to preserve, normalize and correlate evidence from software repositories, CI/CD systems, host telemetry and network activity. It integrates streaming ingestion, evidence persistence, provenance/context relationships, deterministic verification, triage and a read-only investigation interface. This report describes the implemented system and its bounded engineering and research evaluations. The available experiments do **not** establish the central hypothesis that cross-layer provenance correlation plus deterministic verification improves multi-stage attack detection or reduces false-positive SOC decisions. R1 and R2 remain blocked on publisher/custodian evidence and independent adjudication; ICJ and TTA results are negative; GraphSAGE comparisons are seed-sensitive; M5/M6 experiments are synthetic mechanism evidence. Production LIVE remains NO-GO pending independent security, governance, disaster-recovery, operations, browser-acceptance and operator sign-off.

## Problem statement

Software-supply-chain incidents span multiple technical layers, while security monitoring commonly observes each layer through separate event streams and detectors. Correlation based only on temporal or endpoint proximity can incorrectly imply causality, and text-only triage can lose structured identity and provenance. The project asks whether a SOC platform that preserves content-addressed evidence, models typed cross-layer provenance and performs deterministic verification can improve investigation quality over isolated detectors and text-only triage. The question requires independent, source-grounded benign and malicious evidence, matched experimental arms, group-aware splits and external operational acceptance. The current dataset and evaluation limitations prevent a positive answer; they are reported as part of the result rather than concealed.

## Executive summary

Chain2Wire-SOC is an evidence-oriented security operations platform for investigating multi-stage software-supply-chain activity. It combines a streaming ingestion path, event normalization, evidence persistence, cross-source correlation, deterministic verification, triage and a dashboard/API surface. DEMO and LIVE modes are separated to support repeatable experiments without confusing synthetic data with authorised operational telemetry.

The project investigates whether cross-layer provenance correlation combined with deterministic verification can improve multi-stage attack detection and reduce false-positive SOC decisions. **The central research hypothesis is not established by the available experiments.** R1 and R2 remain untested on admissible independent evidence; R3 and R4 produced negative results that are preserved in this report.

**Latest repository snapshot — 2 January 2027.** Main is `ec02b28eb751a10737966e71e48b36063e408dd2` (PR #387 merge). All 17 push-triggered workflows observed on this exact SHA completed successfully (17/17). PR #388 remains the open documentation-only closeout. Four PR-head workflows passed on its previously observed head `fb606f763f5f4879a29cfffd53031bce98a87b8a`; this documentation refresh creates a new head and requires fresh checks. No review submissions or review threads were recorded. The rulesets API returned no rulesets, but branch-protection access returned HTTP 403; required reviews/checks are therefore unverified. Release evaluation [#53204290490](https://github.com/Shrulex/chain2wire-soc/actions/runs/53204290490) passed workflow gates and withheld publication because PR #388 was open.

The last completed exact-main source matrix remains historical evidence on `b5b215f02df3486af704369d40ba4e5261da12ab`; it must not be transferred to `ec02b28eb751a10737966e71e48b36063e408dd2`. On current main the 17-run matrix is:

| Workflow | Run ID | Outcome |
|---|---:|---|
| Core CI | [#53199098679](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098679) | PASS |
| Dependency Security Audit | [#53199098731](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098731) | PASS |
| Dual-runtime Compose | [#53199098857](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098857) | PASS |
| GraphSAGE held-out evaluation | [#53199098856](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098856) | PASS |
| TTA held-out evaluation | [#53199098633](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098633) | PASS |
| Bastet ICJ evaluation | [#53199098722](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098722) | PASS |
| Redpanda HA/failover | [#53199098697](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098697) | PASS |
| PostgreSQL backup/restore | [#53199098684](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098684) | PASS |
| Clean-clone reproducibility | [#53199098970](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098970) | PASS |
| Local LIVE TLS | [#53199099013](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199099013) | PASS |
| Keycloak OIDC/RBAC | [#53199098810](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098810) | PASS |
| Deterministic verifier ablation | [#53199098671](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098671) | PASS |
| Kubernetes LIVE validation | [#53199098669](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098669) | PASS |
| Optional GNN tests | [#53199098715](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098715) | PASS |
| CISA KEV compatibility | [#53199098911](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098911) | PASS |
| Deterministic synthetic SOC ablations | [#53199098719](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098719) | PASS |
| Track C evidence integrity | [#53199098680](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098680) | PASS |

- RC.7 remains latest at `9cb2db493f14fdb93ff1a53d33a380693114c9b9`; tag unsigned, GitHub `immutable=false`; no RC.8.
- Guarded release evaluation [#53204290490](https://github.com/Shrulex/chain2wire-soc/actions/runs/53204290490) passed mandatory workflow checks and all 17 exact-main push workflows, but returned **WAITING** because PR #388 remained open; tag creation was skipped. RC.7 remains latest, targeting `9cb2db493f14fdb93ff1a53d33a380693114c9b9`; its annotated tag is unsigned and GitHub reports `immutable=false`. RC.8 was not published.
- R4 latest exact-main TTA report [#53199098633](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098633), artifact ZIP SHA-256 `61214f27774297dce86fbdac3762b41617ef1a06373362ac8e96b7fa03fd5fae`, reproduces no detection lift; TTA remains disabled.
- M6 [#53199098719](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098719), artifact ZIP SHA-256 `3034bc57485fb2e97bcab0e0a620f724cd26ae205062dbe7dba0b6b3b05b9337`; manifest/results/summary hashes verified; synthetic only.
- GraphSAGE #53199098856 completed successfully and its artifact/checkpoint hashes were verified; its matched-baseline and ablation results are in the exact-main section. Bastet #53199098722 completed successfully: calibrated ICJ abstained on all 166 held-out findings (0% coverage, 100% human review, all-example Macro-F1 0.000); TF-IDF Macro-F1 was 0.28155 and text-only Qwen 0.08953. The paired 20,000-resample repository-group bootstrap showed ICJ underperforming both comparators. This is a vulnerability-taxonomy result, not SOC incident-triage ground truth.
- R1/R2 remain externally blocked. Production LIVE NO-GO pending C1–C6.

## Historical main and research evidence addendum — 31 December 2026, 05:10 UTC (superseded)

Current main after PR #377: `629016eeb27cebeddae4916008fe7c790fa48839`. Exact-main workflow runs are listed in README and machine-readable ledger; at the time this addendum was prepared all 15 were queued. Do not claim those runs passed until their exact run conclusions are complete.

The matched-feature TQH-C2 experiment uses 29 features shared with GraphSAGE, without adjacency/message passing for the tabular comparators. Matched logistic F1=0.9761, matched HGB F1=0.9554, and GraphSAGE seeds F1=0.9652/0.9640/0.9934. Paired capture-cluster bootstrap is seed-sensitive and does not show a stable graph advantage. Testbed D shares the Merlin C2 family with training Testbed B, so the result is not independent-adversary validation. See [complete report](research/TQH_C2_MATCHED_FEATURE_BASELINES_2026-12-31.md).

A rerun on documentation-only main SHA `995eccbee2a79da5d605350603adfaac965971cf` completed in [workflow #53260235904](https://github.com/Shrulex/chain2wire-soc/actions/runs/53260235904), artifact [#18450358496](https://github.com/Shrulex/chain2wire-soc/actions/runs/53260235904/artifacts), ZIP SHA-256 `c6a21b974d1d382dfba2eae2b9a0946f86ac3dc0f306bfa149508d6b435f3037`. It reproduced seed-42/43 F1 as 0.9652379/0.9639929, but seed-44 F1 was 0.9934188 versus 0.9881616 on the previous exact-main run #53199098856. The seed-44 checkpoint SHA also changed (previous `d1caf7271a75e2bd5470abbca88b9efe828e2cbd650733a4bdc9c6f247636b04`; rerun `33f53b895706303782295620367aa399eac10d187f54a80f9953b12c97f8dc0e`). The code and pinned dataset inputs were unchanged between these main commits; the cause of this run-to-run variation has not been isolated. Preserve both snapshots and do not describe the seed-44 result as bitwise reproducible.

External research and production blockers remain explicit: R1 publisher crosswalk and independent review; R2 independently sourced execution groups and blinded adjudication; Track C independent security/identity/DR/operations/browser/operator evidence. Production LIVE remains NO-GO.

## 1. Objectives

1. Build a reproducible SOC platform for multi-source security telemetry.
2. Preserve evidence identity, provenance and idempotent processing.
3. Separate causal provenance from contextual correlation.
4. Integrate deterministic verification and structured triage.
5. Evaluate graph, tabular, LLM and adaptation approaches with group-aware splits and explicit limitations.
6. Provide a clear boundary between laboratory acceptance and production readiness.

## 2. Implemented platform

The platform uses source adapters and a Redpanda-compatible streaming path, normalization, durable event/evidence persistence, correlation and verification services, a read-only API and a dashboard. The delivery contract is at-least-once transport with idempotent persistence; it is not described as exactly-once transport. Evidence references are content-addressed, and relationships are classified by the strength of the underlying identity.

The platform supports DEMO and LIVE operating modes. DEMO is intended for repeatable inert scenarios. LIVE requires separately configured identity, tenant, persistence, audit and operational controls. The public hosted showcase is read-only and does not constitute external authenticated LIVE acceptance.

## 3. Research design

The central hypothesis is tested through four workstreams:

- **R1:** SynthChain event-level lineage and paired graph/tabular reconstruction.
- **R2:** independent deterministic-verifier execution groups with blinded adjudication.
- **R3:** ICJ triage compared with text-only and conventional text baselines.
- **R4:** held-out encrypted-flow adaptation with poisoning and quarantine controls.

The experimental unit is the independent group (scenario, repository, capture or execution group), not individual correlated events or repeated runs. Unknown labels remain unknown. Paired model comparisons must use the same held-out groups. A successful workflow means that the evaluation ran and its assertions passed; it does not mean the evaluated model performed well.

## 4. Results

### R1 — SynthChain v4 [8,9]

The publisher describes 593,729 normalized telemetry records, seven scenarios, eleven source types and 2,919 unique IOC file-line/offset references. The audit found 2,152 literal IOC-positive lines, 685 non-literal UNKNOWN references, four blank UNKNOWN references and 78 Parquet/binary UNKNOWN offsets. The latest paired-policy audit [#52776958182](https://github.com/Shrulex/chain2wire-soc/actions/runs/52776958182), artifact [#18251906308](https://github.com/Shrulex/chain2wire-soc/actions/runs/52776958182/artifacts/18251906308), compares naive-distinct and UTC-normalized timestamps against the same pinned archive. The conservative policy finds 2,623 unique candidates (2,619 Zeek plus four Azure process), 77,153 no-candidate rows, 2,312 insufficient-identifier rows and six unsupported rows. UTC normalization finds 28,910 unique candidates, 5,144 ambiguous rows, 45,722 no-candidate rows, 2,312 insufficient-identifier rows and six unsupported rows. All 2,623 conservative candidates are shared; UTC adds 26,287 candidates, mostly SC4 Suricata `eve.json`. The UTC assumption remains sensitivity-only because the publisher parser is absent from the public archive. The review packet contains 100 candidate, 100 ambiguous and 100 unresolved tasks per reviewer in separate 300-row files. No reviewer decisions or custodian attestation are yet available. The paired graph/tabular experiment has not been run on an admitted cohort. No event-level FPR, specificity or detection lift is claimed. See [R1 timestamp-policy comparison and review handoff](research/R1_TIMESTAMP_SEMANTICS_SENSITIVITY_2026-12-30.md).

**Uploaded archive re-audit (2 January 2027):** the actual `SynthChain-CCS26-AE.zip` was rechecked at SHA-256 `b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893` (37,510,303 bytes); ZIP integrity passed and all 199 non-manifest members matched the internal SHA-256 manifest. The 2,919 unique IOC locators are not all positive labels: 2,152 are literal positive text lines, 685 non-literal text references and four blank text references remain UNKNOWN, and 78 Parquet offsets remain UNKNOWN without a verified row-index contract. The archive's root `LICENSE` and `CITATION.cff` declare Apache-2.0; record-level CC BY 4.0 is described in the prior repository acquisition audit, so component-level rights remain unresolved. DataCite/ORCID metadata groups the user-reported version DOI `10.5281/zenodo.23884315` and embedded citation DOI `10.5281/zenodo.18545445` under concept DOI `10.5281/zenodo.18481571`; the exact version-specific file metadata for 23884315 still requires publisher confirmation. Two SC5 IOC `count` fields differ from their explicit line-list lengths (21 vs 15; 71 vs 19) and need semantic clarification. See [the full uploaded-archive re-audit](research/SYNTHCHAIN_V4_REAUDIT_2027-01-02.md).

### R2 — deterministic verifier

The existing four-case integration corpus reuses two Forge and two package execution pairs. Its labels derive from the same verification evidence being evaluated. It is a mechanism test, not an independent accuracy benchmark. A refreshed public-corpus screen found no drop-in replacement: SmartBugs CGT and CVE Smart Contracts are source-level labels, SCONE-bench and PoPoC are positive-only exploit corpora, and the 389-case Smart Contract Benchmark has only 17 safe cases and no per-case runtime execution manifests in the repository. Separate reviewer 1 and reviewer 2 intake templates now prevent verdict leakage. Independent execution groups, non-circular label evidence, adjudication and custodian attestation are still required. The R2 intake remains empty.

### R3 — ICJ triage [11]

The repository-disjoint Bastet benchmark includes 166 findings from 42 repository groups.

| Method | Macro-F1 | 95% group-bootstrap CI |
|---|---:|---:|
| TF-IDF + LinearSVC | 0.2815 | 0.2291–0.3393 |
| Text-only Qwen 0.5B | 0.0895 | 0.0484–0.1300 |
| Calibrated ICJ Judge | 0.0000 | 0.0000–0.0000 |

The calibrated ICJ Judge abstained on all 166 cases, resulting in zero coverage and 100% human review. Stable validation precision across folds was 0.2222–0.4286, with Wilson lower bounds 0.0632–0.1582 against a frozen 0.70 acceptance target. This is a fail-closed outcome, not automated triage success. The exact-main four-fold Bastet evaluation [#52828356720](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356720) retained the same Macro-F1 ordering: TF-IDF 0.2815467, text-only Qwen 0.0895319, calibrated ICJ 0.0000000; ICJ coverage 0%, human review 100%. Its paired 20,000-replicate repository-group bootstrap estimated ICJ−TF-IDF Macro-F1 delta −0.2797343 (95% CI −0.3387454 to −0.2313217) and ICJ−text-only delta −0.0907843 (−0.1370974 to −0.04982799); no resample favored ICJ. TF-IDF outperformed the tested LLM configurations. The task is vulnerability-finding taxonomy classification, not end-to-end SOC incident triage.

### R4 — TTA

On 11,528 held-out TQH-C2 flows, the frozen scorer achieved recall 2.2912%, FPR 1.3384%, precision 26.01% and F1 0.0421. The pseudo-label-gated adaptation stress accepted three attack updates. Group-bootstrap 95% intervals were 0–2.8697% for recall, 1.1592–1.4874% for FPR and 0–0.0537 for F1. The durable quarantine staged 23 candidates but applied zero without reviewer approval. The latest exact-main TTA run [#52828356775](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356775), artifact [#18271519959](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356775/artifacts/18271519959), reproduced no detection lift: frozen, pseudo-label-gated and quarantine-only modes had identical recall 2.2912%, FPR 1.3384%, precision 26.01% and F1 0.0421 across seeds 42–44. Under forced drift, confidence-only self-training accepted 100 of 9,820 malicious update attempts; durable quarantine staged 256 and committed zero, with no pending candidates after authorized rollback; trusted feedback accepted zero malicious updates. TTA remains disabled from scorer use. See [R4 revalidation](research/R4_TTA_REVALIDATION_2026-12-30.md).

### Graph transfer [6,7,10]

On 80,013 benign CESNET-QUIC22 flows, frozen GraphSAGE FPR was 78.8984%, compared with 8.0074% for frozen edge-logistic. After temporal calibration, held-out-week GraphSAGE FPR was 4.8193% (day-bootstrap 95% CI 3.8998–5.4588), essentially equal to edge-logistic at 4.8143% (4.6269–4.9680). The intervals overlap. CESNET is benign-only for this evaluation; attack recall cannot be estimated. No general graph advantage is claimed.

## 5. Statistical and research integrity

The project preserves negative and inconclusive results. It uses group-aware resampling where available, paired comparisons on identical held-out groups, frozen splits and thresholds, and explicit UNKNOWN handling. The R2 scoring method uses a class-stratified group bootstrap, preserves paired samples across arms, and refuses inferential scoring below 10 independent test groups per class; 20+ per class and a prospective power analysis are the confirmatory target. This methodological improvement does not replace the missing independent corpus.

## 6. Limitations

- R1 lacks exact step-event-to-raw-record lineage and independent benign labels.
- R2 lacks independent execution groups, blinded human adjudication and custodian attestation.
- R3 shows no ICJ advantage and zero calibrated coverage.
- R4 shows no adaptation lift and exposes pseudo-label poisoning risk.
- CESNET transfer does not establish attack recall because the cohort has no attack labels.
- CI and single-host laboratory tests do not certify production operation.

## 7. Conclusion

The project delivers a substantial SOC engineering platform and reproducible evaluation infrastructure. The experiments do not currently establish that provenance correlation plus deterministic verification improves detection or reduces false-positive decisions. The ICJ and TTA negative findings remain part of the result, and GraphSAGE has not demonstrated an advantage over a simpler baseline on the independent benign transfer cohort.

The defensible contribution is the integrated engineering design, evidence integrity, separation of causal and contextual relationships, explicit uncertainty handling and fail-closed automation. R1 and R2 remain open pending independent external evidence. Production LIVE remains NO-GO pending independent security testing, privacy review, operational resilience validation and operator sign-off.

## 8. Reproducibility

- Repository: https://github.com/Shrulex/chain2wire-soc
- RC.7 research/lab candidate: https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.7
- Research closeout: [Track B evidence and limitations](research/TRACK_B_RESEARCH_COMPLETION_STATUS_2026-12-30.md)
- Dataset manifest: [DATASET_MANIFEST.md](research/DATASET_MANIFEST.md)
- R1 exact-lineage review protocol: [R1_SYNTHCHAIN_V4_BOUNDED_ABLATION_PROTOCOL.md](research/R1_SYNTHCHAIN_V4_BOUNDED_ABLATION_PROTOCOL.md)
- Track B evidence closeout: [TRACK_B_RESEARCH_COMPLETION_STATUS_2026-12-30.md](research/TRACK_B_RESEARCH_COMPLETION_STATUS_2026-12-30.md)
- R2 adjudication protocol: [R2_INDEPENDENT_ADJUDICATION_PROTOCOL.md](research/R2_INDEPENDENT_ADJUDICATION_PROTOCOL.md)
- R2 external dataset screening: [R2_EXTERNAL_DATASET_SCREENING.md](research/R2_EXTERNAL_DATASET_SCREENING.md)

**Academic review:** this report is a research/lab submission draft. It does not claim independent peer review, completed R1/R2 efficacy experiments or production certification.


## Exact-main research addendum — 2 January 2027

- **M6 synthetic mechanism reproduction:** [run #53190235218](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235218), artifact [#18421891267](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235218/artifacts/18421891267), passed on main `b5b215f0`. The 16-scenario fixture, results and summary content hashes exactly match the prior exact-main run. This is deterministic fixture evidence only.
- **R4 TTA:** [run #53190235138](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235138), artifact [#18422326896](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235138/artifacts/18422326896), passed on the same main. Frozen, pseudo-label-gated and quarantine-only metrics remain identical: recall 2.2912%, FPR 1.3384%, precision 26.01%, F1 0.0421. Confidence-only self-training accepted 100 malicious updates in the forced-poisoning replay; durable quarantine committed zero after rollback; trusted feedback accepted zero. TTA remains disabled in LIVE.
- **Graph feature ablations:** an earlier intermediate poll recorded the downstream consumer failure after the checkpoint filename changed. PR #386 restored the full-checkpoint naming contract. The superseding exact-main workflow [#53199098856](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098856) passed on `ec02b28eb751a10737966e71e48b36063e408dd2`; all 15 checkpoint hashes matched the report manifest. The paired 12-capture-group results remain seed-sensitive and show no stable advantage over matched tabular baselines or stable feature-family effects.
- **R1/R2:** publisher crosswalk request and custodian handoff are prepared; no external publisher crosswalk, independent reviewer returns, blinded adjudication or custodian attestation has been received. No supervised R1 event-level metrics or independent R2 accuracy claim is made.


## Exact-main GraphSAGE and feature-ablation result — 2 January 2027

PR #384 introduced four node-feature-family ablations; PR #386 restored the full checkpoint naming contract so the CESNET consumer can load the same full model. The exact-main workflow [#53199098856](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098856) passed on `ec02b28eb751a10737966e71e48b36063e408dd2`. Artifact [#18426325640](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098856/artifacts/18426325640) has ZIP SHA-256 `2db60b5c4fb316769faebe2de2b79ec19a6e615479bcff35e301aeeae30bf136`; report JSON hash `2b46dca05eeabfac47a047a9c92bd8349edbffbb595a871c70227e9156f072a1`. All 15 checkpoint files (three full model seeds and four feature-family ablations × three seeds) matched their report-manifest SHA-256 values.

The 9,227-flow held-out Testbed D results were GraphSAGE F1 0.96524/0.96399/0.98816 for seeds 42/43/44; matched 29-feature logistic F1 0.97606; matched histogram-gradient-boosting F1 0.95543. Paired capture-group bootstrap intervals show seed 43 significantly below logistic, seed 44 above logistic, and seed 42 inconclusive; every GraphSAGE-vs-HGB interval crosses zero. Feature-family ablation effects also change direction across seeds. **No stable GraphSAGE or feature-family advantage is established.** The capture cohort remains a cross-profile controlled test, with Testbed D sharing the Merlin C2 family with train Testbed B; it is not an independent-adversary or cross-layer PR/build/container experiment. Full metrics, per-seed intervals, ablation details, CESNET benign-only calibration and artifact hashes are in [the matched-feature report](research/TQH_C2_MATCHED_FEATURE_BASELINES_2026-12-31.md).


## References

1. M. Landauer, W. Hotwagner, T. Boenke, F. Skopik, and M. Wurzenberger, “CAM-LDS: Cyber Attack Manifestations for Automatic Interpretation of System Logs and Security Alerts,” *International Journal of Information Security*, vol. 25, article 148, 2026. https://doi.org/10.1007/s10207-026-01318-x.
2. CAM-LDS v2 dataset, Zenodo record 18861762 (2026). https://doi.org/10.5281/zenodo.18861762.
3. THEIA E3 dataset mirror. https://huggingface.co/datasets/alafage/darpa_tc_e3_theia.
4. Official THEIA/REAPr evaluation code. https://github.com/lorenzo9uerra/theseus.
5. THEIA/Theseus evaluation protocol. https://arxiv.org/abs/2608.01454.
6. D. Jeon and D. Park, “TQH-C2: An Encrypted Command-and-Control Traffic Dataset Across Protocols and Encryption Layers,” Zenodo, version 1.2.5 (2026). https://doi.org/10.5281/zenodo.23905375.
7. J. Luxemburk, K. Hynek, T. Čejka, A. Lukačovič, and P. Šiška, “CESNET-QUIC22: A large one-month QUIC network traffic dataset from backbone lines,” *Data in Brief*, vol. 46, article 108888, 2023. https://doi.org/10.1016/j.dib.2023.108888.
8. Z. Tan, W. Guo, J. Luo, T. Brierley, J. Singer, and C. Anagnostopoulos, “An Empirical Study of Observability Limits in Advanced Software Supply Chain Attacks,” ACM CCS 2026. https://doi.org/10.1145/3830454.3846623.
9. Z. Tan, W. Guo, J. Luo, T. Brierley, J. Singer, and C. Anagnostopoulos, *SynthChain-CCS26-AE: SynthChain public v4 artifact dataset*, Zenodo record 23884315 (2026). https://doi.org/10.5281/zenodo.23884315. Check the dataset manifest for component-level rights and limitations.
10. W. L. Hamilton, R. Ying, and J. Leskovec, “Inductive Representation Learning on Large Graphs,” *Advances in Neural Information Processing Systems 30* (NeurIPS 2017), arXiv:1706.02216.
11. W.-H. Hsu, W.-H. Wang, C.-Y. Liou, T.-R. Ke, and K. Toyoda, “Bastet: A Fine-Grained Expert-Labeled Dataset for DeFi Smart Contract Vulnerability Detection,” arXiv:2606.03387, 2026. https://doi.org/10.48550/arXiv.2606.03387. This evaluation uses only the limited single-tag export documented in the dataset manifest, not the full paper corpus.



## R3 exact-main replication — 2 January 2027

The exact-main Bastet/ICJ run [#53199098722](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098722) completed successfully on `ec02b28eb751a10737966e71e48b36063e408dd2`. Artifact [#18426638122](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098722/artifacts/18426638122) has SHA-256 `8fc273fb64069bd62ad224ff0e45148cead46532b5111da38459f4fd8b61227a`. The available CC BY-NC 4.0 Bastet export has 572 tagged rows versus 849 annotations described in the paper; the evaluated set is 166 single-tag examples across 42 repository groups. A predeclared order-stability/selective-precision gate failed in all four folds and abstained on all 166 held-out examples (0% coverage, 100% human review, all-example Macro-F1 0.000). TF-IDF Macro-F1 was 0.28155 (group-bootstrap CI 0.22906–0.33929); text-only Qwen 0.08953 (0.04841–0.12998). In 20,000 paired repository-group bootstrap resamples, ICJ-minus-TF-IDF Δ was −0.27973 (95% CI −0.33875 to −0.23132); ICJ-minus-Qwen Δ was −0.09078 (−0.13710 to −0.04983). This is a negative vulnerability-taxonomy result, not SOC incident-triage ground truth.

The frozen gate required forward/reverse label-order agreement, at least 10 stable validation predictions per fold, and a 95% Wilson lower precision bound of 0.70. All four folds failed. Selective Macro-F1 is undefined because no predictions were accepted. The raw order-sensitive diagnostic must remain distinct from the final calibrated policy; do not present abstention as improved classifier utility. The available export lacks row-level reviewer identity/status and is not the complete paper-described annotation corpus.
