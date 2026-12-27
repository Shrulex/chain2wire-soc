# R4 — Causal TTA replay, drift seeds and poisoning stress results

**Exact-current-main reproduction:** [#51644718016](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718016), commit `197128b2e9f9bff670a29caa44ae54d32d87f34d`.  
**Artifact:** `tqh-c2-held-out-tta-results`, artifact ID `17792770305`, ZIP SHA-256 `74d907020553c0a69f81a0c58f0ffa6d0ac7554f1fc6ca13f4789026aebc207f`.  
The older #51637779767 run is a predecessor snapshot; use the exact-current-main run above for release evidence.

## Dataset and evaluation scope

- Chronological held-out TQH-C2 Testbed D replay.
- 11,528 evaluated flows; 12 attack captures.
- Frozen logistic classifier, train/validation split and operating threshold are held fixed.
- KSWIN randomness is varied across seeds 42, 43 and 44. The classifier is deterministic and is not retrained per seed.
- The testbed D capture family shares the Merlin C2 family with training Testbed B; this is not an independent attack-family benchmark.

## Frozen versus pseudo-label-gated TTA

All three KSWIN seeds produced identical frozen and pseudo-label-gated classifier metrics at the selected operating threshold:

| Metric | Frozen | Pseudo-label gated |
|---|---:|---:|
| Recall | 2.291% | 2.291% |
| FPR | 1.338% | 1.338% |
| Precision | 26.01% | 26.01% |
| F1 | 0.0421 | 0.0421 |

Group-bootstrap 95% intervals for the frozen/pseudo classifier were FPR 1.159–1.487% and recall 0–2.870%. The unchanged results mean the tested adaptation did not improve the detector on this held-out replay.

## Causal classifier-alert delay

Predictions are generated in timestamp order. Labels are consulted only after replay to identify the first labelled C2 flow in each capture; they are not supplied to the classifier or pseudo-label update path.

- 12/12 attack captures had at least one post-onset classifier alert.
- 0/12 had a classifier alert before the labelled attack onset.
- Median first post-onset classifier-alert delay: **234.93 seconds**.
- 95th percentile delay: **955.57 seconds**.

This is causal offline replay latency from labelled onset to an emitted classifier decision. It is not end-to-end production alert delivery latency.

## Poisoning and replay stress

The ordinary self-score pseudo-label gate accepted malicious samples in every KSWIN seed:

| KSWIN seed | Accepted pseudo-updates | Accepted malicious updates |
|---:|---:|---:|
| 42 | 23 | 3 |
| 43 | 25 | 4 |
| 44 | 14 | 1 |
| **Total** | **62** | **8** |

The bounded forced-drift replay used 1,964 held-out malicious feature rows repeated five times (9,820 attack update attempts). The confidence-only self-label gate accepted 100 updates (1.018%) before reaching its 100-update cap; the gate requiring trusted-benign confirmation accepted zero attack updates. This is a controlled stress test using the existing held-out capture, not an independently sampled attacker campaign.

## R4 interpretation

**Completed:** causal classifier-alert delay metric; multi-seed KSWIN replay with frozen-versus-adapted FPR/recall; forced-drift attack replay stress; explicit comparison against a trusted-feedback gate.

**Negative result:** TTA did not improve FPR or attack recall in this experiment. Pseudo-label self-training admitted 8 malicious updates across the three seeds, and the forced replay admitted 100 attack updates before its cap. Do not claim safe online adaptation or improved detection.

**Still open:** independent attack-family benchmark, independent analyst-confirmed benign feedback, online rollback/recovery under adversarial label corruption, and end-to-end production alert delivery latency.


## Durable quarantine implementation added in the current follow-up

The current follow-up adds `SQLitePseudoLabelQuarantine` and `QuarantinedFeatureAdapter`. Candidate feature vectors are persisted transactionally in SQLite with source-event ID, confidence, status, reviewer identity and an append-only audit table. The database uses WAL/FULL synchronous mode and restrictive file permissions. Candidate staging never changes the adapter. The wrapper applies an update only after an upstream caller supplies an authorized reviewer identity and explicit benign confirmation; committed updates are rehydrated after process restart. Authorized rollback restores the adapter baseline, marks committed entries rolled back and rejects all pending candidates. Tests cover persistence across reopen, unauthorized approval/rollback, malicious rejection, idempotency, pending-capacity bounds, rehydration and rollback.

The R4 experiment now compares the unsafe confidence-only self-training control against the persistent quarantine path. The offline experiment intentionally supplies no human reviewer to the production path: all candidates remain pending and the adapter remains frozen. The ground-truth oracle branch is explicitly an upper bound only. The experiment's adversarial replay stresses the quarantine capacity and authorized rollback.

**Remaining boundary:** the SQLite ledger and controller are implemented and tested, but the application must still wire a real authenticated reviewer/JWT/role/tenant authorization adapter to `review_candidate` in the deployed adaptation service. This is not inferred from a boolean supplied by an arbitrary request; deployment must enforce the trust boundary.


## Exact PR-candidate experiment integration

The follow-up integrates the durable ledger into the TQH-C2 stream replay. It now reports four arms: frozen detector; retrospective dataset-oracle upper bound; deliberately unsafe confidence-only self-training; and the durable quarantine path with no reviewer. The offline quarantine arm stages candidates into SQLite and applies none because no authenticated reviewer exists in the experiment. The adversarial replay uses 5 rounds of held-out attack feature rows, exercises the 256-pending capacity bound, and runs authorized rollback that rejects pending candidates and restores the adapter baseline. The full TTA workflow is [#51653701776](https://github.com/Shrulex/chain2wire-soc/actions/runs/51653701776) on code commit `67a170782ec165eb87880efb03181f560ed4a169`; inspect the final artifact before replacing the previous numerical results. The persistent store/controller is unit-tested across process reopen and rollback. A production JWT/role/tenant authentication adapter is still not wired into a live API endpoint.


## PR #296 durable quarantine follow-up — controlled adversarial replay

**Candidate run:** [#51657365672](https://github.com/Shrulex/chain2wire-soc/actions/runs/51657365672), code head `f3b91c1951ee2ff070b9d46f16c5316b90d08a7a`.  
**Artifact:** `tqh-c2-held-out-tta-results`, artifact ID `17796692705`, ZIP SHA-256 `856e2edf1ecb7426116e52156d66a7f18080cc39b440a9b9d9e279e91acac6f1`. PR-candidate evidence; an exact post-merge-main rerun remains required.

The follow-up adds a durable SQLite quarantine ledger with bounded pending capacity, restart rehydration, explicit reviewer approval, audit events and authorized rollback. On the 11,528-row TQH-C2 holdout, all three KSWIN seeds (42/43/44) retained the same frozen/quarantine-without-review detector metrics: attack recall **2.2912%**, benign FPR **1.3384%**, precision **26.01%**, F1 **0.0421**. No quarantined candidate was committed without an authenticated reviewer. The classifier did not gain detection lift.

The forced-drift adversarial replay repeated 1,964 attack rows over five rounds (9,820 attempted malicious updates). Confidence-only self-training accepted **100/9,820 (1.018%)** malicious updates. The durable quarantine staged 256 candidates, rejected 5,184 additional attempts at its bounded queue limit, committed **zero** candidates before or after rollback, and an authorized rollback left zero pending/committed updates. Trusted-feedback accepted zero malicious updates. Median/p95 causal classifier alert delay remained **234.93/955.57 seconds**; this is offline timestamp-order alert latency, not production delivery latency.

The durable controller and rollback mechanics are tested, but the running LIVE adaptation service still lacks an endpoint adapter that verifies reviewer JWT, role and tenant claims and binds those claims to a durable reviewer decision. The candidate does not prove production reviewer identity, external key custody or cross-host recovery. R4 remains a negative detection-effectiveness result with improved fail-closed quarantine mechanics, not a successful TTA result.


## v1.0.0-rc.3 exact-main result superseding earlier snapshots

**Workflow:** [#51773580236](https://github.com/Shrulex/chain2wire-soc/actions/runs/51773580236), exact main SHA `417b6b5f10d4bb021d9d71371b87e001aa024672`. On 11,528 TQH-C2 Testbed-D flows, frozen and quarantined-without-review TTA both produced recall **2.2912%**, FPR **1.3384%**, precision **26.01%**, F1 **0.0421**; grouped 95% intervals were recall **0–2.870%** and FPR **1.159–1.487%**. Median/p95 causal alert delay was **234.93/955.57 seconds**. Confidence-only self-training accepted 8 malicious updates across three seeds and 100/9,820 forced-drift attack attempts. Durable SQLite quarantine committed zero unreviewed candidates, rejected 5,184 over-capacity attempts and rollback left zero pending/committed candidates. This improves fail-closed mechanics, not detection; a deployed authenticated reviewer JWT/role/tenant adapter remains open.


## 26 December 2026 — PostgreSQL LIVE quarantine PR #299 (implementation status only)

[PR #299](https://github.com/Shrulex/chain2wire-soc/pull/299) adds a PostgreSQL-backed LIVE quarantine API on an unmerged candidate branch. The exact current PR head has passed core CI, clean-clone, Keycloak OIDC, security scans and the PostgreSQL 17.6 integration suite (18/18 tests). The tests include same-subject stage/approve rejection, transaction rollback, audit-chain verification, idempotency, concurrency, stale model version and authorized rollback.

The API stages only an existing persisted LIVE `flow_alert` whose anomaly score matches the submitted score. Candidates remain quarantined until authenticated review. The review transaction updates candidate status, model state and audit entry atomically. The staging and approving JWT `sub` values must differ. This establishes distinct authenticated-subject separation; it does not by itself prove two distinct humans unless the configured external IdP guarantees one subject per person.

A COMMENT security review (#6515328144) records remaining boundaries: the database trigger is runtime-role append-only, not tamper-proof/WORM against a database owner; the LIVE-only tenant key is not proof of multi-tenant adaptation isolation; and `LIVE_TTA_INITIAL_MEAN` is an operator-provided initialization vector, not a trained checkpoint/feature contract. The transform endpoint must remain disconnected from the detector.

**Research conclusion unchanged:** these are governance and poisoning-safety controls. They do not change the frozen-vs-adapted metrics above and do not establish detection lift. Keep `tta_adapted=false`. PR #299 is still open pending exact-head dual-runtime completion and independent security/operator review.



## Current LIVE control-plane implementation status — 26 December 2026

The earlier statement that a production JWT/role/tenant adapter was not wired into a LIVE API endpoint describes the prior SQLite/offline checkpoint. The follow-up implementation is now proposed in [PR #313](https://github.com/Shrulex/chain2wire-soc/pull/313), not yet merged. It adds PostgreSQL-backed candidate/model/audit tables, JWT/RBAC and revocation checks, tenant pinning, a dedicated Ingestor/Admin `drift:write` scope, Analyst/Admin staging, distinct reviewer subjects, model-version compare-and-swap, transactional audit and rollback. Candidate staging requires a persisted LIVE `flow_alert` and a separate persisted same-scenario `flow_drift_observation`; the event-type migration explicitly permits that record as non-alert context. Predecessor PR #311 passed PostgreSQL 17.6 (19 tests), core CI, clean-clone, security/OIDC and verifier checks but was superseded after role-separation review. PR #312 exact-head PostgreSQL, core CI, security and dual-runtime validation are pending.

This closes an implementation gap in the control plane only if PR #312's exact-head checks pass and it is merged. It does not create a trained scorer checkpoint, feature-order/normalization contract or inference-time scorer integration. The experiment still shows no detection lift; keep `tta_adapted=false` and TTA disabled until a separate efficacy protocol is completed.


## 27 December 2026 — PR #319 LIVE control-plane correction

The earlier SQLite/offline and PR #313 paragraphs above record historical checkpoints. PR #319 is now merged and supersedes the statement that a JWT/role/tenant adapter was absent from the LIVE API. The merged PostgreSQL path validates non-revoked JWT identity and role/scope, pins operations to the LIVE tenant, requires persisted flow-alert plus same-scenario drift evidence, compares the exact ordered feature snapshot, separates authenticated stager and reviewer subjects, requires review rationale, and performs candidate/model/audit changes transactionally with rollback and model-version checks. Exact PR-head PostgreSQL 17.6 integration passed 25/25 tests and the PR-head suite passed 13/13 checks.

This closes the code-level LIVE TTA control-plane adapter item. It does **not** close R4 detection efficacy: the held-out TQH-C2 result remains recall 2.2912%, FPR 1.3384%, precision 26.01%, F1 0.0421 for both frozen and quarantined-without-review paths. No detection lift is established. No trained checkpoint and approved training/inference normalization contract is available; keep TTA opt-in, tta_adapted=false, and disconnected from scoring. Distinct authenticated subjects do not prove distinct humans without an IdP identity-governance guarantee.
