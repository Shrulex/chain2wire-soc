# Chain2Wire-SOC — Remaining Completion Tracker

**Baseline:** `5eff3c304ede293fbb9ee1dc00f9442e1ba0237a` (main, 2026-12-24)  
**Policy:** zero-purchase; open-source tooling; public datasets only; no unreviewed labels, no synthetic-to-real claims, no production certification by configuration alone.  
**Evidence rule:** a row is checked only after implementation, reproducible execution, artifact/run link, green required CI and merge commit are recorded. A design or workflow file alone is not completion.

## Research evaluations

- [ ] **R1 — Trained graph/GNN effectiveness evaluation (scoped flow-edge task; experiment passed, merge pending).** TQH-C2 v1.2.5 (CC BY 4.0; DOI `10.5281/zenodo.23905375`) admitted for a narrow benign-vs-C2 flow-edge benchmark. Three GraphSAGE seeds trained on Testbeds A/B/C with a 12-capture Testbed D holdout; chronological 20% warmup context, no target/future flow leakage; compared with validation-thresholded edge logistic baseline; 500 group-bootstrap intervals; checkpoint/prediction/report artifacts retained. Evidence: [GNN/independent-benign run #51504835457](https://github.com/Shrulex/chain2wire-soc/actions/runs/51504835457), artifact SHA-256 `2d82046156d0c915e5a3a4449246c9006467067ddd87fe860823eba93a4d6c12`, commit `0ddb655e945a0464d529c411162da7f0d20f0240`. Seed-42 held-out AP 0.9559, F1 0.9652, recall 0.9842, FPR 0.0103; seed 43/44 results and baseline are documented in `docs/research/TQH_C2_GRAPHSAGE_RESULTS_2026-12-24.md`. **Critical negative transfer:** frozen GNN FPR was 78.90% on the independent CESNET-QUIC22 known-service benign cohort (80,013 flows; day-bootstrap 95% 77.59–79.90%), versus 8.01% for the edge logistic baseline. This completes the bounded experiment, not enterprise/generalized SOC effectiveness or the central provenance thesis. TQH Testbed D shares Merlin C2 family with training Testbed B; test is cross-profile, not adversary-family independent.
- [ ] **R2 — Deterministic verification ablation.** Implement paired, replayable runs with provenance-only, verification-only, both, and neither; derive verification labels from actual verifier execution and syscall/evidence results; hold inputs and split fixed; report group-bootstrap intervals and failure cases. Do not substitute oracle fixture flags. Current status: **OPEN**.
- [ ] **R3 — Real-data Investigate–Challenge–Judge triage comparison.** Build a label-audited public incident/alert evaluation set with case-level ground truth; compare text-only, rules/cross-layer-only, and ICJ using identical inputs, fixed prompt/policy versions, no test-time tuning, blinded adjudication if available, abstention/human-review rate and group-bootstrap uncertainty. Current status: **OPEN — suitable adjudicated dataset required**.
- [ ] **R4 — Independent benign benchmark and TTA evaluation.** Partial evidence: TQH-C2 held-out gated-TTA run #51504835384 (artifact SHA-256 `7c6b02d74cd58bf384af7a50204bc65047775ceefa13f48076b936d995710ae1`) showed no material adaptation lift: frozen and pseudo-label-gated threshold metrics were identical (recall 0.0229, FPR 0.0134); pseudo-label adaptation accepted 3 attack updates. Independent CESNET-QUIC22 known-service benign evaluation in #51504835457 exposed frozen GNN FPR 78.90%, but did not run TTA on CESNET. Still OPEN: independent-benign TTA with disjoint adaptation/evaluation windows, multiple seeds, attack recall/poisoning evidence and temporal delay. Do not use the CESNET app labels as analyst feedback.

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
| TQH-C2 three-seed GraphSAGE + independent CESNET benign test | [Run #51504835457](https://github.com/Shrulex/chain2wire-soc/actions/runs/51504835457), artifact SHA-256 `2d82046156d0c915e5a3a4449246c9006467067ddd87fe860823eba93a4d6c12` | PR #268 pending merge | Scoped flow-edge GNN experiment complete; poor external benign transfer documented |
| DEMO/LIVE Compose acceptance | [Run #51408305835](https://github.com/Shrulex/chain2wire-soc/actions/runs/51408305835) | Previously merged | Passed; lab integration, not production HA |
| Render read-only public smoke | [Run #51407897794](https://github.com/Shrulex/chain2wire-soc/actions/runs/51407897794) | Previously deployed | Passed; synthetic read-only showcase |

**Important:** this tracker intentionally does not mark any remaining row complete based solely on prior synthetic results or existing trainer code.