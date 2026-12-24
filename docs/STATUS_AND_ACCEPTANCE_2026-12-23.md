# Chain2Wire-SOC — overall status and acceptance report

**Date:** 23 December 2026  
**Validated implementation baseline:** 597473b6c34232c30e9ff838200fa32490b4f934; documentation-only refresh merged as 61e194cf203adfb62ea254caccdab0cc50ea6e66  
**Repository:** https://github.com/Shrulex/chain2wire-soc

## Executive assessment

Chain2Wire-SOC now has a substantial working SOC implementation, repeatable DEMO/LIVE Compose acceptance, a publicly verified read-only Render showcase, and two reproducible real-dataset baseline experiments. The latest CI, dependency-security, artifact-integrity, evidence-link and research-data workflows pass.

The project is **ready for a controlled academic/lab demonstration**, but it is **not certified or approved for production traffic**. The central research hypothesis—whether cross-layer provenance correlation plus deterministic verification improves on isolated detectors and text-only triage—has not yet been demonstrated. The CAM-LDS and THEIA results are baselines, not a GNN/provenance-system victory claim.

## Merged implementation and validation work

- [PR #236](https://github.com/Shrulex/chain2wire-soc/pull/236): CAM-LDS labelled step-manifest inventory and multi-label ground-truth normalization.
- [PR #241](https://github.com/Shrulex/chain2wire-soc/pull/241): artifact integrity smoke test and Python security audit repair.
- [PR #242](https://github.com/Shrulex/chain2wire-soc/pull/242): optional LangGraph triage test workflow.
- [PR #243](https://github.com/Shrulex/chain2wire-soc/pull/243): pinned THEIA E3/REAPr preflight.
- [PR #253](https://github.com/Shrulex/chain2wire-soc/pull/253): cross-job artifact upload/download verification.
- [PR #254](https://github.com/Shrulex/chain2wire-soc/pull/254): canonical THEIA E3 T3 executable/path allowlist baseline.
- [PR #256](https://github.com/Shrulex/chain2wire-soc/pull/256): leakage-aware, group-disjoint CAM-LDS multi-label baseline with normalized feature ablations.
- [PR #257](https://github.com/Shrulex/chain2wire-soc/pull/257): end-to-end validation of unique event IDs and content-addressed evidence links, including after restart.

The artifact round-trip now uses dependent upload/download jobs and verifies exact content plus SHA-256. Python dependency audit, Bandit high-severity scan, dashboard dependency audit and age encryption/decryption/wrong-key tests passed.

### Latest application and runtime CI

- [PR #256 CPU/application CI #51407608988](https://github.com/Shrulex/chain2wire-soc/actions/runs/51407608988): passed.
- [PR #256 dependency audit #51407608745](https://github.com/Shrulex/chain2wire-soc/actions/runs/51407608745): passed.
- [PR #256 optional GNN model tests #51407608682](https://github.com/Shrulex/chain2wire-soc/actions/runs/51407608682): passed. This is model-path testing, not a trained-model effectiveness result.
- [PR #256 LangGraph triage tests #51407608778](https://github.com/Shrulex/chain2wire-soc/actions/runs/51407608778): passed. This verifies the optional deterministic graph path, not LLM-backed reasoning quality.
- [PR #256 live relay smoke #51407608784](https://github.com/Shrulex/chain2wire-soc/actions/runs/51407608784): passed.
- [PR #257 CPU/application CI #51408306189](https://github.com/Shrulex/chain2wire-soc/actions/runs/51408306189): passed.
- [PR #257 dependency audit #51408305797](https://github.com/Shrulex/chain2wire-soc/actions/runs/51408305797): passed.
- [PR #257 full dual-runtime Compose acceptance #51408305835](https://github.com/Shrulex/chain2wire-soc/actions/runs/51408305835): both DEMO and LIVE jobs passed.

These are successful PR-head checks immediately before merge; the final merge SHA itself has not been separately rerun through every workflow.

## End-to-end runtime acceptance

### DEMO

The latest successful run verified:

- Simulator-to-Redpanda-to-worker-to-PostgreSQL pipeline.
- Four completed scenario runs and 30-event backlog drain, persisted once.
- Abrupt consumer member loss and consumer-group rejoin without duplicate persistence.
- Broker and database outage/replay recovery.
- Five pipeline stages observed: broker, ingestion, investigator–challenger–judge, provenance and simulator.
- PostgreSQL RLS and fixed-tenant boundary checks: seven policies/tables checked, 40 privilege checks, seven explicit denials.
- Reset endpoint requires its dedicated reset token; wrong/operator token rejected.
- Dashboard returned HTTP 200.
- SOAR execution was not performed.

### LIVE

The latest successful run verified:

- 48-event backlog drained and persisted once.
- Consumer-group rebalance and abrupt member-loss recovery.
- Broker, PostgreSQL and object-store outage recovery with offsets retained.
- JWT revocation survived PostgreSQL/API restart; duplicate revocation was idempotent and audit-chain validation passed.
- Contextual incident association linked the Suricata security-telemetry event to the Zeek connection by endpoint tuple and a one-second timestamp delta inside a five-second window. The relationship is explicitly **non-causal**.
- A single incident identity remained stable after context enrichment.
- Five evidence types were present: build scenario, code alert, flow alert, security telemetry and Zeek connection.
- Every evidence row had a unique event ID, raw bucket, content-addressed object key and valid SHA-256. The telemetry and Zeek event IDs and all evidence links survived restart.
- PostgreSQL event, MinIO raw object, worker heartbeat and dashboard (HTTP 200) survived restart; the raw object hash was reverified.
- SOAR execution was not performed.

The encrypted snapshot/restore exercise is an **ephemeral in-cluster object-store test**. It does not prove off-host disaster recovery, PITR, S3 version/delete-marker history, Kafka offset recovery from an external backup, or host-loss recovery.

## Public Render verification

[Render read-only smoke #51407897794](https://github.com/Shrulex/chain2wire-soc/actions/runs/51407897794) passed **20/20 checks** against the hosted API and dashboard:

- API health, incidents, security telemetry and flow-drift routes: HTTP 200.
- Dashboard health and all seven pages: HTTP 200.
- Dashboard incident and drift proxies matched the API feeds.
- Candidate inventory without an operator token: HTTP 401.
- Hosted ingestion route: HTTP 503 (disabled).
- Four attempted API/dashboard write operations: HTTP 405.
- Health response declared read-only mode; data mode was synthetic_read_only_demo.

This verifies the hosted public surface is a read-only synthetic showcase. It is not the interactive local DEMO or LIVE data plane and must not receive real telemetry.

## Research experiments

### CAM-LDS v2 grouped multi-label baseline

Pinned, filtered attack-manifestation data; step-level samples; 5-fold GroupKFold by scenario_variant; 34 groups; 883 steps; 97 technique labels. Each fold is group-disjoint. The primary text view uses victim-host log content only; attacker-host files, Wazuh files containing ATT&CK identifiers/known technique names, oversized files and raw archive paths/IDs are excluded. Consumed files are verified against manifest SHA-256. Only aggregate metrics are retained.

| View | Micro-F1 | 95% group-bootstrap CI | Macro-F1 | 95% group-bootstrap CI |
|---|---:|---:|---:|---:|
| Text-only TF-IDF + LinearSVC | 28.75% | 26.12–31.70% | 47.80% | 43.60–50.33% |
| Structured-only (L2-normalized) | 3.66% | 3.34–3.97% | 3.81% | 3.61–3.95% |
| Combined text + structured (both normalized) | 28.21% | 25.80–31.01% | 46.17% | 42.12–48.58% |

Text-only is the strongest observed view. The combined view is close but does not show an observed gain; confidence intervals overlap. The structured-only view has high recall but very low precision. This is a negative/neutral result for this simple feature ablation, not evidence that richer provenance graphs cannot help.

The inventory audit read 1,776 victim-side files (103,925,221 bytes), excluded 2,786 attacker-host files, excluded 115 label-bearing Wazuh files and skipped 67 oversized files. 237 step documents had no remaining text. Two to seven test labels per fold were absent from that fold's training data and are recorded in the result artifact.

**Boundary:** CAM-LDS is attack-only. It cannot establish benign false-positive rate, specificity or production IDS effectiveness. The experiment evaluates attack-step technique classification only; it does not evaluate the full Chain2Wire provenance-correlation hypothesis. LinearSVC decisions use the default zero decision threshold; no validation-set threshold calibration is claimed.

### THEIA E3 / REAPr T3 allowlist baseline

Pinned THEIA mirror revision 690e8889c36429db1f62da22ec7ac06254d76e6a. The deterministic executable/path novelty diagnostic follows the official Theseus protocol: US/Eastern T3 train 11 April 2018, validation 10 April, test 12–13 April. Validation is not used for training or threshold tuning. The scoring universe contains active T3 process nodes only; contaminated nodes are excluded. Unlabelled process nodes are treated as benign only under this audited REAPr T3 protocol.

- Training active process nodes: 55,958.
- Validation active process nodes: 29,799 (49 attack-labelled).
- Test active process nodes: 77,560; one contaminated node excluded.
- Test scoring universe: 77,559 (67 attack-labelled, 77,492 unlabelled process nodes treated as benign under protocol).

| Baseline | TP | FP | FN | TN | Precision | Recall | F1 | FPR | MCC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Executable novelty | 40 | 186 | 27 | 77,306 | 17.70% | 59.70% | 27.31% | **0.24%** | 0.324 |
| Full-command novelty | 42 | 7,126 | 25 | 70,366 | 0.59% | 62.69% | 1.16% | **9.19%** | 0.054 |

The full-command view gains little recall but produces many more false alarms. This is a deterministic baseline, not a GNN or Chain2Wire graph-model result. Unlabelled events, file nodes and netflow nodes are not treated as benign.

### Research conclusion so far

Two reproducible public-data baselines now exist. They establish realistic benchmark and label-handling pipelines, but they do **not** prove the main thesis. The next scientific gate is a controlled provenance/graph model and deterministic-verification ablation against these baselines, with a documented label-leakage review and confidence intervals. The GNN optional test workflow passing does not substitute for training/evaluation.

## Deployment and production-readiness boundary

- Local interactive SOC_MODE=demo and SOC_MODE=live Compose profiles have repeatable integration evidence.
- Render Free API/dashboard are one-instance services and passed the public read-only smoke. The latest provider-reported live deploy remains the legacy app commit 0b31dd53ef9ac7b27580c9f69d64ffb0b2cbe22f; recent main changes are research, tests, verifier and documentation. No real telemetry should be sent to Render.
- No off-host restore/host-loss DR proof, multi-broker HA, independent penetration test, external identity-provider lifecycle, production ingress/TLS architecture, capacity/SLA evidence or production security approval is recorded.
- LIVE is **NO-GO for production traffic**. The current state is a controlled lab/demo implementation.

## Ordered completion gates

1. **Engineering P0 — complete:** CI artifact round-trip, dependency/security scans, deterministic crypto smoke, current-main CPU/contract CI and research preflight workflows pass.
2. **Integration P1 — complete for the controlled Compose/public-read-only scope:** DEMO/LIVE full integration, event/evidence reference validation, restart persistence, outage recovery, dashboard routes, Render read-only contract and relay smoke pass.
3. **Research P2 — baseline stage complete; thesis stage open:** CAM-LDS grouped multi-label and THEIA T3 allowlist baselines are reproducible. Still needed: provenance/graph detector training and ablations, deterministic-verification comparison, multi-agent triage comparison, drift/TTA evaluation, label-leakage review and independent benign benchmark where the protocol supports it.
4. **Submission P3 — draft artifacts added:** [final-year report](FINAL_YEAR_PROJECT_REPORT.md), [research paper draft](RESEARCH_PAPER_DRAFT.md) and [presentation outline](PRESENTATION_OUTLINE.md) are in the repository. They require supervisor/examiner review and should not be presented as a completed thesis until the P2 scientific gates are satisfied.

## Research and reference links

- CAM-LDS v2: https://zenodo.org/records/18861762 (CC BY 4.0); labels metadata upstream GPL-3.0.
- CAM-LDS paper: https://doi.org/10.1007/s10207-026-01318-x.
- THEIA E3 mirror: https://huggingface.co/datasets/alafage/darpa_tc_e3_theia (pinned revision above; CC0-1.0).
- Official THEIA/REAPr evaluation code: https://github.com/lorenzo9uerra/theseus.
- Evaluation protocol paper: https://arxiv.org/abs/2608.01454 (NDSS 2027).


## 24 December 2026 — additional research gate completed

- [PR #260](https://github.com/Shrulex/chain2wire-soc/pull/260) merged as `285d62114f0e791fbddc041e0b2c549933956da5`. It adds a strict chronological THEIA sensitivity protocol without changing the canonical baseline.
- [THEIA research workflow #51443043375](https://github.com/Shrulex/chain2wire-soc/actions/runs/51443043375), [main CI #51443043381](https://github.com/Shrulex/chain2wire-soc/actions/runs/51443043381), and [dependency audit #51443043281](https://github.com/Shrulex/chain2wire-soc/actions/runs/51443043281) all passed on the PR head. The research workflow executed both protocols against the pinned public dataset and uploaded metadata-only results (artifact ID 17708162910).
- Strict chronological executable novelty: TP61/FP104/FN6/TN77388; precision 36.97%, recall 91.04%, F1 52.59%, FPR 0.134%, MCC 0.580. Full-command novelty: TP63/FP7412/FN4/TN70080; precision 0.843%, recall 94.03%, F1 1.67%, FPR 9.565%, MCC 0.084.
- Research log, THEIA readiness document, final-year report and paper draft now record the sensitivity results and caveats. The strict protocol uses 10 April train, 11 April validation, 12–13 April test (US/Eastern), and excludes attack/contaminated training nodes from benign vocabulary construction. It is a one-slice sensitivity result with only 67 labelled test positives, no multi-seed or confidence interval, and is not a GNN/provenance result.

**Current completion boundary is unchanged:** engineering and controlled Compose acceptance are complete for their tested scope; the public Render deployment remains a synthetic read-only showcase; the central cross-layer provenance + deterministic verification hypothesis remains unproven. The next substantive research gates are a defensible graph/provenance evaluation and controlled deterministic-verification/triage ablations. THEIA's sparse process labels and lack of a general benign edge-label set do not justify forcing a supervised GNN claim. Production LIVE remains NO-GO for the reasons listed above.
