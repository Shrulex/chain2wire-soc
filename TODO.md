# Chain2Wire-SOC — Remaining Completion Tracker

**Baseline:** `5eff3c304ede293fbb9ee1dc00f9442e1ba0237a` (main, 2026-12-24)  
**Policy:** zero-purchase; open-source tooling; public datasets only; no unreviewed labels, no synthetic-to-real claims, no production certification by configuration alone.  
**Evidence rule:** a row is checked only after implementation, reproducible execution, artifact/run link, green required CI and merge commit are recorded. A design or workflow file alone is not completion.

## Research evaluations

- [ ] **R1 — Trained graph/GNN effectiveness evaluation.** Existing R-GCN/GATv2 model, graph-level trainer, group-isolated loader and benchmark evaluator are implemented. No dataset currently satisfies the manifest's license and independent-label admission gates. Next: complete a public source/label admission audit; if no eligible dataset exists, record a scientifically defensible no-go rather than weakening the gate. Then create a frozen group/temporal split, train at least three seeds, compare non-graph baselines, evaluate held-out test once, bootstrap by leakage group, retain checkpoint/predictions/metrics and hashes. Completion evidence: dataset manifest, source/data hashes, split manifest, CI run and artifacts. Current status: **OPEN — data admission gate**. Audit: [R1 GNN admission gate](docs/research/R1_GNN_EFFECTIVENESS_ADMISSION_GATE_2026-12-24.md); existing trainer/model/evaluator implementation reviewed; DIVE, SmartBugs, THEIA and CAM-LDS rejected for this task as currently evidenced.
- [ ] **R2 — Deterministic verification ablation.** Implement paired, replayable runs with provenance-only, verification-only, both, and neither; derive verification labels from actual verifier execution and syscall/evidence results; hold inputs and split fixed; report group-bootstrap intervals and failure cases. Do not substitute oracle fixture flags. Current status: **OPEN**.
- [ ] **R3 — Real-data Investigate–Challenge–Judge triage comparison.** Build a label-audited public incident/alert evaluation set with case-level ground truth; compare text-only, rules/cross-layer-only, and ICJ using identical inputs, fixed prompt/policy versions, no test-time tuning, blinded adjudication if available, abstention/human-review rate and group-bootstrap uncertainty. Current status: **OPEN — suitable adjudicated dataset required**.
- [ ] **R4 — Independent benign benchmark and TTA evaluation.** Admit an independently sourced benign dataset with explicit observation scope and label provenance; combine with separately labelled attacks without converting unknowns to benign; freeze chronological/session-disjoint splits; evaluate frozen vs gated TTA, FPR, recall, delay, calibration and update poisoning/replay attacks across multiple seeds. Current status: **OPEN — independent benign ground truth required**.

## Production LIVE readiness (self-hosted / zero-purchase scope)

- [ ] **P1 — Off-host disaster recovery.** Add encrypted backup/export, integrity manifest, restore scripts, documented RPO/RTO and destructive failure tests. Exercise against a genuinely separate free host/storage target if one is available; local second directory/container is not off-host evidence. Current status: **OPEN**.
- [ ] **P2 — Multi-broker HA.** Add a multi-broker Redpanda/Kafka configuration, replication factor/min ISR and explicit placement constraints; automate broker loss, leader election, partition availability, backlog recovery and data-integrity tests. Validate the actual supported resource envelope. Current status: **OPEN**.
- [ ] **P3 — External identity lifecycle/RBAC.** Integrate a self-hostable OIDC provider (e.g. Keycloak) as an optional deployment profile; test issuer/audience/signature/expiry, JWKS rotation, disabled/deleted users, tenant isolation, role changes, revocation and fail-closed behavior. No embedded default credentials. Current status: **OPEN**.
- [ ] **P4 — Security audit and load benchmarks.** Add reproducible SAST, dependency/SBOM/vulnerability, secret/config/IaC checks and adversarial integration tests; load-test ingest/API/consumer/dashboard with fixed workload, resource limits, latency/error/backlog reporting and raw artifacts. External penetration certification and real multi-host capacity remain separate human/infra gates. Current status: **OPEN**.

## Closure and release gates

- [ ] **C1 — End-to-end regression.** Run all unit, integration, failure, security, data, model and dashboard tests on merged main; zero failures; explicitly list skips and their reasons.
- [ ] **C2 — Documentation and artifact ledger.** Update final status, operator/deployment/restore manuals, research log, dataset manifest, final-year report and presentation with exact commit/run/artifact hashes.
- [ ] **C3 — Final review.** Verify all checkboxes above against reproducible evidence; no open PRs; no claims beyond evidence. Production LIVE can only be marked GO if all external infrastructure and security gates are independently evidenced.

## Evidence ledger

| Item | Evidence / run | Merge commit | Result |
|---|---|---|---|
| M6 v2 synthetic runner and tests | [CI #51494750919](https://github.com/Shrulex/chain2wire-soc/actions/runs/51494750919) | `f3efbc820f1a38b8dc90a0345a736e6b06bcfb11` | Passed; synthetic mechanism evidence only |
| Python/Bandit and dashboard dependency audit | [Audit #51494750995](https://github.com/Shrulex/chain2wire-soc/actions/runs/51494750995) | `f3efbc820f1a38b8dc90a0345a736e6b06bcfb11` | Passed |
| Final validation addendum | [PR #262](https://github.com/Shrulex/chain2wire-soc/pull/262) | `5eff3c304ede293fbb9ee1dc00f9442e1ba0237a` | Merged |
| CAM-LDS public-data attack-technique benchmark | [Run #51407608744](https://github.com/Shrulex/chain2wire-soc/actions/runs/51407608744) | Previously merged | Completed within attack-only scope |
| THEIA strict chronological novelty baseline | [Run #51443043375](https://github.com/Shrulex/chain2wire-soc/actions/runs/51443043375) | PR #260 merge | Completed within 67-positive process-novelty scope |
| DEMO/LIVE Compose acceptance | [Run #51408305835](https://github.com/Shrulex/chain2wire-soc/actions/runs/51408305835) | Previously merged | Passed; lab integration, not production HA |
| Render read-only public smoke | [Run #51407897794](https://github.com/Shrulex/chain2wire-soc/actions/runs/51407897794) | Previously deployed | Passed; synthetic read-only showcase |

**Important:** this tracker intentionally does not mark any remaining row complete based solely on prior synthetic results or existing trainer code.
---

# Autonomous completion checklist (updated 24 December 2026)

This section is the active source of truth for the remaining completion work. Every checked item must have an exact merged commit and a reproducible workflow/artifact link. A successful code-only CI run is not a substitute for the dataset or integration evidence.

## Research evaluations

- [ ] **R1 — Trained graph/GNN effectiveness evaluation**
  - [x] Public TQH-C2 data preflight, pinned dataset/label protocol and chronological split.
  - [x] Implemented edge-only logistic baseline and flow-interaction GraphSAGE with three seeds.
  - [x] Reworked graph construction to use only the first 20% chronological capture warmup as node features/message-passing context; later 80% flows are prediction targets.
  - [ ] Merge the causal GraphSAGE evaluation PR after full CI and inspect all seed-level artifacts.
  - [ ] Complete the independent CESNET-QUIC22 benign-only false-positive evaluation using frozen TQH validation thresholds.
  - Evidence so far: [TQH-C2 preflight #51502605048](https://github.com/Shrulex/chain2wire-soc/actions/runs/51502605048); earlier transductive full-capture result is exploratory only and is superseded by the causal warmup protocol. Current branch/PR: [#268](https://github.com/Shrulex/chain2wire-soc/pull/268).

- [ ] **R2 — Deterministic verification research ablation**
  - [ ] Implement a reproducible experiment comparing isolated detector scores, cross-layer provenance, and cross-layer provenance plus deterministic verification.
  - [ ] Use genuine forge-test outcomes and strace evidence, with explicit failure/timeout/unknown states; do not substitute fixture oracle labels.
  - [ ] Report precision/recall/FPR, confidence intervals, multi-seed robustness and verifier failure modes.
  - [ ] Keep synthetic fixtures as mechanism tests only; they are not public-data detection results.
  - Status: not yet implemented as a defensible real-data ablation.

- [ ] **R3 — Real-data Investigate–Challenge–Judge triage comparison**
  - [x] Bastet dataset preflight completed; annotation CSV downloaded independently of the large source archive.
  - [x] Dataset license recorded as CC BY-NC 4.0; source code license inventory retained separately and explicitly incomplete at per-file SPDX level.
  - [x] Implemented group-disjoint text-only and ICJ comparisons with a pinned local open-weight instruction model.
  - [ ] Resolve model output/abstention quality and rerun the Qwen2.5-pinned evaluation; compare coverage as well as selective accuracy.
  - [ ] Inspect label mapping and all prediction artifacts before making any lift claim.
  - Evidence: [Bastet preflight #51502252553](https://github.com/Shrulex/chain2wire-soc/actions/runs/51502252553), [initial triage run #51502252518](https://github.com/Shrulex/chain2wire-soc/actions/runs/51502252518). The initial SmolLM2 run abstained on all cases and is not a positive result. Current branch/PR: [#269](https://github.com/Shrulex/chain2wire-soc/pull/269).

- [ ] **R4 — Independent benign benchmark and TTA**
  - [x] TQH-C2 chronological held-out evaluation and gated TTA mechanism tests exist.
  - [x] CESNET-QUIC22 dataset license checked against Zenodo record (CC BY 4.0); the known-service cohort is treated as benign-only, with background/unknown classes excluded.
  - [ ] Complete the independent CESNET benign FPR run with frozen TQH thresholds and day-cluster uncertainty intervals.
  - [ ] Complete an independent chronological drift/TTA experiment; do not call injected synthetic drift signals real drift evidence.
  - Evidence: TQH-C2 workflow [#51502605048](https://github.com/Shrulex/chain2wire-soc/actions/runs/51502605048); CESNET implementation is being added to [PR #268](https://github.com/Shrulex/chain2wire-soc/pull/268).

## Self-hosted / zero-purchase production-readiness work

- [ ] **P1 — Off-host disaster recovery**
  - [x] Age-encrypted PostgreSQL backup and transactional restore scripts already exist.
  - [ ] Pass the new cross-runner workflow: backup on one GitHub-hosted runner, transfer encrypted artifact through remote artifact storage, restore on a separate runner, compare deterministic row count/data fingerprint.
  - [ ] Add object-store backup/restore evidence and document retention, key custody, RPO/RTO and host-loss boundaries.
  - [ ] Do not claim independent account/region/host-loss DR from a same-provider CI artifact alone.
  - Current PR: [#272](https://github.com/Shrulex/chain2wire-soc/pull/272); workflow: [off-host backup/restore](https://github.com/Shrulex/chain2wire-soc/actions/workflows/offhost-backup-restore.yml).

- [ ] **P2 — Multi-broker HA and failover**
  - [ ] Pass real three-broker Redpanda acceptance: RF=3, all replicas in sync, one-broker loss continues acknowledged writes, two-broker loss fails closed without Raft majority, restart catches up and all acknowledged records are readable.
  - [ ] Merge the tested Compose lab and failover evidence.
  - [ ] Keep multi-host/multi-AZ failover explicitly unproven; the CI cluster is a single-host lab.
  - Current PR: [#273](https://github.com/Shrulex/chain2wire-soc/pull/273); workflow: [three-broker failover](https://github.com/Shrulex/chain2wire-soc/actions/workflows/redpanda-ha-failover.yml).

- [ ] **P3 — External identity lifecycle and RBAC**
  - [ ] Pass Keycloak OIDC issuance, issuer/audience/JWKS validation, tenant isolation, role change, user disable/delete, token revocation, admin-only revocation and JWKS rotation.
  - [ ] Merge only after the full dual-runtime integration and security audit pass.
  - [ ] Treat self-hosted Keycloak integration as an external-IdP reference implementation, not proof of a production enterprise IdP lifecycle.
  - Current PR: [#270](https://github.com/Shrulex/chain2wire-soc/pull/270).

- [ ] **P4 — Automated security review and load testing**
  - [ ] Pass k6 authenticated LIVE ingest/read load test with reproducible p50/p95/p99, error-rate, throughput and resource evidence.
  - [ ] Extend automated security gates beyond existing pip-audit, Bandit and dashboard dependency audit with OSS SAST, secret scanning, container/IaC scanning and actionable severity policy.
  - [ ] Merge only after load-test artifacts and all security checks are green.
  - Current PR: [#271](https://github.com/Shrulex/chain2wire-soc/pull/271); additional security gate implementation remains open.

## Required final gates

- [ ] Every PR merged only after all required workflows pass; no open PRs.
- [ ] Re-run main CI and dependency/security audits on the final merged SHA.
- [ ] Update final validation, research paper, project report, presentation, operator runbooks and README from exact final artifacts.
- [ ] Reconcile every row here with exact merged commit, workflow run and artifact links.
- [ ] Keep academic/lab demonstration and production LIVE readiness as separate verdicts.

## Manual/external actions that cannot be fabricated

These are not blockers to completing code, configuration and CI evidence, but a final report must isolate them:
- A genuinely independent off-host backup destination and recovery identity under separate administrative control (or a second physical host) cannot be provisioned without an operator-owned endpoint/credentials.
- Multi-host/multi-AZ broker and database failure testing requires additional independently administered hosts/network domains.
- An independent third-party penetration test and formal production SLO/load sign-off require an external assessor and an operator-defined production target.
- Any production deployment of the reference Keycloak integration requires the operator's actual identity provider, domain, TLS and lifecycle policy.



Checklist publication PR: [#274](https://github.com/Shrulex/chain2wire-soc/pull/274).
