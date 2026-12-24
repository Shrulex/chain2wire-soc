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