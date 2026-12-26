# Final-lap execution status — 26 December 2026

**Repository:** `Shrulex/chain2wire-soc`  
**Assessment scope:** implementation, CI, research evidence, dataset admission and external production acceptance.  
**Status:** engineering work substantially advanced; research and production completion remain open.

## Executive verdict

Chain2Wire-SOC is a substantial dual-runtime SOC research/lab platform with durable evidence handling, provenance-oriented correlation, authenticated LIVE controls, a browser-tested read-only dashboard and extensive CI. It is **not** research-complete for its central hypothesis and is **not** production-certified.

Do not convert implementation evidence into claims of research efficacy. The central hypothesis remains unproven because R1 and R2 lack the required independent comparative evidence. R3 remains a negative result. R4's quarantine controls improve update safety, not measured detection performance.

## Repository change disposition

| PR | Change | Disposition at assessment |
|---|---|---|
| #299 | PostgreSQL-backed LIVE TTA quarantine, JWT/RBAC, append-only audit, distinct-subject stage/approve separation | Open; exact-head core/clean-clone/PostgreSQL 18/18/OIDC/security/verifier/DEMO+LIVE dual-runtime checks passed; security COMMENT submitted; independent human security approval still required |
| #301 | Chromium browser E2E for production-built public read-only dashboard | Merged; 4/4 browser tests and exact-head DEMO/LIVE dual-runtime Compose passed |
| #302 | R2 reviewer-intake metadata validator | Merged; CI/clean-clone/security checks passed; does not authenticate reviewers or admit a corpus |
| #303 | SynthChain admission gate documentation | Merged; candidate explicitly not admitted |
| #305 | P0 telemetry boundary and Zeek context edge-case tests | Merged; exact-head CI: 949 passed, 21 skipped, 1 warning; clean-clone and all security audits passed |
| #304 | Bounded SynthChain v1 acquisition, archive inventory and dataset-manifest update | Open; archive acquisition succeeded on earlier exact head; updated schema-summary and integration workflows are running |

No PR is merged merely because it is green when the change requires independent security or research review.

## Engineering acceptance

### Implemented and validated
- DEMO/LIVE separation exercised in dual-runtime Compose CI.
- LIVE JWT/OIDC, role and tenant controls, PostgreSQL persistence and TTA candidate quarantine.
- TTA staging and approval now require different authenticated operator identities. Approval fails closed if the immutable staging audit identity is missing.
- PostgreSQL 17.6 TTA integration on PR #299 current head: 18/18 tests passed.
- PR #301 public dashboard Chromium E2E: 4/4 passed against production Next.js and isolated read-only FastAPI.
- Request-body middleware already covers declared Content-Length, chunked streams, route-specific limits, malformed/duplicate/extreme Content-Length and exact-boundary acceptance.
- PR #305 adds truncated JSON (422/no publish), oversized LIVE telemetry (413), NAT mismatch (no association), reversed endpoint tuple (bidirectional non-causal context only), source-time skew outside the window (no association), and duplicate Zeek rows (ambiguous/no target).
- Worker restart, durable persistence, backup/restore, tenant isolation and write-drain scenarios are exercised in dual-runtime Compose workflows.

### Still requiring acceptance
- PR #299's exact-head dual-runtime Compose must finish successfully, followed by an independent security review before merge.
- PR #304's current-head core, clean-clone and dual-runtime workflows must finish.
- Authenticated LIVE browser acceptance remains distinct from the public read-only browser test.
- Independent penetration testing and production operator sign-off remain external.

## R1 — cross-layer provenance

**Status: dataset integrity verified; full supervised comparison not currently defensible.**

SynthChain v1 was acquired and audited on exact script commit `6f6250bb3a2f997e1a7c329f7c91ed1967e15084`:
- [Zenodo v1 record 18481572](https://zenodo.org/records/18481572)
- Archive `SynthChain.zip`, 48,701,282 bytes.
- Publisher MD5 matched: `9a5c32306d6ef596d4d08511ed79fcf8`.
- SHA-256: `da6e6acaf0ef41f03ed7f5312660474ada35774de6dc1fb9d5a6624989c5c9e2`.
- 1,918 ZIP entries; 1,641 files; 277 directories; 546,561,043 uncompressed bytes.
- Successful acquisition/audit [run #51966175690](https://github.com/Shrulex/chain2wire-soc/actions/runs/51966175690); machine-readable artifact [#17919376241](https://github.com/Shrulex/chain2wire-soc/actions/runs/51966175690/artifacts/17919376241).

The deeper annotation audit found:
- `scenario_ttps_full.csv`: 504 scenario-to-ATT&CK-technique mappings; not event-level benign/malicious labels.
- `total_scenarios.csv`: 43 derived source/mode evaluation rows; not 43 independent execution groups and not independent ground truth.
- `case_evidence/*_step_events/*.csv`: 82,094 publisher-provided event-step rows, but only for SC1, SC2 and SC4. SC1 has 8 rows; SC2 has 5,186; SC4 has 76,900. SC4 alone contributes 76,876 OUTBOUND_CONN rows (74,257 Suricata and 2,619 Zeek).
- The inspected event-step exports contain positive step labels; a defensible independently adjudicated benign/negative cohort was not established.
- The case timelines are incomplete relative to expected chains. Missing annotated steps must not be interpreted as proof those steps did not occur.
- Source-file paths, timestamps, process IDs and endpoint tuples are candidate join evidence, not automatically causal provenance.

Therefore a seven-scenario supervised graph-versus-tabular experiment, FPR/specificity estimate, event-random split or row-level bootstrap would be invalid. A three-scenario exploratory reconstruction/coverage analysis may be feasible after source-file resolution and label-lineage review, but it cannot establish independent generalization. See [SynthChain v1 label audit](research/SYNTHCHAIN_V1_LABEL_AUDIT_2026-12-26.md).

A separate related later record exists: [Zenodo 22133645, v3](https://zenodo.org/records/22133645), with a 37.5 MB `SynthChain-CCS26-AE.zip`. It was not acquired or substituted for v1. Its exact version, annotation schema and relationship to v1 must be audited before the R1 corpus is frozen.

The v1 record declares CC BY 4.0, but per-file package/source rights and sanitization remain unresolved. The archive contains source trees and metadata; no member was executed, and raw archive/payload material must not be redistributed before rights and safety review.

## R2 — deterministic verifier

**Status: open; independent ground truth missing.**

PR #302 provides a fail-closed intake validator for protocol hash, duplicate groups, reviewer separation metadata, blinding, source references and explicit unknown labels. It does not authenticate reviewer identity or verify label truth.

Existing verifier evidence is based on too few execution groups and labels that share runtime evidence with the verifier. The required next step is genuinely distinct vulnerable and benign execution groups plus independent, blinded human adjudication. Do not generate synthetic labels and call them independent.

Until those human-reviewed groups exist, no independent verifier accuracy or causal detection improvement claim is allowed.

## R3 — ICJ triage

**Status: final negative effectiveness result for the current benchmark; no autonomous triage claim.**

The exact-main v1.0.0-rc.3 evaluation is [workflow #51773580129](https://github.com/Shrulex/chain2wire-soc/actions/runs/51773580129), commit `417b6b5f10d4bb021d9d71371b87e001aa024672`. It evaluates 166 selected single-tag Bastet findings across 42 repository groups using four-fold repository-disjoint evaluation.

| Method | Accuracy | Macro-F1 | Group-bootstrap 95% CI | Coverage | Human review |
|---|---:|---:|---:|---:|---:|
| TF-IDF + LinearSVC | 0.3133 | 0.2815 | 0.2291–0.3393 | 100% | 0% |
| Text-only local LLM | 0.1627 | 0.0895 | 0.0484–0.1300 | 98.19% | 1.81% |
| ICJ with calibrated order-stability gate | 0.0000 | 0.0000 | 0.0000–0.0000 | 0% | 100% |

The ICJ gate accepted 0/166 labels because every validation fold failed the predeclared Wilson lower-bound selective-precision threshold of 0.70. It routed all 166 to human review. Raw forward-order Judge output selected Access Control on 162/166 findings; reverse-order macro-F1 was 0.1147, still below TF-IDF. This is correct fail-closed behavior, not successful autonomous classification or a validated reduction in SOC analyst workload.

Bastet is a DeFi vulnerability-finding taxonomy, not an SOC incident/alert disposition corpus. The public CSV exposes incomplete annotations relative to the paper-reported count, and row-level reviewer identity/status is not available. Preserve the negative result. Any new ICJ policy must be developed on a separate validation corpus and evaluated on an untouched corpus; do not tune on the same 166 rows.

## R4 — TTA efficacy

**Status: no detection lift; durable quarantine controls improved, but adaptation remains disconnected from the scorer.**

The exact-main v1.0.0-rc.3 TQH-C2 evaluation [#51773580236](https://github.com/Shrulex/chain2wire-soc/actions/runs/51773580236) covered 11,528 Testbed-D flows. Frozen and quarantined-without-review adaptation both produced recall 2.2912%, FPR 1.3384%, precision 26.01% and F1 0.0421. Median/p95 causal offline alert delay was 234.93/955.57 seconds; this is not production delivery latency. Confidence-only self-training admitted 8 malicious updates across three seeds and 100/9,820 malicious attempts in forced-drift replay. Durable quarantine committed zero unreviewed candidates; over-capacity attempts were rejected and rollback left zero pending/committed candidates.

PR #299 adds a PostgreSQL-backed LIVE quarantine control plane with JWT/RBAC, persisted source-event checks, model-version concurrency control, append-only audit at the runtime-role boundary and different authenticated JWT subjects for staging and approval. Its PostgreSQL integration suite passes 18/18 on the current PR head. A COMMENT security review is recorded as [review #6515328144](https://github.com/Shrulex/chain2wire-soc/pull/299#pullrequestreview-6515328144); it is not an approval. Distinct JWT subjects do not prove distinct humans without an IdP identity guarantee, and database triggers are not WORM/off-site audit custody.

Keep TTA opt-in and `tta_adapted=false`. Do not connect `/v1/tta/transform` to scoring until a real checkpoint, exact feature order/normalization contract, scorer compatibility, controlled efficacy evaluation and independent attack-family benchmark are established. PR #299's exact-head dual-runtime Compose passed both DEMO and LIVE, including sustained mixed load, worker restart during burst, threshold validation and acknowledged-write drain. The PR remains open pending independent human security approval; the COMMENT review is not approval.

## Production infrastructure

The two Render services remain a Free-plan, single-instance Singapore public read-only showcase. They are not a production LIVE SOC deployment. The PostgreSQL service in CI is temporary.

External blockers:
- Independently administered off-site backup and offline key custody.
- Separate-host restore and multi-host failover exercise.
- External identity provider, DNS, certificate and secret provisioning.
- Independent penetration test, remediation and retest.
- Authenticated LIVE browser acceptance.
- Monitoring/SLO and incident-response acceptance.
- Named operator sign-off.

No paid infrastructure or billing change is part of this work. These gates cannot be closed by repository code alone.

## Final acceptance criteria

### Engineering-complete research/lab release
- All P0 boundaries and runtime integration checks pass.
- PRs reviewed and merged under the required security/research review rules.
- Dataset manifests and experiment artifacts are reproducible.
- Final report and presentation match the exact release commit and outputs.

### Research-complete contribution
- R1 direct provenance-graph versus tabular ablation with defensible group splits.
- R2 independent execution groups and human-adjudicated labels.
- R3 final negative conclusion or independently validated triage policy.
- R4 measured efficacy result or explicit negative conclusion.
- Full metrics, uncertainty, exclusions, leakage controls and limitations.

### Production-certified LIVE service
- Independent backup/key custody and restore.
- Separate-host and multi-host failover.
- External identity/DNS/certificates.
- Independent penetration test.
- Authenticated LIVE browser acceptance and operator sign-off.

**Final decision:** do not mark the whole project 100% complete, do not publish a production-certified release and do not claim the central research hypothesis is proven. A clearly labelled research/lab release can be completed independently of production certification once its engineering and evidence gates pass.
