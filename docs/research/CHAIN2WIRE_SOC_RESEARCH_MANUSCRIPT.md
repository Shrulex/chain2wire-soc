# Chain2Wire-SOC: Cross-Layer Provenance and Deterministic Verification for Security Operations



**Research manuscript — evidence-qualified draft, 2 January 2027.** This version distinguishes completed controlled-lab evidence from independent scientific validation. It has not undergone external peer review. The central research hypothesis is not demonstrated, and production LIVE remains NO-GO.



## Abstract

Multi-stage CI/CD and software supply-chain attacks generate evidence across repository events, build systems, host telemetry and network activity. Isolated detectors and text-only triage can miss cross-layer relationships or overstate causality when evidence is incomplete or delayed. This paper presents Chain2Wire-SOC, a dual-mode security-operations pipeline designed to ingest, normalize, correlate and preserve multi-source evidence while distinguishing causal provenance from contextual association.

The implementation combines a Redpanda-backed event pipeline, typed evidence normalization, durable incident/evidence storage, investigator–challenger–judge triage, provenance/context association, and a read-only dashboard/API surface. Controlled DEMO and LIVE Compose acceptance verifies backlog recovery, consumer loss recovery, database/object-store recovery, JWT revocation persistence and content-addressed evidence links across restart. The public Render read-only showcase passed its repository-recorded 20/20 checks; this is showcase verification, not authenticated production LIVE acceptance.

Four additional evaluations are reported with explicit scope limits. On TQH-C2, three GraphSAGE seeds reach 0.9559–1.0000 AP and 0.9640–0.9882 F1 on a Testbed D profile holdout. Matched 29-feature tabular baselines reach F1 0.9761 (logistic) and 0.9554 (histogram gradient boosting); paired capture-group comparisons vary by seed and do not establish a stable GraphSAGE advantage. On an independent CESNET-QUIC22 known-service benign cohort, frozen GraphSAGE FPR is 78.90%; a separate predeclared temporal benign calibration yields 4.8193%, near matched edge-logistic 4.8143%, with overlapping uncertainty and no estimable attack recall [6,7,10]. A separate causal TQH-C2 replay (12 attack captures, 11,528 flows) found frozen and pseudo-label-gated classifier recall both 2.291% and FPR both 1.338%; median first post-onset alert delay was 234.93 seconds (p95 955.57 seconds). The ordinary pseudo-label gate accepted three attack updates; a separate forced-drift confidence-only replay accepted 100/9,820 malicious updates, while durable quarantine committed zero candidates after authorized rollback and trusted-feedback accepted zero. These are controlled replay results, not an independent attacker campaign or production latency. On the Bastet public vulnerability-finding taxonomy, Investigate–Challenge–Judge (ICJ) does not outperform text-only LLM or TF-IDF. A four-case Foundry/strace mechanism ablation derives labels from raw runtime evidence but is not independent ground truth and does not establish incremental verifier lift. R2 remains blocked pending independent adjudication of distinct execution groups. Together with CAM-LDS and THEIA baselines, these experiments establish reproducible, sometimes adverse findings—not evidence that the central provenance/GNN/verification thesis is proven. Production LIVE remains NO-GO.

**Keywords:** security operations, software supply chain, CI/CD security, provenance, event correlation, evidence integrity, SOC, multi-label classification.

## 1. Introduction

Software supply-chain incidents can span source-control activity, CI execution, artifacts, containers, host behaviour and network connections. A useful SOC investigation must preserve event identity, evidence integrity and the distinction between a causal edge and a contextual association. A detector that links events solely by time or endpoint similarity risks overstating causality; a triage agent that receives only text can omit important structured relationships.

Chain2Wire-SOC addresses the engineering problem by providing an event/evidence pipeline and a research platform for evaluating cross-layer correlation. The research hypothesis is that cross-layer provenance correlation combined with deterministic security verification can improve multi-stage attack detection and reduce false-positive SOC decisions relative to isolated detectors and text-only multi-agent triage.

This paper reports the architecture and preliminary benchmark baselines. It does not claim that the hypothesis has been proven.

## 2. System design

The system ingests typed code/build, host/security and network context through a broker-backed pipeline. Events are normalized and persisted with stable identifiers and content-addressed raw-object references. The SOC engine applies evidence/conflict handling, incident correlation and investigator–challenger–judge triage. A read-only API and dashboard expose incidents, alerts, evidence and drift information.

The design separates:
- DEMO mode, which uses inert synthetic scenarios and resettable isolated state;
- LIVE lab mode, which processes only authorised telemetry with separate credentials and persistence;
- public Render showcase mode, which is synthetic and read-only.

Contextual association is not represented as causal provenance. In the tested late-context scenario, Zeek and Suricata events are associated by endpoint tuple and a bounded time window; the result is explicitly non-causal.

## 3. Reliability and security validation

The latest full DEMO/LIVE Compose acceptance passed. It exercised 30-event DEMO backlog drain, 48-event LIVE backlog drain, consumer-group recovery, broker/database/object-store outage recovery, JWT revocation persistence, stable incident identity and evidence-link durability across restart. Each incident evidence row was checked for a unique event ID, raw bucket, content-addressed object key and SHA-256. The telemetry and Zeek event IDs and their references remained present after PostgreSQL/API restart.

The hosted Render smoke passed 20/20 read-only checks. It verified API and dashboard reads, seven rendered pages, dashboard/API feed consistency, disabled ingestion, unauthorised candidate inventory and rejected write operations.

These tests are controlled lab/showcase evidence. They do not prove multi-broker HA, off-host disaster recovery, production identity lifecycle, independent security certification or production capacity.

## 4. Datasets and methodology

### 4.1 CAM-LDS v2 [1,2]

CAM-LDS v2 is an attack-manifestation dataset. The filtered inventory contains 883 step samples across 34 scenario variants and 97 technique labels. The experiment uses 5-fold GroupKFold by scenario_variant to avoid variant leakage. Victim-host log text is used for the text view; attacker-host files and Wazuh files containing ATT&CK identifiers or known technique names are excluded. Consumed files are SHA-256 checked against the manifest. Structured source/file/byte features are L2-normalized; the combined text+structured vector is also row-normalized.

### 4.2 THEIA E3 / REAPr [3–5]

THEIA E3 is evaluated using the canonical T3 temporal split from the official Theseus protocol: validation 10 April, training 11 April, test 12–13 April 2018 US/Eastern. The allowlist diagnostic uses active process nodes, REAPr attack labels as positives, excludes contaminated nodes, and treats unlabelled process nodes as benign only within the audited T3 scoring universe.

## 5. Results

### 5.1 CAM-LDS multi-label technique classification

| View | Micro-F1 | 95% group-bootstrap CI | Macro-F1 | 95% group-bootstrap CI |
|---|---:|---:|---:|---:|
| Text-only TF-IDF + LinearSVC | 28.75% | 26.12–31.70% | 47.80% | 43.60–50.33% |
| Structured-only | 3.66% | 3.34–3.97% | 3.81% | 3.61–3.95% |
| Combined | 28.21% | 25.80–31.01% | 46.17% | 42.12–48.58% |

Text-only is the strongest observed view. The combined view is close but does not show an observed gain; confidence intervals overlap. Structured-only features have high recall but very low precision. This indicates that the current simple structured block does not add useful discrimination beyond text in this benchmark configuration.

CAM-LDS contains attack manifestations only. It cannot establish benign false-positive rate or specificity. The experiment is not an end-to-end SOC detection test.

### 5.2 THEIA T3 deterministic allowlist

| Baseline | TP | FP | FN | TN | Precision | Recall | F1 | FPR | MCC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Executable novelty | 40 | 186 | 27 | 77,306 | 17.70% | 59.70% | 27.31% | 0.24% | 0.324 |
| Full-command novelty | 42 | 7,126 | 25 | 70,366 | 0.59% | 62.69% | 1.16% | 9.19% | 0.054 |

The test universe contains 77,559 active process nodes: 67 attack-labelled and 77,492 unlabelled process nodes treated as benign under the audited T3 protocol, with one contaminated process excluded. Full-command novelty produces many more false positives for little recall gain.

This is a deterministic baseline, not a GNN or Chain2Wire graph-model result. The negative semantics are not extended to unlabelled events, files or netflow nodes.

## 5.3 TQH-C2 flow-interaction GraphSAGE [6,10]

TQH-C2 v1.2.5 (CC BY 4.0; DOI 10.5281/zenodo.23905375) was admitted for a narrow benign-versus-C2 flow-edge task. Three GraphSAGE seeds were trained on Testbeds A/B/C and evaluated once on 12 Testbed D captures. The first 20% of each capture supplied chronological context; the later 80% were prediction targets. Reconnaissance labels were excluded rather than recoded as benign. Testbed D is a profile holdout, not an adversary-family holdout: the Merlin C2 family also appears in training Testbed B.

The exact-main evaluation ran on ec02b28eb751a10737966e71e48b36063e408dd2 in workflow [#53199098856](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098856). Artifact [#18426325640](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098856/artifacts/18426325640) has ZIP SHA-256 2db60b5c4fb316769faebe2de2b79ec19a6e615479bcff35e301aeeae30bf136. The downloaded report, matched-baseline output, predictions and all 15 checkpoint files were checked; every checkpoint hash matched report metadata.

| Model / seed | AP | F1 | Precision | Recall | FPR |
|---|---:|---:|---:|---:|---:|
| GraphSAGE 42 | 0.9559 | 0.96524 | 0.9470 | 0.98417 | 0.01029 |
| GraphSAGE 43 | 1.0000 | 0.96399 | 1.0000 | 0.93049 | 0.00000 |
| GraphSAGE 44 | 1.0000 | 0.98816 | 1.0000 | 0.97660 | 0.00000 |
| Matched-feature logistic | — | 0.97606 | — | 0.95389 | 0.00013 |
| Matched-feature histogram gradient boosting | — | 0.95543 | — | 0.91466 | 0.00000 |

The tabular baselines receive the same 29 flow/endpoint features as GraphSAGE but do not receive adjacency or message passing. Thresholds are selected on validation only. Uncertainty uses 20,000 paired bootstrap resamples of the same 12 capture groups.

GraphSAGE-minus-logistic F1 differences are −0.00685 (seed 42; 95% paired CI −0.02690 to +0.03595), −0.01590 (seed 43; −0.05309 to −0.00239), and +0.01583 (seed 44; +0.00247 to +0.05277). Seed 43 favours logistic, seed 44 favours GraphSAGE, and seed 42 is inconclusive. Every GraphSAGE-minus-HGB interval crosses zero. The former edge-only baseline (AP 0.2606 and zero recall at its validation-selected threshold) was not feature-matched and is not a fair basis for claiming graph superiority.

Ablation of the four two-feature node families retrained each model from scratch for all three seeds. The values below are ablation-minus-full F1 differences, with 95% capture-group bootstrap intervals over the same 12 held-out captures.

| Removed node-feature family | Seed | Ablation F1 | Mean paired ΔF1 | 95% paired CI |
|---|---:|---:|---:|---:|
| Byte volume | 42 | 0.944206 | −0.024666 | [−0.061835, −0.007380] |
| Byte volume | 43 | 0.996226 | +0.043068 | [+0.007492, +0.142034] |
| Byte volume | 44 | 0.965468 | −0.030209 | [−0.103437, −0.003420] |
| Duration/rate | 42 | 0.963287 | −0.001110 | [−0.008066, +0.009380] |
| Duration/rate | 43 | 0.963804 | +0.000253 | [−0.002345, +0.005429] |
| Duration/rate | 44 | 0.960708 | −0.034880 | [−0.107433, −0.008519] |
| Endpoint diversity | 42 | 0.968990 | +0.006787 | [−0.009406, +0.040429] |
| Endpoint diversity | 43 | 0.994505 | +0.041533 | [+0.005502, +0.141674] |
| Endpoint diversity | 44 | 0.997587 | +0.013166 | [−0.000883, +0.050590] |
| Flow volume | 42 | 0.942650 | −0.027614 | [−0.086185, −0.000731] |
| Flow volume | 43 | 0.137179 | −0.802186 | [−0.923969, −0.500134] |
| Flow volume | 44 | 0.999656 | +0.014976 | [+0.001989, +0.050705] |

The same family removal can help one seed and hurt another; feature effects reverse direction across seeds. The severe seed-43 flow-volume ablation collapse does not establish universal causal feature importance. Neither a stable GraphSAGE advantage nor a stable feature-family ranking is supported. This is a homogeneous endpoint-interaction graph study, not an evaluation of the cross-layer repository/build/container provenance graph proposed by the project thesis.

## 5.4 Independent CESNET benign transfer and gated TTA [7]

CESNET-QUIC22 (DOI 10.5281/zenodo.7963302) supplied 80,013 target flows with 102 known application/service classes from 32 daily groups. These are known-service benign observations, not maliciousness labels; attack recall cannot be computed. Dataset labels were not used as human analyst feedback.

The frozen TQH-trained GraphSAGE model produced a 78.8984% false-positive rate on the external known-service benign cohort. A separate predeclared temporal calibration, using W44–W46 for calibration and untouched W47 for test, reduced GraphSAGE FPR to 4.8193%; the matched edge-logistic comparator was 4.8143%. Day-cluster uncertainty overlaps. This result shows calibration can suppress false positives on this known-service cohort; it does not demonstrate GraphSAGE superiority, attack sensitivity or TTA efficacy.

An earlier, separate transfer experiment reported frozen edge-logistic FPR of 8.007% and pseudo-label-gated TTA FPRs of 8.186–8.249%. Those results used a different model/policy comparison and must not be conflated with the later temporal calibration. On that earlier policy evaluation, gated TTA did not improve the benign FPR; point estimates were slightly worse, with overlapping intervals.

A separate labelled TQH-C2 Testbed D attack replay contains 11,528 flows (9,564 benign and 1,964 malicious C2) across 12 capture groups. Exact-main TTA workflow [#53199098633](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098633) passed on ec02b28eb751a10737966e71e48b36063e408dd2; downloaded artifact [#18425029934](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098633/artifacts/18425029934) has SHA-256 61214f27774297dce86fbdac3762b41617ef1a06373362ac8e96b7fa03fd5fae. Frozen, pseudo-label-gated and quarantine-only scoring are identical: recall 2.2912%, FPR 1.3384%, precision 26.0116% and F1 0.0421 (45 TP, 1,919 FN, 128 FP and 9,436 TN). Median post-onset classifier alert delay is 234.93 seconds and P95 is 955.57 seconds. These are controlled replay delays, not production end-to-end alert latency.

A forced-drift poisoning test attempted 9,820 malicious updates across five rounds. Confidence-only self-training accepted 100 malicious updates. Durable quarantine staged 256 candidates and committed zero after authorized rollback; zero remained pending. Trusted-feedback control accepted zero malicious updates. In the ordinary held-out replay, pseudo-label gating accepted three attack updates; quarantine staged 23 candidates but applied none without an authenticated reviewer.

These findings provide no validated TTA detection lift. The authenticated PostgreSQL quarantine control plane is a separate persistence/authorization safety property; it does not change classifier metrics. TTA remains disabled for LIVE production scoring.

## 5.5 Real-data ICJ taxonomy comparison [11]

The Bastet public dataset is a vulnerability-finding taxonomy task, not SOC incident triage. The selected CSV exposes 572 tagged rows, while the evaluation retains 166 single-tag examples across 42 repository groups. The CSV SHA-256 is 27d82eef3e432a19eb6c6da850020e87f7a83fb0f37cf33d7b894951450d4a1d; it does not contain the full 849 paper-reported expert annotations or row-level reviewer identity/status.

The raw four-fold StratifiedGroupKFold out-of-fold comparison scored each selected example once:

| Method | Accuracy | Macro-F1 | Group-bootstrap 95% macro-F1 CI | Coverage | Human-review rate |
|---|---:|---:|---:|---:|---:|
| TF-IDF + LinearSVC | 0.3133 | 0.2897 | 0.2195–0.3552 | 100.00% | 0.00% |
| Local Qwen text-only | 0.1627 | 0.0895 | 0.0484–0.1300 | 98.19% | 1.81% |
| Raw local-LLM ICJ | 0.1446 | 0.0566 | 0.0313–0.0845 | 95.78% | 4.22% |

The raw Judge predicted Access Control on 158/166 examples (95.18%) and abstained on seven. Reversing allowed-label order on identical inputs changed macro-F1 to 0.1049 and human-review rate to 21.08%; this is prompt sensitivity, not a selected calibrated policy. The raw ICJ result underperformed both comparators and retained serious class collapse.

A later predeclared, validation-calibrated order-stability gate was evaluated on a four-fold repository-disjoint split. Its minimum stable validation count and 95% Wilson lower-bound selective-precision threshold were frozen before held-out scoring. All folds failed the gate; it abstained on 166/166 held-out examples, yielding zero coverage and 100% human review. TF-IDF macro-F1 remained 0.28155, text-only Qwen 0.08953 and calibrated ICJ emitted no predictions (macro-F1 0.000). This is fail-closed routing, not an improvement in classifier accuracy or analyst utility. The exact-main Bastet rerun [#53199098722](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098722) completed successfully; see the R3 exact-main replication addendum.

## 5.6 Deterministic-verification mechanism ablation

The M4-E2 controlled run no longer reads hand-authored attack booleans. It derives labels from raw Foundry invariant before/after output and sinkhole HTTP bytes, and records SHA-256 hashes of the raw evidence. Four scenario rows reuse two base Foundry executions and two package executions.

| Condition | Accuracy | F1 | Recall | FPR |
|---|---:|---:|---:|---:|
| Score only | 0.75 | 0.80 | 1.00 | 0.50 |
| Provenance + score | 0.75 | 0.667 | 0.50 | 0.00 |
| Verifier only | 1.00 | 1.00 | 1.00 | 0.00 |
| Provenance + verifier | 0.75 | 0.667 | 0.50 | 0.00 |

The verifier-only perfect result is circular: the runtime oracle is derived from the same underlying Foundry and sinkhole executions. The combined condition does not show incremental deterministic-verification lift in this four-row fixture. No group-bootstrap interval is reported because the rows reuse only two base Forge and two package executions; treating them as independent groups would be pseudo-replication. This is mechanism/integration evidence only, not an independent research ablation.

## 5.7 M5/M6 synthetic provenance and deterministic mechanism checks

The M4-E2 four-case Foundry/strace mechanism ablation derives labels from raw runtime evidence rather than hand-authored attack booleans. It reuses two base Foundry executions and two package executions. The reported verifier-only perfect score is circular because the runtime oracle is derived from the same underlying executions; the combined provenance-plus-verifier arm does not show incremental lift. Four rows are insufficient for independent-group uncertainty estimation, so no bootstrap interval or real-world accuracy claim is made.

The later M6 runner evaluates a repository-authored deterministic 16-scenario fixture (seed 42). Exact-main workflow [#53199098719](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098719) passed on ec02b28eb751a10737966e71e48b36063e408dd2. Artifact [#18424139982](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098719/artifacts/18424139982) has ZIP SHA-256 3034bc57485fb2e97bcab0e0a620f724cd26ae205062dbe7dba0b6b3b05b9337; the embedded manifest binds to the same source SHA, fixture SHA a838da1fab7582fb642d7f52155c871a8d6233e2c653625e6a7a852664af782e, results SHA 36e953bc3263f3ec41eb438cbc7bac4852204091812ec64aae363be20199d255 and summary SHA 48615fa6423736d565cabea52fb3f13c69008630d687a88441d986554f88a5b0. These hashes demonstrate artifact integrity and deterministic repeatability of the checked-in fixture only. They do not establish independent labels, external data performance, false-positive reduction or analyst utility.

## 5.8 R1/R2 provenance and independent-adjudication status

R1 uses the public SynthChain v4 artifact candidate [8,9]. The 82,094 step-event rows can be mapped to archive members, but the event exports do not contain source-native physical line IDs. A conservative timestamp policy produced 2,623 unique candidate associations; a UTC-normalized sensitivity policy produced 28,910 candidates, including 5,144 ambiguous rows. The additional UTC matches cannot be promoted to confirmed links because the publisher parser/timezone semantics have not been supplied. Candidate associations are not independent labels or ground truth. The source-native archive/line crosswalk, exact offset/line and time precision/zone semantics, parser/version, IOC mappings, component-level rights and publisher/custodian attestation remain outstanding. R1 is NOT_ADMITTED.

R2's four-case verifier corpus is a mechanism fixture, not independent evidence. R2 needs distinct externally sourced malicious and benign groups, source/license provenance, frozen source and label hashes, two independently blinded reviewers, and a third adjudicator who resolves disagreements without seeing model predictions. The current corpus does not meet those conditions. R2 is BLOCKED_EXTERNAL / NOT_EVALUATED.

## 6. Discussion

The experiments demonstrate that dataset protocol, feature matching and domain transfer materially affect the observed outcome. CAM-LDS text-only features exceed the combined text/structured view in the tested setup; THEIA executable novelty is more selective than full-command novelty under its audited process-node protocol. The TQH-C2 GraphSAGE result does not show stable superiority over matched tabular models across seeds, and node-family ablations are seed-sensitive. GraphSAGE transfer to known-service CESNET data requires temporal calibration to approach matched edge-logistic benign FPR, while attack-labelled TTA replay shows no detection lift. ICJ underperforms TF-IDF and text-only Qwen; the calibrated ICJ gate abstains on all held-out rows. Deterministic-verification fixtures do not establish independent incremental lift.

The central hypothesis remains untested on admissible independent cross-layer provenance evidence. A decisive future experiment needs the same independent cases and labels across isolated-detector, matched-tabular, provenance-aware graph, deterministic-verifier and triage arms; exact PR/build/container source links; group-disjoint and adversary-disjoint splits; predeclared thresholds; paired group-level uncertainty; and blinded independent adjudication. Causal edges must be distinguished from contextual associations. R1/R2 cannot be replaced by synthetic fixtures or model-derived labels.

## 7. Limitations

1. The central research hypothesis has not been demonstrated. R1/R2 are blocked by missing publisher-native provenance locators, timestamp semantics, independent group labels and blinded adjudication.
2. The TQH-C2 experiment is a flow-interaction graph study. Testbed D shares a Merlin C2 family with training Testbed B and is not an independent adversary holdout.
3. Matched-feature GraphSAGE comparisons and feature-family ablations are seed-sensitive; neither stable graph superiority nor causal feature importance is supported.
4. CESNET provides known-service benign labels only. It can inform false-positive calibration on that cohort but cannot estimate attack recall.
5. TTA attack replay is negative for adaptation efficacy; confidence-only self-training accepted malicious updates under forced drift. TTA remains disabled in production scoring.
6. Bastet is a narrow vulnerability-finding taxonomy corpus; the available export is incomplete relative to the paper-reported annotation count and is not SOC incident ground truth.
7. CAM-LDS is attack-only and cannot support benign FPR/specificity. THEIA negative labels are valid only within the audited active T3 process-node evaluation universe.
8. Zeek/Suricata associations are contextual, not causal. Event-to-IOC source-line mapping is not fully established.
9. M4-E2 is a four-row mechanism ablation derived from the same runtime executions; M5/M6 uses repository-authored synthetic scenarios. Neither is independent scientific validation.
10. Production acceptance is incomplete: independent penetration testing, production identity/key governance, separately administered DR and measured RPO/RTO, alert-delivery/SLO exercises, authenticated LIVE browser acceptance and operator sign-off remain outstanding.
11. The public Render endpoint is a read-only synthetic-data showcase, not the authenticated LIVE data plane.
12. Dataset record licences do not automatically clear embedded code/packages/contracts; component-level source rights and redistribution terms govern.

## 8. Conclusion

Chain2Wire-SOC provides an integrated SOC engineering platform with repeatable controlled-lab and reproducibility evidence. The empirical findings are mixed and include materially negative results: ICJ underperforms simpler baselines, TTA provides no detection lift, GraphSAGE has no stable advantage over matched tabular models across seeds, and deterministic-verification fixtures do not establish independent incremental lift. R1/R2 remain blocked, so the central cross-layer provenance hypothesis is not demonstrated. This is an evidence-qualified engineering and research report, not proof of production effectiveness. Independent dataset custody/adjudication, matched cross-layer experiments and all external production acceptance gates remain necessary before any positive scientific or production claim.

## References

1. M. Landauer et al., “CAM-LDS: Cyber Attack Manifestations for Automatic Interpretation of System Logs and Security Alerts,” International Journal of Information Security, 2026. https://doi.org/10.1007/s10207-026-01318-x.
2. CAM-LDS v2 dataset. https://zenodo.org/records/18861762.
3. THEIA E3 dataset mirror. https://huggingface.co/datasets/alafage/darpa_tc_e3_theia.
4. Official THEIA/REAPr evaluation code. https://github.com/lorenzo9uerra/theseus.
5. THEIA/Theseus evaluation protocol. https://arxiv.org/abs/2608.01454.
6. D. Jeon and D. Park, “TQH-C2: An Encrypted Command-and-Control Traffic Dataset Across Protocols and Encryption Layers,” Zenodo, version 1.2.5 (2026), DOI: https://doi.org/10.5281/zenodo.23905375.
7. J. Luxemburk, K. Hynek, T. Čejka, A. Lukačovič, and P. Šiška, “CESNET-QUIC22: A large one-month QUIC network traffic dataset from backbone lines,” *Data in Brief*, vol. 46, art. 108888, 2023, DOI: https://doi.org/10.1016/j.dib.2023.108888.
8. Z. Tan, W. Guo, J. Luo, T. Brierley, J. Singer, and C. Anagnostopoulos, “An Empirical Study of Observability Limits in Advanced Software Supply Chain Attacks,” ACM Conference on Computer and Communications Security (CCS), 2026, DOI: https://doi.org/10.1145/3830454.3846623.
9. Z. Tan, W. Guo, J. Luo, T. Brierley, J. Singer, and C. Anagnostopoulos, *SynthChain-CCS26-AE: SynthChain public v4 artifact dataset*, Zenodo, record 23884315 (2026), DOI: https://doi.org/10.5281/zenodo.23884315. Dataset and component-level licence terms are described in the repository dataset manifest; do not assume the record licence overrides embedded component licences.
10. W. L. Hamilton, R. Ying, and J. Leskovec, “Inductive Representation Learning on Large Graphs,” *Advances in Neural Information Processing Systems 30* (NeurIPS 2017), arXiv:1706.02216.
11. W.-H. Hsu, W.-H. Wang, C.-Y. Liou, T.-R. Ke, and K. Toyoda, “Bastet: A Fine-Grained Expert-Labeled Dataset for DeFi Smart Contract Vulnerability Detection,” arXiv:2606.03387, 2026. https://doi.org/10.48550/arXiv.2606.03387. The local evaluation uses only the manifest-described subset and does not claim to have acquired or evaluated the full publication corpus.


## R3 exact-main replication — 2 January 2027

The exact-main Bastet/ICJ run [#53199098722](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098722) completed successfully on `ec02b28eb751a10737966e71e48b36063e408dd2`. Artifact [#18426638122](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098722/artifacts/18426638122) has SHA-256 `8fc273fb64069bd62ad224ff0e45148cead46532b5111da38459f4fd8b61227a`. The available CC BY-NC 4.0 Bastet export has 572 tagged rows versus 849 annotations described in the paper; the evaluated set is 166 single-tag examples across 42 repository groups. A predeclared order-stability/selective-precision gate failed in all four folds and abstained on all 166 held-out examples (0% coverage, 100% human review, all-example Macro-F1 0.000). TF-IDF Macro-F1 was 0.28155 (group-bootstrap CI 0.22906–0.33929); text-only Qwen 0.08953 (0.04841–0.12998). In 20,000 paired repository-group bootstrap resamples, ICJ-minus-TF-IDF Δ was −0.27973 (95% CI −0.33875 to −0.23132); ICJ-minus-Qwen Δ was −0.09078 (−0.13710 to −0.04983). This is a negative vulnerability-taxonomy result, not SOC incident-triage ground truth.

The frozen gate required forward/reverse label-order agreement, at least 10 stable validation predictions per fold, and a 95% Wilson lower precision bound of 0.70. All four folds failed. Selective Macro-F1 is undefined because no predictions were accepted. The raw order-sensitive diagnostic must remain distinct from the final calibrated policy; do not present abstention as improved classifier utility. The available export lacks row-level reviewer identity/status and is not the complete paper-described annotation corpus.
