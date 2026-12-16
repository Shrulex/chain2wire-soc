# Chain2Wire-SOC — engineering and research status

**Status date:** 16 December 2026  
**Application main baseline:** 4d1d2c1b1f2cdfe242e0393f6ac9e9c1d3ed0eae  
**Scope:** implementation, verification, research evidence, operations and release boundaries.

## Executive status

Chain2Wire-SOC is now a substantial, merged, controlled-lab research platform. One typed SOC processing engine supports isolated interactive DEMO and LIVE runtime profiles. The principal runtime implementation and selected database isolation/recovery paths have passed disposable integration checks.

It is **not yet a production SOC service or an empirically validated detector**. The central research hypotheses remain unconfirmed because no balanced, independently label-audited public dataset has passed admission and no Chain2Wire public-data benchmark has been run. This distinction is essential: software tests can establish that named contracts and integrations work for tested inputs; they do not establish detection accuracy or generalisation.

## Merged engineering milestones

| Area | Current implementation | Verification evidence | Evidence ceiling |
|---|---|---|---|
| Shared SOC engine | Shared schemas, provenance correlation, deterministic Investigator–Challenger–Judge policy, mode-specific API and worker adapters | PR #146 merged; exact-head CPU suite 652 passed, 11 skipped, 1 warning; eight configured workflows passed | Tested contracts and integrations, not real incident triage quality |
| Interactive DEMO | Inert scenario simulator, broker-backed ingestion, worker processing, status/timeline and epoch-fenced DEMO-only reset | PR #146 Compose integration; PR #158 verifies dedicated reset token, tenant RLS, privilege boundaries and cross-tenant denial | Disposable local lab target, not the public Render showcase |
| Worker offset safety | Both LIVE and shared DEMO/SOC workers fail-stop if a failed Kafka offset cannot be rewound. PR #172 verifies MinIO stop/restart replay; PR #195 verifies Redpanda stop/restart in both modes; PR #197 tests idempotent LIVE replay after fake ambiguous commit ack; PR #200 graceful second-member join/leave; PR #203 ungraceful member SIGKILL; PR #205 two-burst paused-worker backlog drain | PR #170/#172/#192, #195/#197/#200, #203 and #205 exact-head CPU/dependency checks passed; #195/#200/#203/#205 DEMO/LIVE Compose passed | Repeated rebalance churn, arbitrary partition revocation, real broker crash in ack window, multi-broker failover and sustained production load remain untested; Kafka remains at-least-once |
| LIVE ingestion | Separate API and worker, JWT/RBAC boundary, Kafka mTLS/ACL, normalisation, PostgreSQL and S3-compatible evidence path | PR #146 dual-runtime Compose integration and later main-branch integration checks | Controlled synthetic telemetry only; no customer or production traffic |
| PostgreSQL security | Restricted runtime roles, fixed-tenant RLS, forced policies and separated DEMO/LIVE grants | PR #155 and #158 runtime acceptance, including attempts to spoof tenant context and denied operations | Not a replacement for external security assessment or review of deployment-specific identities |
| Database recovery | LIVE scratch restore and orderly dependency-restart persistence | PR #155 Compose acceptance | No independent off-host backup, PITR or region-loss recovery |
| Object evidence recovery | Restricted LIVE application identity restores synthetic content after delete marker; PR #191 adds bounded age-encrypted snapshot/additive restore for currently visible LIVE raw/evidence prefixes | PR #159/#191 Compose; real age crypto, wrong-key denial, delete-marker simulation and post-restore SHA-256 verification | Same ephemeral object store; no version-history export, hidden-key resurrection, independent media/off-host copy, WORM or PITR |
| Dashboard and cases | DEMO lab view, LIVE case workflow, server-side secret proxies and access controls | CPU tests, dashboard build and Compose HTTP smoke | Independent browser walkthrough and usability study not recorded |
| Deterministic verifier | Fixed repository-owned Docker/strace and Foundry fixtures; distinct exploit, no-exploit, harness-error, timeout and inconclusive semantics | Named M4 fixture workflows | Not arbitrary third-party code, real malware or VM-grade isolation |
| Supply-chain context | SBOM and positive-only OpenSSF/Datadog enrichment, CISA KEV, Sigstore/in-toto provenance preparation and bounded static candidate routes | Feed compatibility, admission and relay workflows | Context and candidates are not verified labels or standalone vulnerability verdicts |

## Exact validation references

- PR #146: [merged dual-runtime implementation](https://github.com/Shrulex/chain2wire-soc/pull/146). Exact implementation head: 788a24dd3ddf51cb0131a98bf85db877ec972b4d. [CPU CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100249), [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100222), [relay smoke](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100219), [post-merge dual-runtime smoke](https://github.com/Shrulex/chain2wire-soc/actions/runs/49124257318).
- PR #155: [PostgreSQL tenant RLS and LIVE database recovery](https://github.com/Shrulex/chain2wire-soc/pull/155). [Compose integration evidence](https://github.com/Shrulex/chain2wire-soc/actions/runs/49147385150).
- PR #158: [DEMO tenant RLS and reset acceptance](https://github.com/Shrulex/chain2wire-soc/pull/158). [Post-merge dual-runtime Compose check](https://github.com/Shrulex/chain2wire-soc/actions/runs/49160152051).
- PR #159: [restricted-role LIVE S3 backup and restore](https://github.com/Shrulex/chain2wire-soc/pull/159). Exact PR head: 0c6ed89a3377086426df865c220de87a2506de01. [CPU CI: 690 passed, 11 skipped, 1 warning](https://github.com/Shrulex/chain2wire-soc/actions/runs/49160897783), [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49160897707), [dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49160897709), [post-merge main Compose run](https://github.com/Shrulex/chain2wire-soc/actions/runs/49161175556).

These links identify specific runs and tested commits. They are not blanket proof of every service topology, adversarial condition or deployment configuration.

## Research question and hypotheses

**Primary question:** Does explicit, auditable cross-source provenance correlation combined with independently measured deterministic verification improve multi-stage SOC investigation and disposition compared with isolated detectors, endpoint/time-window correlation and text-only alert triage?

| Hypothesis | Required experiment | Current status |
|---|---|---|
| H1: exact identity/evidence links reduce false joins relative to endpoint/time matching | Independent source-to-event ground truth; edge precision/recall, false-link rate, orphan rate and coverage under clock skew, NAT, missing IDs, reuse and delayed telemetry | **Unconfirmed**; mechanism fixtures only |
| H2: verifier-gated Investigator–Challenger–Judge decisions reduce unsupported escalations and false dismissals | Independently labelled incident bundles; text-only, score-only and rule baselines; false escalation/dismissal, abstention, review rate and evidence completeness | **Unconfirmed**; small synthetic policy fixture only |
| H3: static and runtime package evidence adds value over either alone | Rights-cleared package-version corpus, family/time disjoint splits, audited labels and separately approved execution isolation | **Unconfirmed**; positive-only threat-intelligence context and fixed fixtures only |
| H4: flow-interaction structure adds value beyond single-flow features | Labelled capture/session/host groups, temporal holdout and clearly defined attack/benign semantics | **Unconfirmed**; parser and synthetic drift evidence only |
| H5: static/learned contract candidates plus deterministic verification improve contract disposition | Source rights, independent labels/exploit scenarios, clone/proxy grouping and fair baselines | **Unconfirmed**; fixtures and weak-label candidate screens only |

### Synthetic mechanism evidence

M6 records small, hand-authored synthetic ablations. They test whether explicit provenance references avoid some deliberately injected false links and whether evidence-gated policy abstains or escalates as designed. These results are useful as regression evidence only. The fixtures are too small and artificial to support statistical, field-performance or superiority claims.

## Dataset and model status

No balanced, independently label-audited public dataset is admitted for Chain2Wire performance evaluation. No public dataset model/checkpoint is claimed as trained, and no real-world Chain2Wire precision, recall, FPR or F1 is claimed.

- **OpenSSF and Datadog:** positive-only software/package threat-intelligence context for SBOM review; absence is not benign ground truth.
- **DIVE:** 22,330-row feature/label ID joins and a conservative opcode-feature family/time split were audited on ephemeral runners. Its eight labels are tool-voted and post-processed; there is no separate verified-safe class. A tabular model could measure agreement with this weak label process, not true vulnerability detection. Source-level rights and lineage limitations remain.
- **SmartBugs Curated:** 143/143 contracts imported for parser/weak vulnerable-line localization; all source files lacked SPDX identifiers and remain rights-unreviewed. Unannotated code is not verified safe.
- **OpTC:** strongest candidate for a bounded cross-layer feasibility study, but exact files, checksums, errata and event-to-ground-truth joins must be audited. The full release is not suitable for a laptop download.
- **LANL Unified Host-and-Network:** useful for parser and identity-join coverage only; it is unlabelled and not a benign detection benchmark.
- **ASE 2026 NPM, MalwareBench and Mendeley NPM V2:** not admitted pending reconciliation of source rights, release/label counts, package lineage and negative-label semantics.
- **CESNET-QUIC22:** can support flow parsing or distribution-drift studies, not malicious-flow detection without a separate justified attack-label source.

Do not create a synthetic cross-layer benchmark by attaching unrelated package, traffic and contract corpora. Keep evaluation tracks separate unless a source provides auditable identity links and independent incident-level labels.

## Remaining operational and security gates

1. Cross-mode denial tests across all API, broker ACL, object bucket/prefix, dashboard proxy, simulator/reset and network boundaries—not only PostgreSQL.
2. Abrupt database, object-store and broker outages; worker termination; duplicate delivery; backpressure; retry/replay; and offset-commit ordering under load.
3. Remote PostgreSQL CA/hostname verification and deployment-specific grants/RLS with real deployment identities.
4. Independent off-host encrypted backups, object-store backup, PITR and a complete restore drill into an independent environment with separate credentials/key custody.
5. External identity-provider acceptance for issuer, audience, tenant, role, expiry, not-before, JWKS/key rotation and revocation.
6. Independent browser-level DEMO/LIVE acceptance and security review.
7. Real-data research evaluation after rights, labels and split lineage pass admission.
8. A separately threat-modelled VM/microVM or remote worker before any arbitrary hostile package or malware execution.

## Deployment boundary

The existing Render Free API/dashboard are the older read-only synthetic showcase. They are not the new interactive DEMO and must not receive LIVE telemetry. DEMO and LIVE profiles are controlled Compose lab targets. LIVE has not been deployed for real production traffic. No production SLA, HA, compliance certification, off-host/WORM disaster recovery, production identity-provider integration or autonomous containment is claimed. The zero-purchase rule remains in force.

## Release decision

**GO:** continued software development, controlled lab testing, inert examiner demonstrations, literature review and dataset feasibility work.  
**NO-GO:** customer/production telemetry, production incident response, autonomous containment, arbitrary third-party package/malware execution, and real-world detection-performance claims without qualifying independent data.

The next highest-value research task is a bounded OpTC feasibility audit: select a small complete set of endpoint/network files, pin exact checksums, inspect errata, and test event-to-red-team-ground-truth mapping before model training. If this cannot be audited, record that negative result and run valid subsystem studies instead.


## Database outage, worker replay and idempotency — verified

PR #161 is merged at 4cb6b3fcc254bd1adbe3474c351145d9e10d4e34. It fixes the worker's kafka-python API usage: offsets are committed with the library's synchronous `commit()`, and failed records are sought using a `kafka.structs.TopicPartition` constructed from the original message topic/partition. This ensures the worker does not advance beyond an unpersisted record and correctly retries after transient persistence failures.

The exact PR head `66d421887c474d5c8daabae258b52e641d988fa9` passed CPU/contract CI, dependency security audit and the full dual-runtime Compose integration. [Exact-head outage/recovery Compose run](https://github.com/Shrulex/chain2wire-soc/actions/runs/49186159285) completed successfully with both jobs green:
- **DEMO:** queued an inert scenario while the worker was paused, made the selected PostgreSQL dependency unavailable during consumption, observed the worker's offset-retention failure, restarted PostgreSQL, and verified the scenario replay completed with the expected pipeline stages and DRY_RUN behavior. DEMO isolation/RLS/reset and cleanup also passed.
- **LIVE:** submitted telemetry, forced a PostgreSQL outage during worker consumption, observed offset retention, restarted PostgreSQL and verified durable event persistence and worker readiness. It then re-submitted the exact same telemetry bytes and verified the worker processed the duplicate without creating a second event for the same raw SHA-256. LIVE S3 restore, runtime grants, fixed-tenant RLS, scratch restore and cleanup also passed.

This closes the named **PostgreSQL outage/replay and duplicate-delivery acceptance path** for the two disposable Compose profiles. It does not establish arbitrary outage resilience: broker/object-store failures, worker termination at arbitrary points, sustained backpressure, long-duration load, and independent off-host/PITR disaster recovery remain open.


## Dataset feasibility update — 14 December 2026

A focused source-level audit of OpTC's public metadata, eCAR notes and errata is recorded in [OPTC_FEASIBILITY_GATE_2026-12-14.md](OPTC_FEASIBILITY_GATE_2026-12-14.md). OpTC exposes endpoint eCAR, network BRO, and eCAR-BRO FLOW-START records with `bro-id`, making it a credible H1 candidate. However, the release warns of incomplete `short` subsets, duplicate process objects, missing module-load hashes, invalid FLOW-OPEN acuity values and inconsistent paths. The ground-truth PDF has not been transcribed into telemetry event mappings, and no selected files have been hashed. OpTC therefore remains unadmitted and yields no metric.

DIVE's dataset paper documents Power-based multi-tool label aggregation followed by post-hoc validation and makes individual tool labels available. This provides traceable weak labels, not independent exploit-confirmed ground truth. Its dataset CC BY 4.0 licence is distinct from the framework CC BY-NC 4.0 and article CC BY-NC-ND 4.0 licences. A DIVE model can only be described as agreement with the published weak-label process unless an independent validation set is constructed.



## DIVE evidence and licensing note

DIVE is a weak-label candidate, not an independent ground-truth detector benchmark. Its paper describes Power-based multi-tool aggregation followed by post-hoc validation; individual tool outputs are also provided. Keep those label layers distinct in any downstream experiment. Dataset CC BY 4.0, framework code CC BY-NC 4.0 and article CC BY-NC-ND 4.0 are separate licence scopes. No DIVE model is trained or claimed in this repository.


## Current main update — OpTC profiler and resource-boundary hardening

Application main is now `e0f0dae59248d3f1d8b5778798abce4698bff0f3`. PR [#164](https://github.com/Shrulex/chain2wire-soc/pull/164) added `eval/optc_profiler.py`, a standard-library, bounded JSONL/JSONL.gz metadata profiler. It records input byte counts and SHA-256, schema/action/timestamp keys, process-ID sentinels, duplicate process-object occurrences, module-load hash gaps, FLOW-OPEN acuity anomalies, path styles and candidate exact-string eCAR-BRO/BRO overlap. It explicitly assigns no labels and marks semantic joins unvalidated.

PR [#165](https://github.com/Shrulex/chain2wire-soc/pull/165) fixed a resource-boundary gap by enforcing a per-file decompressed-byte budget while streaming gzip and plain JSONL. Its exact PR head `a6489a98509f0eff8e72f756573222e9db28e598` passed [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49188780093): **704 passed, 11 skipped, 1 warning**; the [dependency security audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49188780002) passed both Python and dashboard jobs. PR #165 merged to main as `e0f0dae59248d3f1d8b5778798abce4698bff0f3`.

This improves the profiler's bounded-input guarantee only. No OpTC archive files were acquired, no ground-truth PDF mapping was completed, no semantic bridge was validated, no dataset was admitted, and no model or performance metric was produced. H1–H5 remain unconfirmed.

## Corrected OpTC release identified — 14 December 2026

The research screen identified the INRIA/DGA/AMIAD [Corrected version of the DARPA OpTC dataset](https://doi.org/10.57745/UXCWOC), Version 1.0, published 28 January 2026. This is now the preferred candidate for H1 over the original DARPA archive because the authors report correcting identifier mismatches and providing host- and network-level labels. The associated ACSAC Workshops 2025 paper is [10.1109/ACSACW69556.2025.00064](https://doi.org/10.1109/ACSACW69556.2025.00064).

The candidate is not admitted. Data Gouv records **Custom Dataset Terms**, not a generic CC licence, and lists ten daily TAR archives plus a README; the smallest listed TAR is 12.5 GB and some exceed 100 GB. No files were downloaded and no terms accepted. The authors' label methods derive network labels from C2/compromised-client context and manually reviewed Zeek flows, and derive host labels using known malware PIDs/process-tree propagation. Some network-only clients are labelled by C2-pattern similarity despite missing eCAR; this is a source-native label, not a cross-layer join. The authors' presentation identifies future work on three-level malicious / related / benign labels. Retain source labels and provenance separately; unknown remains unknown.

The authors report that three correction passes reduced erroneous events from 4.22% to 1.60%, but 28.24% of processes still had errors after the third pass. These are source-reported figures and do not prove error-free data. The current Chain2Wire profiler accepts extracted JSONL/NDJSON, not TAR, and has not been run against this release. No dataset admission, event-level mapping, training, H1 result or real-world metric has been produced. The controlling gate is [CORRECTED_OPTC_DATASET_GATE_2026-12-14.md](CORRECTED_OPTC_DATASET_GATE_2026-12-14.md).

## PR #168 — corrected OpTC TAR metadata inventory

PR [#168](https://github.com/Shrulex/chain2wire-soc/pull/168) merged to main as `2419c58a8bbff7ade19f79f2f86e38334d966266`. It adds `eval.optc_tar_inventory`, a standard-library inventory helper for local uncompressed TAR archives. The default limits are 16 GiB per archive and 50,000 members. It computes the full archive SHA-256 and reports header-level member names/types/declared sizes, symlink/hardlink targets, unsafe paths, duplicate/case-colliding names and filename-only JSONL candidates. The checksum pass reads archive bytes as opaque data; the separate metadata pass does not interpret member payloads. Nothing is extracted, executed, decompressed or parsed.

The exact PR #168 head `a3d7b9d00844a097a243d8a8fe06665d730728aa` passed [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49190874446): **713 passed, 11 skipped, 1 warning**. The [dependency-security audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49190874437) passed.

This is a local metadata-preparation tool only. No corrected OpTC archive has been acquired or inventoried, no Custom Dataset Terms have been accepted, and no dataset has been admitted. The corrected release's labels and cross-layer lineage still require review. H1–H5 remain unconfirmed; no public-data model or real-world detection metric is claimed.

## PR #170 — LIVE worker offset fail-stop acceptance

PR [#170](https://github.com/Shrulex/chain2wire-soc/pull/170) merged to main as `6718e89a1483be56c60e03796670fcbd83d56eec`. It addresses a data-loss risk in the worker error path: if processing failed and the attempt to seek back to the original Kafka offset also failed, the previous code logged and continued polling. A later successful commit on the same partition could then advance the group offset beyond the unprocessed record. The worker now sets its stop event and raises a fatal error when that rewind fails, so it cannot poll later records in that process.

Two regression tests were added. The first injects an object-store network-style `ConnectionError` and verifies no persistence, quarantine or commit occurs and the original offset is sought. The second supplies two records, forces the first record's store check to fail and then forces the rewind to fail; it verifies the worker polls only once, commits nothing and closes. This establishes the fail-stop contract for the tested path, not arbitrary infrastructure reliability.

The exact PR #170 head `3285585d8d81b0c38dc60a63bac18671385b7562` passed [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49191797270): **715 passed, 11 skipped, 1 warning**; [dependency-security audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49191797226) passed; [dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49191797273) passed both DEMO and LIVE jobs. The Compose checks exercise normal pipeline, privileges/RLS and storage paths. The S3 network exception test is unit-level; actual network partitions, broker outage, rebalance, sustained backpressure, off-host recovery and HA remain untested.

No new public-data model, OpTC acquisition, dataset admission or detection metric resulted from this engineering change. H1–H5 remain unconfirmed.

## Historical engineering checkpoint — PRs #181–#200 — 16 December 2026

At this checkpoint, application main was `c92721d578da6649502c603f1a4aa41aea31a586` (PR #200). The merged engineering baseline includes:

- **OIDC operations accuracy — PR #181:** the LIVE operations guide describes asymmetric JWKS verification and HS256 only as a local compatibility fallback. `iat` and `exp` are required; `nbf` is validated when present.
- **Persistent LIVE token revocation — PR #182:** migration `0004_live_token_revocations` stores namespaced SHA-256 fingerprints of `jti`; an Admin-only API transaction records revocation and append-only audit-chain evidence. Protected LIVE JWT endpoints consult revocation state and fail closed if PostgreSQL cannot answer. Retention is 61 minutes to cover the one-hour token lifetime plus clock-skew leeway.
- **Real PostgreSQL revocation acceptance — PR #183:** disposable LIVE Compose verifies Admin-only access, non-Admin denial, hashed-only persistence, audit-chain validity, duplicate-revocation idempotence and denial after PostgreSQL/API restart. Exact-head CPU, dependency-security and dual-runtime Compose runs passed: [CPU CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49318770738), [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49318770626), [dual-runtime Compose](https://github.com/Shrulex/chain2wire-soc/actions/runs/49318770761). This app-local revocation does not revoke at an external identity provider or across other services.
- **Encrypted PostgreSQL backup/restore — PRs #184, #186, #189 and #190:** PostgreSQL dump streams through age by default, with ciphertext SHA-256 sidecar and transactional restore. CI now requires real `age`/`age-keygen` cryptography and wrong-key rejection. The LIVE Compose acceptance restored into a scratch PostgreSQL database and compared database/audit evidence. This remains same-host ephemeral acceptance; no automated off-host copy, PITR or host-loss recovery exists.
- **Encrypted LIVE object snapshot/restore — PR #191:** a bounded archive covers currently visible objects under canonical LIVE raw/evidence SHA-256 prefixes, streams through real age encryption, validates byte hashes and scope before restore, and restores additively without overwriting or deleting existing objects. Exact-head [CPU CI/real-age round-trip](https://github.com/Shrulex/chain2wire-soc/actions/runs/49388554269), [dependency audits](https://github.com/Shrulex/chain2wire-soc/actions/runs/49388554204) and [dual-runtime Compose](https://github.com/Shrulex/chain2wire-soc/actions/runs/49388554372) passed; post-merge [main Compose](https://github.com/Shrulex/chain2wire-soc/actions/runs/49389567936) also passed both DEMO and LIVE.
- **MinIO outage/replay — PR #172:** the disposable LIVE Compose verifier stops the actual test MinIO service after a telemetry object is queued, observes the worker's connection error and retained source offset, restarts MinIO, and verifies exactly one persisted event with the original raw SHA-256.

These are software and disposable integration results, not detector-performance results. No approved dataset has been acquired and admitted, no cross-layer event/ground-truth join is validated, no public-data model or GNN checkpoint is trained, and no real-world precision/recall/FPR/AUROC/calibration/generalisation claim is available. Synthetic M4/M6/M8 experiments are mechanism/ablation plumbing and regression evidence, not proof that the central research hypothesis is true.

The corrected OpTC Version 1.0 release remains the preferred candidate for the cross-layer hypothesis, but it is **not admitted**: its Custom Dataset Terms have not been accepted, no archive was downloaded, and no independent ground-truth bridge has been demonstrated. Any future admission must preserve source-native labels separately from inferred links, record hashes/licence/terms and prove group/time split integrity before training. Positive-only feeds (CISA KEV, OpenSSF and similar sources) remain enrichment/context, not balanced benchmark labels.

The research question remains falsifiable: whether explicit cross-layer provenance joins plus deterministic verification improve alert precision/auditability and reduce false-positive triage versus isolated detectors and text-only triage, and what recall/coverage they sacrifice. The experiment is not complete until the same frozen dataset/splits are used for baselines, per-family and temporal holdouts, group bootstrap confidence intervals, calibration, alert workload, latency/resource measurements and ablations. H1–H5 remain unconfirmed.


- **Shared DEMO/SOC offset fail-stop — PR #192:** the shared worker now stops and raises a fatal error when it cannot rewind to the failed Kafka offset; regression coverage proves only one poll, zero commits and no later record processing after failed seek. Exact-head [CPU/age crypto](https://github.com/Shrulex/chain2wire-soc/actions/runs/49587178411), [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49587178541) and [dual-runtime Compose](https://github.com/Shrulex/chain2wire-soc/actions/runs/49587178427) passed both runtime jobs. This does not establish Redpanda outage recovery, partition rebalances or sustained backpressure.


## 16 December 2026 — broker recovery, ambiguous-ack replay and test-harness cleanup

- **Redpanda outage/replay — PR #195:** both DEMO and LIVE disposable Compose jobs stop the selected single-node broker with a synthetic record queued, verify the record remains unprocessed, restart Redpanda and confirm DEMO pipeline completion or exactly-one LIVE persistence. Both worker containers reconnect without restart; DEMO remains DRY_RUN. Exact-head [CPU CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49698181158), [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49698181071) and [Compose](https://github.com/Shrulex/chain2wire-soc/actions/runs/49698181126) passed.
- **Ambiguous commit acknowledgement — PR #197:** a fake consumer times out the first commit after persistence, the worker seeks the original offset, the same message is redelivered, idempotent persistence leaves one row and the second commit succeeds. Exact-head [CPU/age crypto](https://github.com/Shrulex/chain2wire-soc/actions/runs/49699369863) and [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49699370046) passed. This is unit-level at-least-once replay evidence, not exactly-once delivery or real broker-crash evidence.
- **Partial Docker failure cleanup — PR #198:** the Compose fault-injection helper attempts compensating worker unpause/broker start if Docker returns an error after a partial pause/stop side effect. Tests cover both partial-failure cases. Exact-head [CPU CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49699576710), [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49699576650) and [dual-runtime Compose](https://github.com/Shrulex/chain2wire-soc/actions/runs/49699576657) passed. It hardens test cleanup, not production HA.

No new dataset was admitted, no model was trained, and no empirical detector-performance claim resulted from these engineering increments. H1–H5 remain unconfirmed.


## 16 December 2026 — real second-member consumer-group rebalance

PR [#200](https://github.com/Shrulex/chain2wire-soc/pull/200) merged as `c92721d578da6649502c603f1a4aa41aea31a586`. The integration verifier runs a temporary second Kafka member using the existing worker mTLS identity, same topic and same group ID. In both DEMO and LIVE it received partitions 0 and 1 of 3, consumed one expected queued event with auto-commit disabled and zero commits, then left the group. The original worker reclaimed the group and drained the batch without a container restart.

- DEMO: four scenario runs completed; all 15 expected record IDs appeared once in ingestion events; SOAR remained DRY_RUN and execution remained false.
- LIVE: all 24 expected event IDs appeared exactly once in the durable event store; worker remained healthy and did not restart.
- Exact-head [CPU/age crypto](https://github.com/Shrulex/chain2wire-soc/actions/runs/49703393576), [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49703393552) and [dual-runtime Compose](https://github.com/Shrulex/chain2wire-soc/actions/runs/49703393466) passed.

This is evidence for one graceful second-member join/leave rebalance on a single-node broker. It does not validate repeated rebalance churn, ungraceful member loss during persistence, multi-broker failover, partition leadership or sustained backpressure. No ML dataset was admitted and no detector-performance claim resulted; H1–H5 remain unconfirmed.


## 16 December 2026 — member-loss resilience, backlog drain and manifest governance

Application main is `4d1d2c1b1f2cdfe242e0393f6ac9e9c1d3ed0eae` (PR #206). The newest increments strengthen two distinct parts of the platform: controlled worker resilience and research admission integrity.

- **PR #203 — abrupt consumer-member loss:** a temporary second consumer is SIGKILLed after reading a queued record with auto-commit disabled and zero explicit commits. In both DEMO and LIVE, the original worker regains the partitions, drains a separate unique batch exactly once and does not restart. Exact-head CPU, dependency and full dual-runtime Compose checks passed. This is one abrupt member-loss scenario on one broker, not HA or repeated churn.
- **PR #204 — CI token masking:** generated read-only dashboard smoke credentials are masked before being exported to later Actions steps. The Actions log inspection found generated random values redacted; this is CI hygiene only.
- **PR #205 — bounded backlog drain:** the verifier pauses the actual worker, submits two distinct batches through the real API path, confirms their IDs are not durable while paused, resumes the worker and verifies every ID exactly once within a bounded timeout without a worker restart. CI records observed drain time/rate as a single-node test result, not a production throughput SLO or Kafka consumer-lag metric. Exact CPU, dependency and both-mode Compose checks passed.
- **PR #206 — schema-v2 dataset admission:** generic benchmark and GNN training admission now require a matching licence review, explicit allowed uses, timezone-aware review, HTTPS evidence reference/digest, independent label reviewers, explicit positive/negative/unknown semantics and a named agreement metric with a predeclared threshold. Training is denied unless the licence record includes training permission. Evaluation and real-telemetry reports preserve the review metadata. Exact-head CPU/contract, mandatory real-age and Python/dashboard dependency checks passed.

The manifest validator does not fetch and hash remote evidence artifacts, independently authenticate reviewer identities or provide legal advice. Researchers must preserve the referenced rights/label artifacts and recompute hashes. Crucially, schema-v2 validation did **not** acquire or admit a dataset; no model was trained and no metric was produced.

The empirical boundary remains unchanged: corrected OpTC Version 1.0 is still unacquired/unadmitted because Custom Dataset Terms have not been accepted and no reproducible event-to-ground-truth bridge has been audited. DIVE, LANL, CESNET and positive-only feeds also remain within their previously recorded source/label limitations. H1–H5 remain unconfirmed.
