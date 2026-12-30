# Chain2Wire-SOC: Cross-Layer Evidence Correlation for Software Supply-Chain Security Operations

## Abstract

Software supply-chain incidents unfold across source repositories, build systems, execution environments and network activity. Security operations platforms must correlate evidence across these layers without confusing temporal or host-level proximity with causal provenance. Chain2Wire-SOC implements a streaming and evidence-oriented SOC architecture that combines normalized telemetry, content-addressed evidence references, deterministic verification, graph-based analysis and multi-agent triage. This paper reports the current engineering baseline and the experiments that could be evaluated with available data.

The central hypothesis—that cross-layer provenance correlation combined with deterministic verification improves multi-stage attack detection and reduces false-positive SOC decisions—has **not been established**. The SynthChain v4 archive contains 82,094 publisher-annotated step events. A UTC-normalized, hash-bound audit identified 28,910 unique raw-record candidates (35.22%) and 5,144 ambiguous rows; the remaining rows are unresolved or lack sufficient identifiers. These candidates still require blinded review and custodian confirmation, so exact event-level lineage and the paired graph/tabular experiment remain unadmitted. The deterministic-verifier corpus contains four mechanism cases whose labels are derived from verifier evidence, so it cannot support independent accuracy claims. On a repository-disjoint vulnerability-taxonomy benchmark (166 findings across 42 repository groups), TF-IDF with LinearSVC achieved Macro-F1 0.2815, text-only Qwen 0.5B achieved 0.0895, and the calibrated Investigator–Challenger–Judge (ICJ) pipeline abstained on all cases (Macro-F1 0.0000, zero coverage). On 11,528 held-out encrypted-flow observations, the TTA configuration achieved recall 2.2912%, FPR 1.3384%, precision 26.01% and F1 0.0421; adaptation did not improve these detection metrics. A GraphSAGE transfer evaluation on an independent benign CESNET-QUIC22 cohort initially produced 78.90% FPR; temporal calibration reduced it to 4.8193%, essentially equal to an edge-logistic baseline at 4.8143%. These results motivate evidence provenance and safe abstention as engineering capabilities, but they do not demonstrate detector lift. Production LIVE remains NO-GO pending independent external acceptance.

**Keywords:** security operations, software supply chain, evidence provenance, deterministic verification, graph learning, SOC, abstention, test-time adaptation.

## 1. Introduction

Modern software-supply-chain attacks can cross repository, build, package, host and network boundaries. Each source may reveal only part of an attack chain. A correlation engine can improve investigative context, but weak joins based only on time, host, user or endpoint can create spurious relationships. Similarly, an LLM-based triage system may produce plausible explanations without sufficiently stable evidence or calibrated coverage.

Chain2Wire-SOC investigates a cautious alternative: preserve evidence identity, distinguish causal provenance from contextual association, and combine deterministic verification with learned or rule-based analysis. The project is designed as a SOC engineering platform with DEMO and LIVE modes, a streaming event path, evidence persistence, API/dashboard surfaces and experiment harnesses.

The primary research hypothesis is:

> Cross-layer provenance correlation combined with deterministic verification improves multi-stage attack detection and reduces false-positive SOC decisions compared with isolated detectors and text-only multi-agent triage.

This hypothesis is deliberately treated as falsifiable. The experiments completed so far do not establish it.

## 2. Research questions and claims

- **RQ1 — Provenance and reconstruction:** Does a typed, cross-source evidence graph improve reconstruction of publisher-annotated attack steps over a tabular event baseline when both arms use identical records and scenario splits? The required exact SynthChain event-row lineage is not yet established, so the paired experiment has not been run.
- **RQ2 — Deterministic verification:** Does provenance plus deterministic verification improve performance over score-only, provenance-only and verifier-only arms on independent execution groups? The available four-case mechanism corpus is circular and is not an effectiveness benchmark; independent blinded adjudication is outstanding.
- **RQ3 — ICJ triage:** Does calibrated ICJ triage outperform text-only LLM and conventional text baselines on repository-disjoint vulnerability-finding taxonomy classification? No. The evaluated ICJ system abstained on every test case, while TF-IDF performed better. A paired 20,000-replicate repository-cluster bootstrap over the same out-of-fold predictions estimated ICJ−TF-IDF Macro-F1 delta −0.27997 (95% CI −0.33779 to −0.23188) and ICJ−text-only delta −0.09082 (95% CI −0.13767 to −0.04942); no resample favored ICJ. This is not an independent cohort.
- **RQ4 — Adaptation:** Does test-time adaptation improve held-out malicious-flow detection without admitting malicious updates? No detection lift was observed. A pseudo-label stress test admitted attack updates; the durable quarantine path staged candidates but applied none without reviewer approval.

## 3. System design

Chain2Wire-SOC is organized around the following pipeline:

1. **Collection and transport:** source adapters feed a Redpanda-compatible streaming path. Delivery is treated as at-least-once; idempotent persistence, not exactly-once transport, protects downstream records.
2. **Normalization:** incoming events are normalized into a common security-event representation, with OCSF/ECS-oriented mappings where supported.
3. **Evidence persistence:** events and evidence references are stored with stable identifiers, content hashes and idempotency keys. The system distinguishes evidence identity from an inferred relationship.
4. **Correlation and provenance:** graph edges represent documented relationships such as process lineage, flow identifiers or build references. Time-window, host, user and endpoint similarities are contextual signals, not causal proof.
5. **Deterministic verification:** controlled verification outputs (for example, test assertions and process evidence) can support or challenge a hypothesis. They are not automatically independent labels for the experiment evaluating the verifier.
6. **Triage:** the ICJ roles structure investigation, challenge and adjudication. Calibration and abstention gates are intended to prevent unsupported automated decisions.
7. **Operations surface:** a read-only API/dashboard exposes evidence and case state. DEMO and LIVE modes have separate trust boundaries; the public showcase is not authenticated LIVE acceptance.

The engineering system is a research instrument. Successful CI or deployment checks demonstrate that a workflow completed under its test conditions; they do not demonstrate model accuracy or independent scientific validity.

## 4. Data and experimental methods

### 4.1 SynthChain v4 (R1)

The pinned public SynthChain v4 release describes 593,729 normalized telemetry records, seven scenarios, eleven source types and 2,919 unique publisher IOC file-line references. The bounded audit found 2,152 literal IOC-positive text-line matches, 685 non-literal references, four blank references and 78 Parquet/binary offsets. The latter categories remain UNKNOWN and are not coerced to benign.

The publisher exports 82,094 step-event rows across SC1, SC2 and SC4. A UTC-normalized, hash-bound audit (workflow [#52771915241](https://github.com/Shrulex/chain2wire-soc/actions/runs/52771915241)) identified 28,910 unique one-to-one candidate raw-record links (35.2157%) and zero reverse collisions. These comprise 26,287 SC4 Suricata `eve.json` OUTBOUND_CONN rows (25,463 exact-timestamp and 824 shared-precision), 2,619 SC4 Zeek OUTBOUND_CONN rows (1,798 DNS, 424 file and 397 HTTP), and four SC1 Azure process rows. The audit also found 5,144 ambiguous `eve.json` matches (5,037 exact-timestamp and 107 shared-precision), 45,722 rows with no candidate, 2,312 with insufficient shared identifiers and six unsupported `auth.log` rows. Naive ISO timestamps were normalized as UTC consistently with the publisher's analysis parser; the shared-precision fallback truncates only (never rounds) and requires the complete five-field network tuple. These are candidate links, not independent adjudication. Separate blinded reviewer files have been generated in [artifact #18249278245](https://github.com/Shrulex/chain2wire-soc/actions/runs/52772629560/artifacts/18249278245); no reviewer decisions or custodian attestation are yet available. The paired graph/tabular experiment is therefore not admitted and no event-level FPR, specificity, precision or lift is reported.

The intended comparison freezes whole-scenario folds and uses identical source records, labels and features in both arms: (i) a tabular event baseline and (ii) a typed relationship graph. The effective independent sample is seven scenarios, not hundreds of thousands of correlated telemetry rows. Any future result must report per-scenario reconstruction/step coverage and scenario-level uncertainty. It must not use scenario attack windows as independent benign labels.

### 4.2 Deterministic-verifier corpus (R2)

The current mechanism corpus has four rows derived from two Forge and two package execution pairs. Labels are derived from the same Foundry invariant, process trace or sinkhole evidence consumed by the verifier. This is useful for testing evidence flow and integration contracts, but it is circular for estimating verifier accuracy.

The R2 protocol now requires distinct source cases and independently documented execution groups, two blinded reviewers, a third adjudicator for disagreements, non-circular label evidence, a frozen group-disjoint split and custodian attestation. Separate reviewer 1 and reviewer 2 intake templates prevent verdict leakage before adjudication. A further screen of SmartBugs CGT, CVE Smart Contracts, SCONE-bench, PoPoC and the 389-case Smart Contract Benchmark found no drop-in cohort: the candidates are source-level only, positive-only, lack benign execution groups, or do not independently verify vulnerability claims. The scorer implements a class-stratified cluster bootstrap that preserves the observed malicious/benign group counts and reuses the same resampled groups across all arms for paired differences. This method has regression coverage, but the external intake remains empty, so no R2 performance metric is reported.

### 4.3 Bastet vulnerability-finding taxonomy (R3)

The Bastet evaluation contains 166 eligible findings from 42 repository groups. It uses repository-disjoint folds and group-level bootstrap intervals. The task is selected vulnerability-finding taxonomy classification; it is not end-to-end SOC incident triage.

### 4.4 TQH-C2 encrypted-flow detection and adaptation (R4)

TQH-C2 v1.2.5 provides a controlled encrypted-flow testbed. The held-out profile D test set contains 11,528 flows (9,564 benign and 1,964 malicious C2). Profiles A/B/C supply training/validation data. Profile D shares the Merlin C2 framework with profile B, so this is a transport/profile holdout rather than a fully independent adversary holdout. Malicious reconnaissance rows are excluded because the published binary label encodes C2 only.

The evaluation compares frozen scoring, pseudo-label-gated adaptation, an oracle-confirmed benign upper bound and a durable quarantine path. Oracle feedback is retrospective only. Model thresholds are not selected on the held-out test set.

### 4.5 Graph transfer to CESNET-QUIC22

CESNET-QUIC22 is used as a known-service benign cohort for domain-transfer and false-positive analysis, not as maliciousness ground truth. The evaluation covers 80,013 target benign flows. Because the cohort has no attack labels, attack recall and detection sensitivity are not estimable. Temporal calibration uses earlier weeks and evaluates a later held-out week; the calibrated comparison is GraphSAGE versus edge-logistic on the same benign cohort.

## 5. Results

### 5.1 ICJ triage (R3)

| Method | Macro-F1 | Group-bootstrap 95% CI | Coverage | Human review |
|---|---:|---:|---:|---:|
| TF-IDF + LinearSVC | 0.2815 | 0.2291–0.3393 | 100% | 0% |
| Text-only Qwen 0.5B | 0.0895 | 0.0484–0.1300 | 98.19% | 1.81% |
| Calibrated ICJ Judge | 0.0000 | 0.0000–0.0000 | 0% | 100% |

The calibrated ICJ pipeline abstained on all 166 findings under the predeclared validation gate. Across the four outer folds, stable validation precision was 0.2222, 0.3125, 0.2222 and 0.4286; the corresponding Wilson 95% lower bounds were 0.0632, 0.1416, 0.0900 and 0.1582, all below the frozen 0.70 acceptance target. Prompt-order diagnostics produced Macro-F1 0.0708 and 0.1147 for the two tested orders, with only 50/166 (30.12%) predictions order-stable. The result is a safe referral outcome but provides no automated triage coverage. TF-IDF outperformed both tested LLM configurations.

### 5.2 TTA detection (R4)

| Metric | Frozen / quarantined scorer |
|---|---:|
| Held-out flows | 11,528 |
| Recall | 2.2912% |
| False-positive rate | 1.3384% |
| Precision | 26.01% |
| F1 | 0.0421 |
| Median post-onset alert delay | 234.93 s |
| P95 post-onset alert delay | 955.57 s |

The group-bootstrap 95% intervals were 0–2.8697% for recall, 1.1592–1.4874% for FPR and 0–0.0537 for F1. The frozen, pseudo-label-gated and quarantine-without-review scoring metrics and intervals were identical. The ordinary pseudo-label stress accepted three attack updates; the durable quarantine staged 23 candidates but committed zero without reviewer approval. A subsequent exact-main forced-drift replay accepted 100 malicious updates under confidence-only self-training, while the durable quarantine staged 256 candidates, committed zero, and cleared all pending candidates after authorized rollback; trusted-feedback control accepted zero malicious updates. This demonstrates the value of a fail-closed control boundary, not adaptation efficacy. TTA remains disabled from scorer use. See [the 30 December TTA revalidation](research/R4_TTA_REVALIDATION_2026-12-30.md).

### 5.3 Graph transfer (CESNET)

| Model / protocol | Benign FPR |
|---|---:|
| Frozen GraphSAGE | 78.8984% |
| Frozen edge-logistic | 8.0074% |
| Temporally calibrated GraphSAGE on held-out W47 | 4.8193% |
| Temporally calibrated edge-logistic on held-out W47 | 4.8143% |

The initial frozen graph model did not transfer to the independent benign cohort. On the later held-out week, GraphSAGE FPR was 4.8193% (day-bootstrap 95% CI 3.8998–5.4588) and edge-logistic FPR was 4.8143% (4.6269–4.9680); the intervals overlap. Temporal calibration brought both models near the 5% validation target, but GraphSAGE did not outperform the simpler edge-logistic baseline. The cohort contains no attack labels, so recall cannot be estimated.

### 5.4 R1 and R2

R1's paired SynthChain graph/tabular experiment has not been run on an admitted event-level cohort. R2 has no independent adjudicated test cohort. Neither is a positive or negative model result; both are **not evaluated**.

## 6. Statistical practice

The analysis uses the independent grouping unit where available: repository groups for Bastet, capture groups for TQH-C2, day clusters for CESNET and scenarios for SynthChain. Paired model-arm comparisons must use the same held-out groups. R2's scorer uses a class-stratified cluster bootstrap over independent execution groups, preserving the observed malicious and benign group counts and reusing each resample across all arms. UNKNOWN labels remain outside binary metrics and are reported separately.

Confidence intervals do not repair a biased or non-independent dataset. The seven SynthChain scenarios provide only seven independent groups; a large event count must not be used to imply broad statistical power.

## 7. Threats to validity and limitations

1. **Incomplete lineage:** SynthChain step events have file-level but not raw-record/line identity. Contextual timestamp/host/user/IP joins can create false associations and are not accepted as exact provenance.
2. **Incomplete negative labels:** IOC references are positive-only. Unmatched events are unknown, not benign; FPR and specificity are not estimable for R1.
3. **Circular verifier labels:** R2's existing labels are derived from verifier evidence. Independent execution groups and blinded human adjudication are absent.
4. **Task scope:** Bastet measures vulnerability-finding taxonomy classification, not complete SOC incident detection.
5. **Domain shift:** CESNET benign transfer demonstrates that strong internal graph performance does not guarantee external benign specificity.
6. **Adaptation safety:** pseudo-label feedback can admit malicious updates. Quarantine and reviewer controls reduce unsafe promotion risk but do not improve the measured detector.
7. **External validation:** no independent academic adjudication or production operator acceptance is claimed.

## 8. Conclusion

Chain2Wire-SOC provides an integrated SOC engineering platform for streaming, evidence persistence, correlation, deterministic verification and triage. Its current research evidence does not establish the central hypothesis. The evaluated ICJ pipeline abstained on every case and underperformed the TF-IDF baseline; TTA did not improve held-out detection; and GraphSAGE showed no benign-transfer advantage over edge-logistic after temporal calibration. The SynthChain graph/tabular experiment and independent verifier evaluation remain untested because the required lineage and adjudication evidence is missing.

These negative and incomplete results are retained rather than tuned away. The defensible contribution at this stage is an evidence-aware engineering architecture, reproducible experimental harnesses, explicit separation of causal and contextual relationships, and fail-closed controls for uncertain automated decisions. Production LIVE remains NO-GO until independent security, operational and operator acceptance gates are completed.

## 9. Reproducibility and artifacts

- Repository: https://github.com/Shrulex/chain2wire-soc
- RC.7 research/lab candidate: https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.7
- Current Track B evidence matrix: [TRACK_B_RESEARCH_COMPLETION_STATUS_2026-12-30.md](research/TRACK_B_RESEARCH_COMPLETION_STATUS_2026-12-30.md)
- R1 adapter contract: [SYNTHCHAIN_V4_ADAPTER_OUTPUT_CONTRACT.md](research/SYNTHCHAIN_V4_ADAPTER_OUTPUT_CONTRACT.md)
- R1 audit protocol and review packet: [R1_SYNTHCHAIN_V4_BOUNDED_ABLATION_PROTOCOL.md](research/R1_SYNTHCHAIN_V4_BOUNDED_ABLATION_PROTOCOL.md)
- R2 protocol: [R2_INDEPENDENT_ADJUDICATION_PROTOCOL.md](research/R2_INDEPENDENT_ADJUDICATION_PROTOCOL.md)
- R2 external dataset screening: [R2_EXTERNAL_DATASET_SCREENING.md](research/R2_EXTERNAL_DATASET_SCREENING.md)
- Dataset provenance and licensing: [DATASET_MANIFEST.md](research/DATASET_MANIFEST.md)

**Submission status:** research draft reconciled to RC.7 evidence. R1/R2 are not complete; the central hypothesis is not established. Supervisor review and the external evidence handoffs listed in the Track B closeout remain required.


## References and data provenance

1. Z. Tan et al., *SynthChain: A Synthetic Benchmark and Forensic Analysis of Advanced and Stealthy Software Supply Chain Attacks*, Zenodo record 23884315 (2026), DOI: [10.5281/zenodo.23884315](https://doi.org/10.5281/zenodo.23884315). The exact archive and appendix hashes used in this study are recorded in the repository's SynthChain v4 archive audit.
2. *TQH-C2* encrypted-flow dataset, version 1.2.5, Zenodo record 23905375 (2026), DOI: [10.5281/zenodo.23905375](https://doi.org/10.5281/zenodo.23905375). The experiment excludes malicious reconnaissance rows because the published binary target encodes C2 only.
3. *CESNET-QUIC22* network traffic dataset, Zenodo record 7963302, DOI: [10.5281/zenodo.7963302](https://doi.org/10.5281/zenodo.7963302). The present transfer analysis uses known-service benign labels and does not treat the cohort as attack ground truth.
4. Chain2Wire-SOC source repository and reproducibility artifacts: [github.com/Shrulex/chain2wire-soc](https://github.com/Shrulex/chain2wire-soc), release [v1.0.0-rc.7](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.7).
