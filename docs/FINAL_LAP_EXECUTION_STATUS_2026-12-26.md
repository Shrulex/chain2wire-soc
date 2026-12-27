# Final-lap execution status — 27 December 2026

**Repository:** `Shrulex/chain2wire-soc`  
**Assessment:** P0 engineering PRs #317 and #319 reviewed and merged; research and production completion remain open.  
**Latest published release:** v1.0.0-rc.3. No rc.4 release/tag exists.  
**Current canonical report:** [FINAL_PROJECT_STATUS_AND_VERDICT.md](FINAL_PROJECT_STATUS_AND_VERDICT.md).

## Current executive verdict

PR #317's IOC byte/line audit and PR #319's authenticated PostgreSQL TTA quarantine are merged. Exact PR-head validation passed 11/11 and 13/13 checks respectively. PR #319 PostgreSQL 17.6 passed 25/25; DEMO/LIVE dual-runtime passed with 9,600 LIVE writes, zero drops/failures/retries, a worker restart during the burst and successful backlog drain. These are PR-head CI results; the post-merge main matrix must pass on the final documentation-reconciled SHA before a new research/lab release.

The central research hypothesis remains unproven. R1 lacks direct graph-versus-tabular effectiveness evidence and dataset admission; R2 lacks independent execution groups and blinded human labels. R3 remains a negative result. R4's TTA quarantine is a safety-control capability, not a detection-lift result. Production LIVE remains no-go pending external infrastructure, independent security review and operator sign-off.

## 27 December acceptance update

- **PR #317 — MERGED** at `05590df2785a498aa847b7c8070e1468a6dd115d`. Raw-byte audit confirms 2,841 text IOC line references in range; 78 Parquet references explicitly unsupported for line offsets; four blank text references; 2,152 of 2,837 non-empty text lines contain the literal IOC value and 685 do not. The latter are diagnostic only. All 82,094 step-event source-file paths map to archive members, but row-to-raw-line linkage remains open. Dataset remains NOT_ADMITTED.
- **PR #319 — MERGED** at `b0170de2c77e9ad01d979889a9cde88c0c12e913`. Exact-head PostgreSQL 17.6 passed 25/25. Exact-head dual-runtime passed DEMO and LIVE; 9,600 writes, zero dropped iterations, failed requests or retries; worker restart during burst; backlog drain ~0.0075s; p95/p99 22.24/76.65ms. Single-host CI only.
- **Open PRs:** zero immediately after these merges. Do not equate this with research or production completion.
- **Post-merge main:** required workflows were still running when this status was authored. Verify the final main SHA before tagging.

## Historical PR snapshot — 26 December (superseded)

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

**Status: v1 and latest public v4 archive integrity verified; corrected v4 IOC and event-step audit passed; no Chain2Wire graph-versus-tabular result yet.**

### v1 — integrity verified, not selected as final corpus
- [Zenodo v1 record 18481572](https://zenodo.org/records/18481572); archive `SynthChain.zip`, 48,701,282 bytes.
- Publisher MD5 matched: `9a5c32306d6ef596d4d08511ed79fcf8`; SHA-256 `da6e6acaf0ef41f03ed7f5312660474ada35774de6dc1fb9d5a6624989c5c9e2`.
- 1,918 ZIP entries; 1,641 files; 546,561,043 uncompressed bytes. [Audit artifact #17919376241](https://github.com/Shrulex/chain2wire-soc/actions/runs/51966175690/artifacts/17919376241).
- v1 had 82,094 publisher event-step rows, but only SC1, SC2 and SC4; no independently adjudicated benign/negative cohort. `scenario_ttps_full.csv` is scenario-to-technique mapping; `total_scenarios.csv` is derived source/mode evaluation output, not independent ground truth. It is not a defensible seven-scenario supervised benchmark.

### Latest public release — v4 archive and appendix integrity verified
- Zenodo latest-version link from record 22133645 resolves to [record 23884315](https://doi.org/10.5281/zenodo.23884315), in the same concept DOI family.
- Archive `SynthChain-CCS26-AE.zip`, 37,510,303 bytes; publisher MD5 matched `7a88fc85a1996327776d67aca8a46679`; SHA-256 `b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893`.
- Two-page Artifact Appendix, 429,660 bytes; publisher MD5 matched `c6b045aab571c815c7dd63fe8fb0b2f6`; SHA-256 `c902ee217740b22fe269880f4a82540b52da8e3a4383777905eadcaa85daf526`.
- ZIP inventory: 200 entries; 457,970,837 uncompressed bytes. [Integrity artifact #17919197527](https://github.com/Shrulex/chain2wire-soc/actions/runs/51967225678/artifacts/17919197527).
- Appendix describes public v4 as seven scenarios, ~0.59M runtime events, 11 telemetry source types and 2,919 manually verified IOC annotations across 22 log files. It explicitly scopes the artifact to observability and chain reconstruction, not conventional classifier training.
- Corrected audit independently verified IOC metadata: 7 scenarios, 22/22 files with IOC labels, 3,223 raw line references deduplicated within files to 2,919 unique file-line records. Per-scenario unique positive records: SC1 656, SC2 78, SC3 289, SC4 51, SC5 833, SC6 377, SC7 635. See [corrected audit artifact #17920256139](https://github.com/Shrulex/chain2wire-soc/actions/runs/51968088673/artifacts/17920256139).
- Event-step exports are a distinct subset of 82,094 rows, only SC1 (8), SC2 (5,186) and SC4 (76,900). The 2,919 IOC-positive records do not label all other telemetry as benign.
- Archive contains `iocs/ioc_ground_truth.json`, `ana/case_evidence`, publisher label/reconstruction code and `artifact/CLAIMS.md`, `DATA.md`, `SECURITY.md`. No archive member was executed.

The first v4 annotation-summary attempt had an archive-root prefix mismatch (`SynthChain/` vs `SynthChain-CCS26-AE/`); its zero case-evidence count was invalid. The corrected streaming audit passed and captured the publisher's documentation and label/reconstruction source for review without executing it. It confirms positive IOC labels across all seven scenarios, but event-step excerpts only in SC1/SC2/SC4. The publisher's candidate-window “benign” label is based on scenario attack intervals, and the candidate reduction README explicitly says it is a volume proxy, not detector accuracy. The `benign_fp_eval.py` helper assumes a caller-supplied pure-benign DataFrame; it does not establish that cohort. The publisher event graph uses time-adjacency, entity, flow-ID and IP-pair edges; this is runtime telemetry correlation, not explicit PR/build/container provenance.

### R1 experiment boundary
The v4 archive may support a bounded multi-source observability/chain-reconstruction experiment. It does not automatically validate the full PR/build/container provenance thesis. Before choosing it:
1. Audit `ioc_ground_truth.json` structure, per-scenario coverage, source-log references and IOC-to-event label mapping.
2. Inspect `artifact/CLAIMS.md`, `DATA.md`, `SECURITY.md`, root `LICENSE`, `ana/labeling/rules.py`, `tagger.py`, `ana/analysis/benign_fp_eval.py`, `event_graph.py` and `chain_builder.py`.
3. The publisher's `benign_fp_eval.py` only computes false positives on a caller-supplied DataFrame assumed to be pure benign. The 74-to-21 candidate-window reduction is explicitly a candidate-volume proxy, not detector accuracy: `candidate_reduction.py` labels windows attack/benign by whether timestamps fall inside scenario attack intervals. Its joins can fall back to host, user or time-only context. Unknown events must remain unknown.
4. Verify explicit source/build/process/network/file relationships. The publisher's event graph uses time-adjacency, entity, flow-ID and IP-pair edges; these are a multi-source telemetry correlation baseline, not explicit PR/build/container provenance. Timestamps and endpoint similarity alone remain contextual, not causal.
5. Freeze scenario-group splits and compare graph and tabular representations on identical evidence. With seven scenarios, report per-scenario outcomes and descriptive uncertainty; do not claim broad enterprise generalization.
6. Do not use publisher-derived `total_scenarios.csv` or `paper_claims.json` as independent ground truth.

**No R1 effectiveness claim, FPR/specificity estimate or PR/build/container provenance lift has been produced.** A bounded, leakage-safe runtime-telemetry graph-vs-tabular protocol is drafted in [R1 SynthChain v4 ablation protocol](research/R1_SYNTHCHAIN_V4_BOUNDED_ABLATION_PROTOCOL.md); it does not replace the full thesis. See [v1 audit](research/SYNTHCHAIN_V1_LABEL_AUDIT_2026-12-26.md) and [v4 archive audit](research/SYNTHCHAIN_V4_ARCHIVE_AUDIT_2026-12-26.md).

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

The original PR #299 was closed unmerged after review found that a caller-supplied `drift_detected=true` flag was not persisted evidence. PR #307 was also superseded. The corrected implementation is now in PR [#308](https://github.com/Shrulex/chain2wire-soc/pull/308), rebased onto current main. It requires both a persisted LIVE `flow_alert` and a separate persisted same-scenario `flow_drift_observation` with detected features and distribution-only safety flags; the client cannot assert drift with a boolean. The drift event is persisted as non-alert context and does not create an incident. The candidate stores both event references with foreign keys. PR #308 is open; its exact-head PostgreSQL, core CI, clean-clone, security and dual-runtime checks are pending. Distinct JWT subjects still do not prove distinct humans without an IdP identity guarantee, and database triggers are not WORM/off-site audit custody.

Keep TTA opt-in and `tta_adapted=false`. Do not connect `/v1/tta/transform` to scoring until a real checkpoint, exact feature order/normalization contract, scorer compatibility, controlled efficacy evaluation and independent attack-family benchmark are established. No TTA detection-lift claim is made.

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

## Current follow-up — 26 December 2026

- **Merged:** PRs [#301](https://github.com/Shrulex/chain2wire-soc/pull/301) (public/read-only Chromium dashboard E2E), [#302](https://github.com/Shrulex/chain2wire-soc/pull/302) (R2 intake validator), [#303](https://github.com/Shrulex/chain2wire-soc/pull/303) (dataset screening) and [#305](https://github.com/Shrulex/chain2wire-soc/pull/305) (request/Zeek context edge tests). Authenticated LIVE browser acceptance remains separate.
- **PR #315 — SynthChain audit:** exact head `ebae6876361b6fa123bad2a7d96afbee7af042a9`. Core CI, clean-clone, dependency/security, related-record metadata and acquisition/audit checks passed. Dual-runtime remains pending. Latest v4 source-file lineage artifact: [#17925966550](https://github.com/Shrulex/chain2wire-soc/actions/runs/51983749614/artifacts/17925966550).
- **PR #310 — MERGED** at `22a4811507d528a99c31dc17cc3091fafcf47f8c`. Exact-head dual-runtime run #51980033127 passed DEMO and LIVE: 9,599 accepted writes; 0 dropped iterations; 0 failed requests; worker restarted during burst; 9,599/9,599 persisted once; 0 quarantined; 0.0104s backlog drain; p95 28.10ms/p99 208.92ms. Single-host CI evidence only; no production SLO claim.
- **PR #316 — LIVE TTA:** exact head `acb933a9b16b314ec2e006b567417e250edc8658`. It adds a dedicated Ingestor/Admin drift-write scope and Analyst/Admin staging role split. Exact-head PostgreSQL 17.6 passed 20/20; core CI, dependency/security and verifier passed; clean-clone, OIDC and dual-runtime are in progress. Do not merge until all exact-head gates pass.
- PRs #299, #304, #306, #307 and #308 were closed unmerged as superseded. No code from those branches is in main.
- Zeek/context tests on main cover NAT without an explicit mapping, clock skew, reversed direction as non-causal context and duplicate-row ambiguity.
- The worker fault-injection harness covers PostgreSQL and MinIO dependency outages, Redpanda broker outage/restart, offset retention and replay after recovery; worker restart/burst, consumer-group rebalance and abrupt member loss are in the dual-runtime gate. Same-stack S3 delete-marker restore is not off-host DR.
- SynthChain v4 has 2,919 unique positive IOC file-line records from 3,223 raw references across 22/22 files. Step-event exports are 82,094 rows in SC1/SC2/SC4 only. All 82,094 source-file references map uniquely to archive members; no source-line IDs are present, so direct step-row-to-IOC mapping remains unproven. Unmatched events remain unknown.
- R1 protocol: [bounded SynthChain v4 ablation protocol](research/R1_SYNTHCHAIN_V4_BOUNDED_ABLATION_PROTOCOL.md). It defines scenario-group splits and positive-only metrics, not a completed experiment or a full PR/build/container provenance result.

**Final decision:** do not mark the project 100% complete, publish a production-certified release or claim the central research hypothesis is proven. The engineering/lab release remains gated on PR #310 merged; green exact-head PR #316 dual-runtime and clean-clone validation. Research completion still requires R1 effectiveness evidence and R2 independent execution groups/adjudication. Production certification remains no-go until external operational gates are supplied.