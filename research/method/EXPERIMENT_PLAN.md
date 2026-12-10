# Proposed experiment plan and baseline matrix

**Status:** Stage 1 synthetic correlation stress and the Stage 1B build/container conflict-aware comparison are executable and have successful branch-scoped runs. Stages 2–5 remain protocol drafts. External-data experiments remain blocked until dataset and runtime rights are approved.

## Experimental stages

### Stage 0 — Engineering acceptance (current deliverable)

- Confirm the same 8 fixed M8 cases pass through the actual API, saved decisions, incident detail, and SARIF export.
- Verify the hosted demo mode seeds 7 synthetic incidents from 8 scenarios and rejects all writes with HTTP 405.
- Verify the dashboard is read-only; its Next.js server-side route handlers proxy to the API's Render-generated external HTTPS URL. The browser calls only same-origin dashboard endpoints; this is required because Free web services cannot receive private-network requests.
- Test actual live Render health and user-facing interactions after the deployment plan is approved.
- Keep a separate evidence log for GitHub Actions CI, Docker/Foundry runtime workflows, and hosted application checks; they prove different things.

### Stage 1 — Correlation benchmark (synthetic oracle fixtures)

Compare the executable protocol in [CORRELATION_STRESS_PROTOCOL.md](CORRELATION_STRESS_PROTOCOL.md):
1. current explicit identifier/evidence-reference matching (the production host/network comparator's any-one-key OR semantics);
2. research-only build/container conflict-aware matching, which rejects contradictory strong IDs and otherwise requires a common build/container ID or non-conflicting exact evidence reference;
3. exact tuple-only host/network matching;
4. exact tuple plus configurable timestamp window (default 30 seconds; a synthetic parameter, not a reproduction of CrossHound's dataset-specific thresholds);
5. scenario-only grouping and timestamp-only grouping as negative controls, never permitted as production causal rules.

The runner at `eval/run_correlation_stress.py` now generates 20 oracle-labelled conditions per group (ten linked and ten unrelated), including NAT rewrite, clock skew, delayed telemetry, true partial/missing fields, missing lineage, unavailable tuple metadata, build-only/container-only lineage, endpoint reuse, reused identifiers, and conflicting strong IDs/evidence references. The default run generates 2,000 pairs across 100 synthetic groups and stores the exact pair set as JSONL with SHA-256, aggregate metrics, pair predictions and per-condition confusion matrices. The scoped workflow `.github/workflows/research-correlation-stress.yml` validates the runner on this branch.

The v0.2.0 run passed 17 tests. On this deliberately balanced synthetic matrix, the conflict-aware variant recorded TP=900, FP=0, FN=100, TN=1,000 (precision 1.000, recall 0.900, F1 0.947); all remaining misses were the no-lineage positive condition. The current OR comparator recorded TP=900, FP=400, FN=100, TN=600. These are synthetic mechanism measurements only, not operational performance estimates. A common build/container ID is not automatically trustworthy: production proposal gates include producer authenticity, identifier scope, lifecycle/reuse, build fan-out and conflict semantics. Missing lineage must remain unresolved / human review; do not add scenario/time causal edges to recover recall.

### Stage 2 — SOC policy ablation (synthetic oracle fixtures)

Compare:
1. score-threshold only;
2. code+flow score aggregation without verifier;
3. Investigator-only;
4. Investigator+Challenger;
5. full deterministic Investigator→Challenger→Judge with linked verifier gate.

Include PASS_EXPLOIT, NO_EXPLOIT, HARNESS_ERROR, TIMEOUT, INCONCLUSIVE, orphaned verifier, contradictory outcomes, positive-byte sinkhole proof and zero-byte connect-only controls. Report decision accuracy, false escalation, false dismissal, human-review rate, evidence completeness, unsupported-claim rate, and triage latency.

### Stage 3 — Code/package detector benchmark (after admission)

- Start with one ecosystem and one pre-registered task. Do not mix npm and PyPI labels until semantics are audited.
- Group exact/near duplicates, package versions, source repositories and shared code lineage before splitting.
- Prefer chronological release or first-seen holdout plus a package-family disjoint split where data support it.
- Compare static rules/AST/CFG, static heterogeneous graph model, a dynamic-only/syscall baseline, and static+dynamic evidence fusion.
- Evaluate source and execution exclusions; do not discard non-executable samples without reporting coverage and sensitivity analysis.
- No untrusted code runs in the current M4 container; a real-sample experiment requires a separately reviewed isolation boundary.

### Stage 4 — Encrypted-flow / drift benchmark (after admission)

- Use only traffic with a clear data-use licence and independently reviewed labels.
- Keep entire sessions/captures/hosts separated across splits.
- Keep chronological test periods later than training and validation periods.
- Compare statistical baseline, frozen classifier, flow-interaction graph model, KSWIN-only monitor, and optional gated TTA.
- Report application/protocol classification separately from maliciousness detection.
- Do not score CESNET-QUIC22 APP labels or unsupervised drift as attack ground truth.
- Report payload bytes retained as zero and feature version / privacy fields.

### Stage 5 — Solidity/DeFi benchmark (after admission)

- Pick one primary vulnerability family (reentrancy is the preferred pilot) and define the unit: contract, function, or exploit scenario.
- Require source hashes, SPDX/source origin, compiler/version metadata, label adjudication and vulnerability proof.
- Group exact clones, opcode-equivalent families, patched/unpatched forks, and compiler variants.
- Compare static analysis/rules, heterogeneous graph model, Foundry invariant result, and combined verifier-gated disposition.
- Preserve tool-voted or filename-derived labels as weak labels; do not call them ground truth.

## Core ablation table

| ID | Variant | Component removed/changed | Purpose |
|---|---|---|---|
| B0 | majority/simple rules | no learned detector | floor baseline |
| B1 | code-only | no flow, no verifier | static-only performance |
| B2 | flow-only | no code provenance, no verifier | network-only performance |
| B3 | cross-layer score fusion | verifier gate removed | contribution of verifier |
| B4 | text-only single-agent | deterministic evidence graph/gate absent | text-only baseline |
| B5 | text-only Investigator/Challenger/Judge | deterministic verifier requirement absent | dialectical text baseline |
| B6 | full evidence-gated SOC | explicit provenance + deterministic result | proposed method |
| B7 | KSWIN/drift-only observation | no attack labels/verification | tests only distribution-shift signal |
| B8 | frozen vs gated TTA | adaptation removed/added | safe adaptation utility after benign feedback |

B4/B5 are evaluation baselines; do not weaken the production decision policy to use them.

## Statistics and reporting

- Pre-register primary metric per stage. Avoid cherry-picking accuracy on imbalanced data; prioritise PR-AUC, recall at controlled FPR, and group-disjoint confidence intervals.
- Bootstrap at package-family / contract-source / capture-session group level, never at overlapping windows or clone rows.
- Select thresholds on validation only and freeze before test.
- Include confusion counts, class prevalence, exclusions, failed/harness-error samples, calibration status, and uncertainty intervals.
- Use paired tests or repeated seeds only where independent groups and sample sizes support them; do not claim significance from a handful of synthetic fixtures.
- Report ablations, null/negative findings, all data exclusions, and all changes from the protocol.

## Resource profile

No paid compute, external LLM API, cloud database, GPU endpoint or local Docker Desktop is a project requirement. Use GitHub Actions for CPU contracts and short synthetic experiments. Use free notebook sessions only when available and record runtime/quotas; do not rely on them for continuous hosting. Keep any real-data collection bounded and rights-cleared.
