# Research Methodology

**Status:** Protocol draft; experiments not yet run.

## 1. Central hypothesis

Cross-layer provenance correlation plus deterministic security verification improves detection of multi-stage supply-chain/DeFi attacks and reduces false-positive SOC decisions compared with isolated detectors and text-only multi-agent triage.

## 2. Supporting hypotheses

- **H1 — Correlation:** linking code alerts to runtime flow alerts through scenario/PR/build/container provenance improves multi-stage detection and/or reduces false positives relative to isolated detectors.
- **H2 — Verification gate:** requiring deterministic package/contract verification before final SOC disposition reduces unsupported escalations and false dismissals compared with text-only single-agent and multi-agent baselines.
- **H3 — Drift handling:** contrastive traffic representation plus carefully controlled online adaptation improves performance retention under chronological traffic shift compared with a frozen model.

These hypotheses are not assumed true; negative or null results must be reported.

## 3. Experimental units and splits

- Package/repository/contract identity for static analysis.
- Host/session/scenario for traffic and cross-layer analysis.
- Chronological traffic holdouts and unseen scenario/family tests.
- Group related versions, forks, and packet windows to avoid leakage.
- Keep a final test set untouched for final reporting.

## 4. Required baselines

- Majority-class and simple heuristic baselines.
- Isolated code-only detector.
- Isolated flow-only detector.
- Cross-layer correlation without deterministic verification.
- Text-only single-agent triage.
- Text-only Investigator/Challenger/Judge triage.
- Verification-gated dialectical triage.
- Frozen traffic model versus drift monitor/TTA variant.

## 5. Three preregistered ablations

### A1 — Isolated versus cross-layer provenance
Compare code-only, flow-only, and correlated evidence. Report PR-AUC, macro-F1, recall, precision, FPR at a declared recall, cross-layer link precision/recall, and scenario-level miss rate.

### A2 — Text-only versus verification-gated triage
Compare single-agent, text-only multi-agent, and deterministic-verification-gated workflow. Report false-positive reduction, decision accuracy, unsupported-claim rate, evidence completeness, human-review rate, and time-to-triage. Count harness failures separately.

### A3 — Frozen versus drift-aware traffic model
Compare statistical baseline, frozen supervised model, contrastive representation, and contrastive + KS-triggered adaptation. Evaluate chronological holdouts and controlled jitter/padding. Report macro-F1, PR-AUC, per-class metrics, F1 retention, adaptation frequency, and latency.

## 6. Metrics and reporting

Report class prevalence and confusion matrix alongside PR-AUC, macro-F1, precision, recall, FPR/FNR, and time-to-triage. FPR@95% recall must specify how the threshold is selected and handle cases where 95% recall is unattainable. Use confidence intervals or repeated runs where appropriate.

## 7. Reproducibility record

Each run must record:
- experiment ID and hypothesis;
- Git commit SHA;
- dataset manifest version and file hashes;
- split-manifest hash;
- model and tokenizer identifiers/revisions;
- configuration and hyperparameter hash;
- seed and deterministic settings;
- hardware/runtime/software versions;
- raw predictions, labels, and logs;
- metrics and confidence intervals;
- failures, exclusions, and deviations from protocol.

## 8. Reporting rules

No target from the project charter is a measured result. Never fabricate performance, sample counts, latency, or significance. Report all attempted experiments, including failed runs and negative results. Any protocol change after seeing test results must be documented as exploratory and cannot silently replace the preregistered result.

## 8. M5 provenance and triage evaluation plan — not executed

Evaluate the SOC decision layer with known synthetic ground-truth links and labels before claiming operational accuracy:

1. **Correlation ablation:** compare explicit PR/commit/build/container/evidence matching against scenario-only grouping. Measure edge precision/recall and false causal links. Scenario-only grouping is a comparison baseline, not an allowed production correlation rule.
2. **Dialectical triage ablation:** compare Investigator-only, Investigator+Challenger, and the full Investigator→Challenger→Judge policy. Measure final disposition accuracy, false escalation, false dismissal, NEEDS_HUMAN rate, evidence completeness, and triage latency.
3. **Verification gate ablation:** compare decisions with and without deterministic verifier evidence. Include PASS_EXPLOIT, NO_EXPLOIT, HARNESS_ERROR, TIMEOUT, and INCONCLUSIVE, including contradictory outcomes.
4. **Orchestration ablation:** compare direct deterministic node execution with optional LangGraph execution using identical inputs and functions. This tests orchestration parity, not an AI model improvement.

The configured confidence constants are uncalibrated policy weights. They must not be scored as probability calibration until calibration data and an explicit calibration protocol are available. No result is claimed until the experiment registry contains the dataset/fixture version, ground-truth labels, repository SHA, configuration, raw decisions, and metrics.

## 9. M6 synthetic ablation protocol — fixture validation only

The first M6 experiments use a fixed, repository-owned JSON fixture with explicit scenario-level oracle labels and a SHA-256 digest. The scenarios include linked positive exploit fixtures, linked benign fixtures, unrelated code/flow pairs, missing verification, orphan verdicts, high-score/NO_EXPLOIT disagreement and contradictory verifier evidence.

1. **Provenance link ablation:** measure precision/recall/F1 and false links for explicit PR/commit/build/container/evidence matching versus scenario-only grouping. Report an isolated detector score-OR comparator on only rows with binary attack labels.
2. **Dialectical triage ablation:** compare score-only thresholding, cross-layer score thresholding without verification, and the full M5 Investigator/Challenger/Judge policy. Report accuracy, false escalations, false dismissals, human-review rate and confusion matrix.
3. **Gated TTA mechanism test:** apply a controlled synthetic benign shift and a separate synthetic attack burst. Compare frozen normalization with GatedFeatureAdapter after trusted benign feedback. Report benign FPR, attack recall, accepted updates and rejected untrusted samples. The drift flag is injected in this mechanism test, so it is not a KSWIN detection-delay experiment.

The fixtures validate implementation branches and metric calculation only. A high score on these deterministic cases is not evidence of generalization or real-world false-positive reduction. Later public/controlled dataset experiments must follow the existing license, label-audit, group-split and chronological holdout rules.

