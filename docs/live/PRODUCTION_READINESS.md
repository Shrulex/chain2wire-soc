## Current audit snapshot — 2 January 2027

**Exact-main audit — 2 January 2027.** GitHub `main` resolved to `ec02b28eb751a10737966e71e48b36063e408dd2`. All 17 push-triggered workflow runs returned for this exact SHA have that same `head_sha` and completed successfully (**17/17; zero failed, cancelled, skipped, pending or in progress**). The 17 comprise the 15 mandatory release gates plus deterministic synthetic-ablation and Track C evidence-integrity workflows. This is repository/CI evidence, not production acceptance. Guarded release evaluation [#53204290490](https://github.com/Shrulex/chain2wire-soc/actions/runs/53204290490) passed workflow checks but withheld tag creation because PR #388 remained open; its publish step was skipped.

**Release:** RC.7 remains latest (target `9cb2db493f14fdb93ff1a53d33a380693114c9b9`), unsigned and `immutable=false`; no RC.8 exists. Gate [#53204290490](https://github.com/Shrulex/chain2wire-soc/actions/runs/53204290490) passed exact-main workflow checks but returned WAITING because PR #388 remained open; publication was skipped. GraphSAGE #53199098856 and Dual-runtime Compose #53199098857 subsequently passed.

**Research status:** R1/R2 external evidence outstanding; R3/R4 negative; GraphSAGE has no stable matched-baseline advantage; M5/M6 synthetic evidence only. **Production LIVE remains NO-GO** until all C1-C6 gates have real independent/operator evidence.

# LIVE production readiness and acceptance gates

## Historical audit snapshot — 31 December 2026, 04:02 UTC (superseded)

**Audited main parent SHA:** `663d31c5ccd56cc061fcdbb6932859dc3ef9583d`. All 15 mandatory push-triggered workflows passed on this exact SHA; the per-workflow run IDs and security artifacts are recorded in [the canonical final status](../FINAL_PROJECT_STATUS_AND_VERDICT.md), [Track C evidence pack](TRACK_C_PRODUCTION_ACCEPTANCE_EVIDENCE_PACK.md) and [machine-readable ledger](../AUTONOMOUS_STATE_LEDGER.json).

**Release boundary:** the latest published candidate is [v1.0.0-rc.7](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.7), targeting `9cb2db493f14fdb93ff1a53d33a380693114c9b9`, not this later main SHA. GitHub reports `immutable=false` and the annotated tag is unsigned. The exact-main release gate [#52835770861](https://github.com/Shrulex/chain2wire-soc/actions/runs/52835770861) verified 15/15 mandatory workflows but did not create another tag while one pull request remained open.

**Production LIVE decision: NO-GO.** CI, local Compose, the TLS reverse-proxy test and the disposable Keycloak integration are laboratory evidence. They do not certify a separately operated production deployment. The operator sign-off checklist at [PRODUCTION_OPERATOR_SIGNOFF.md](PRODUCTION_OPERATOR_SIGNOFF.md) remains mandatory.

### Current external acceptance gates

- [ ] **C1 — Security:** independent scoped penetration test, signed findings, remediation evidence and independent retest.
- [ ] **C2 — Identity/governance:** operator-owned IdP, issuer/audience/JWKS, role/tenant lifecycle, revocation, DNS, public TLS, secrets custody, rotation and break-glass controls.
- [ ] **C3 — Disaster recovery:** separately administered off-host backups, offline recovery-key custody, multi-host/multi-zone data-plane recovery, witnessed host/zone-loss drill and measured RPO/RTO.
- [ ] **C4 — Operations:** deployed independent monitoring, tested alert delivery/escalation, named on-call/incident commander, approved SLOs and exercised incident response. Repository monitoring foundations exist; operational acceptance is partial.
- [ ] **C5 — Authenticated LIVE:** browser acceptance against the actual operator-provisioned LIVE environment with real external IdP identities, trusted TLS, role boundaries, revocation and tenant-isolation checks.
- [ ] **C6 — Operator sign-off:** independent operator review of the six gates, retained evidence, residual risks, rollback/recovery and go/no-go decision.

### Current research/engineering boundary

- **R1:** the latest timestamp-policy lineage audit identifies 2,623 conservative and 28,910 UTC-normalized candidates, with 5,144 ambiguous rows; the publisher's exact event-to-source-line crosswalk and independent reviewer decisions are missing. Dataset admission remains NOT_ADMITTED; the paired graph/tabular efficacy experiment has not run.
- **R2:** the scorer and reviewer-separated templates exist, but the four-case mechanism corpus is circular. Independent execution groups, blinded adjudication and custodian attestation remain external.
- **R3:** negative ICJ taxonomy-classification result; ICJ abstained on all 166 selected cases (0% coverage, 100% human review) and underperformed TF-IDF.
- **R4:** no detection lift; held-out recall 2.2912%, FPR 1.3384%, F1 0.0421. Forced-drift confidence-only self-training accepted 100 malicious updates; quarantine committed zero. `tta_adapted=false` remains mandatory.
- **Graph transfer:** calibrated GraphSAGE benign FPR (4.8193%) did not improve on edge-logistic (4.8143%) on the evaluated CESNET cohort; the cohort has no attack labels.

No paid service, cloud billing or subscription is required or authorized. No operator-owned external account, IdP, certificate, off-site destination, offline key custodian, independent assessor or independent sign-off is asserted to exist. See the [Track C evidence pack](TRACK_C_PRODUCTION_ACCEPTANCE_EVIDENCE_PACK.md) for required evidence fields and the external handoff record.

---


## Historical verified position — 25 December 2026 (superseded)

**Exact main snapshot:** `197128b2e9f9bff670a29caa44ae54d32d87f34d`.  
**Published research/lab prerelease:** [v1.0.0-rc.2](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.2).  
**Exact-main acceptance:** all 13 required push-triggered workflows passed; zero open PRs were observed. The exact-main run matrix is in `docs/FINAL_YEAR_PROJECT_REPORT.md` and the GitHub release body.

### Engineering and operational scope

- DEMO and LIVE Compose integration passed on exact main [#51644718096](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718096). LIVE is a single-host integration profile with one Redpanda broker and local S3-compatible object storage; it is not a multi-host production cluster or multi-tenant managed SOC.
- Three-broker failover passed on one CI host [#51644718056](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718056): 900/900 acknowledged records recovered, 6.389 s broker recovery, 2.241 s backlog drain. This is not multi-host/multi-AZ availability.
- Encrypted PostgreSQL backup and cross-runner restore passed [#51644718042](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718042). The encrypted S3 publisher, restore tooling and key-custody/runbook material are committed. No independently administered off-site account, Object Lock/retention policy, offline key custody or actual host-loss DR drill has been exercised.
- Local Caddy TLS acceptance passed [#51644718149](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718149); Keycloak OIDC lifecycle/RBAC acceptance passed [#51644718027](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718027). These are self-hosted integration tests, not production DNS/public CA or operator-owned identity-provider provisioning.
- Prometheus/Grafana dashboards, data-source and alert rule files are present under `deploy/observability/live`. No validated Kubernetes deployment manifest or cluster acceptance exists in this snapshot.
- The LIVE operator wrapper and Compose profile intentionally do not create credentials, cloud resources, DNS, identity provider tenants or billing. They require operator-supplied secrets and services.
- Browser-authenticated E2E, independent penetration test, production operator sign-off and independent real-world detection effectiveness have not been completed.

**Operator sign-off:** use [PRODUCTION_OPERATOR_SIGNOFF.md](PRODUCTION_OPERATOR_SIGNOFF.md) for the mandatory infrastructure, identity, backup/restore, monitoring, security, E2E and go/no-go record.

**Decision: Production LIVE remains NO-GO.** The code and local/CI runbooks are a self-hostable integration foundation; external operational evidence and research effectiveness gates remain.

### Merged engineering and evidence

- PR #268 (`0e28bb5ccc4a6f0b9001a292b183366ed5291a3c)) added the TQH-C2 three-seed GraphSAGE evaluation and independent CESNET benign/TTA experiment. TQH Testbed-D holdout AP was 0.9559–1.0000 and F1 0.9640–0.9934, but the frozen GNN false-positive rate was 78.90% on CESNET known-service benign flows. The edge-logistic baseline had 8.007% FPR; three-seed gated TTA had 8.187–8.249% FPR. This is a negative external-transfer/adaptation result, not a production detector.
- PR #269 (`b0286c9f331cef94033cebe7636a186e4a92d318)) completed a repo-disjoint Bastet vulnerability-finding taxonomy comparison. ICJ macro-F1 was 0.0667, text-only LLM 0.0694 and TF-IDF 0.1606; the Judge selected Access Control for all 20 test rows. This is not SOC incident triage and shows no ICJ lift.
- PR #271 (`ad86d31a48c197f72013780962adeb1940bb7e9b)) passed the 720-request LIVE k6 smoke: 600 ingestion writes and 120 overview reads over 60 seconds, zero failures, p95 14.68 ms. This is a single-host synthetic lab benchmark, not a capacity/SLO guarantee.
- PR #272 (`3b0d5599091566893c297821669e516a0e4f3c86)) passed encrypted PostgreSQL backup and cross-runner restore. This proves encrypted CI artifact transfer/restore, not a durable operator-owned offsite destination or host-loss DR.
- PR #276 (`d28a7abda5eeece21c973049f0409f354f2a9ba1)) added full-history Gitleaks, Trivy configuration/dependency scans and Syft CycloneDX SBOM generation. [Run #51512537090](https://github.com/Shrulex/chain2wire-soc/actions/runs/51512537090), artifact SHA-256 `38496bc99d6894448db4223074f15cfccf78bc77e203ff97e918286bfc93bd30`: zero Gitleaks findings after narrowly scoped generic-api-key false-positive allowlisting; zero HIGH/CRITICAL Trivy config findings; zero HIGH/CRITICAL Trivy dependency findings; 126 SBOM components. The root-run object-store init image finding was fixed with a dedicated non-root user.
- The M4-E2 deterministic-verification mechanism run [#51507887958](https://github.com/Shrulex/chain2wire-soc/actions/runs/51507887958) derives labels from raw Foundry invariant output and sinkhole HTTP bytes, not fixture attack booleans. It has only four scenario rows reusing two base Forge and two package executions; verifier-only perfection is circular and no valid group-bootstrap interval is reported. This is integration/mechanism evidence, not proof of independent verifier lift.

### Current acceptance register

| Gate | Current state | Evidence / remaining boundary |
|---|---|---|
| Core DEMO/LIVE integration | **PASS, bounded lab scope** | Dual-runtime Compose acceptance #51408305835. Single-host CI, not production HA. |
| Public Render showcase | **PASS, read-only synthetic** | Public smoke #51407897794, 20/20 checks. Ingestion remains disabled; this is not the LIVE data plane. |
| Graph/GNN effectiveness | **SCOPED EXPERIMENT COMPLETE; production NO-GO** | TQH-C2 GraphSAGE trained/evaluated; 78.90% external CESNET benign FPR. No cross-layer provenance GNN effectiveness claim. |
| Independent benign/TTA | **PARTIAL** | CESNET known-service benign cohort and three-seed TTA completed; adaptation did not improve FPR. Attack recall, detection delay and replay/poisoning stress tests remain open. |
| Real-data ICJ | **SCOPED COMPARISON COMPLETE; no lift** | Bastet taxonomy comparison completed; no adjudicated end-to-end SOC incident triage benchmark. |
| Deterministic verification ablation | **PARTIAL / research claim unproven** | Four-case raw execution-oracle mechanism test; independent labels and enough independent groups for inferential uncertainty remain absent. |
| Off-host disaster recovery | **PARTIAL** | PR #292 encrypted backup/cross-runner restore #51578936535 passed. Separate operator-owned storage, independent key custody, retention/Object Lock, PITR and host-loss restore remain open. |
| Multi-broker HA | **PASS, single-host lab scope** | PR #292 run #51578937045: broker recovery 6.389 s; all 900 acknowledged records drained in 2.241 s with no missing/duplicate IDs. Three brokers share one Docker host; no multi-host/multi-AZ claim. |
| External identity lifecycle/RBAC | **PASS, self-hosted Keycloak CI scope** | PR #292 run #51578936442 passed. Production issuer/audience/JWKS configuration and external IdP sign-off remain deployment-specific. |
| Automated security audit | **PASS, candidate CI scope** | PR #292 security run #51578936457 passed all Python dependency, secret/IaC and dashboard dependency jobs. Prior detailed Gitleaks/Trivy/Bandit/npm/SBOM evidence remains #51512537090. Not an independent penetration test. |
| Load benchmark | **PASS, 10-minute single-host lab scope** | PR #292 run #51578937027: 9,600 writes, 1,928 reads, 11,528 requests, zero drops/failures, p95 46.99 ms, p99 169.24 ms; all writes persisted after worker restart. No production/multi-host SLO claim. |
| Browser-level workflow | **OPEN** | HTTP/API acceptance and dashboard build are not authenticated browser E2E. |
| Production LIVE release | **NO-GO** | External security review, off-host DR, multi-host HA, browser E2E, deployment-specific identity/TLS/secrets, monitoring/SLOs and independent detector effectiveness remain gates. |

The central cross-layer provenance plus deterministic-verification hypothesis remains **unproven**. A negative or weak experiment is retained as a result, not disguised as success. The zero-purchase constraint remains in force; no paid infrastructure, billing setup or paid audit has been initiated.


## Current status — 23 December 2026

Validated implementation baseline was 597473b6c34232c30e9ff838200fa32490b4f934; documentation-only refresh merged as 61e194cf203adfb62ea254caccdab0cc50ea6e66. PRs #253, #254, #256 and #257 are also merged. Artifact integrity, CPU/application CI, dependency audits, CAM-LDS/THEIA baselines, optional GNN/LangGraph tests and full dual-runtime acceptance passed. Exact links and boundaries are in the [current status and acceptance report](../STATUS_AND_ACCEPTANCE_2026-12-23.md).

The research work now includes a grouped CAM-LDS multi-label baseline and a canonical THEIA T3 executable/path allowlist baseline. These are baseline metrics only; no trained graph detector or proof of the main provenance hypothesis is claimed. CAM-LDS is attack-only; THEIA negative semantics apply only to audited T3 process nodes. No general balanced benign benchmark is admitted. The Render Free services remain a read-only synthetic showcase, with latest provider-reported live deploys on `0b31dd53ef9ac7b27580c9f69d64ffb0b2cbe22f`; interactive DEMO/LIVE profiles are local Compose targets. LIVE remains **NO-GO for production** pending off-host recovery, multi-broker HA, external identity lifecycle, production ingress/TLS, independent security review and real-data effectiveness evidence.

## Latest full-stack and hosted acceptance — 23 December 2026

- [Full DEMO/LIVE Compose acceptance #51408305835](https://github.com/Shrulex/chain2wire-soc/actions/runs/51408305835) passed both jobs. LIVE verified 48-event backlog recovery, consumer rebalance, broker/database/object-store recovery, JWT revocation persistence, non-causal Zeek/Suricata context association, stable incident identity, five evidence types and unique content-addressed event/object references surviving restart.
- [Render public read-only smoke #51407897794](https://github.com/Shrulex/chain2wire-soc/actions/runs/51407897794) passed 20/20 checks. Seven dashboard pages and API reads returned 200, feeds matched, ingestion remained disabled (503), missing operator token was rejected (401), and four write probes were rejected (405).
- [CAM-LDS grouped baseline #51407608744](https://github.com/Shrulex/chain2wire-soc/actions/runs/51407608744) and [THEIA T3 allowlist baseline #51406180171](https://github.com/Shrulex/chain2wire-soc/actions/runs/51406180171) now provide reproducible public-data baselines; they do not prove graph-model effectiveness.

## Latest late-context acceptance — PR #230

The exact PR-head workflow [#51085905695](https://github.com/Shrulex/chain2wire-soc/actions/runs/51085905695) passed on `691a71c793713f2e7ac39a1f44b2d99492949a9c`. The LIVE evidence artifact records a single stable incident after code/flow alerts, build context, Suricata telemetry and Zeek connection metadata; the endpoint/time association is explicitly `endpoint_tuple_within_time_window_non_causal`. The same acceptance verified persistence of incident, evidence links and contextual association across a full restart of PostgreSQL, object storage, Redpanda, worker and API; JWT revocation survived restart; database, broker and object-store outage recovery; and loopback-only service exposure. DEMO acceptance verified the real simulator-to-broker-to-worker pipeline, abrupt consumer-member loss, backlog drain, broker/database outage replay, forced RLS, fixed-tenant isolation and reset-token boundaries. These are reproducible single-host CI/lab checks, not off-host DR, multi-broker HA or production security certification.


**Current status (22 December 2026):** current main is `349c730a6ff8ad78839d8a70108686778b282fff` (PRs #225, #226 and #230 merged). PR #230 adds bounded Zeek JSONL/TSV ingestion, typed pull-request/build context, late-context incident refresh, durable contextual-association storage and authenticated LIVE dashboard import workflows. The exact PR-head dual-runtime acceptance [run #51085905695](https://github.com/Shrulex/chain2wire-soc/actions/runs/51085905695) passed both LIVE and DEMO jobs, and all 12 PR-head checks passed. The post-merge `main` dual-runtime acceptance [run #51117885485](https://github.com/Shrulex/chain2wire-soc/actions/runs/51117885485) completed successfully with both DEMO and LIVE jobs passing on `349c730a6ff8ad78839d8a70108686778b282fff`. Both Render Free services subsequently built and deployed that exact commit successfully (API deployment `dep-dclatlk9v7es73absln0`; dashboard deployment `dep-dclatlk9v7es73abslsg`). They remain a read-only synthetic showcase, not hosted interactive DEMO/LIVE infrastructure. LIVE remains **NO-GO for production** because off-host disaster recovery, multi-broker HA, independent security review, external identity lifecycle and real-data detection effectiveness are not established.

## Latest dual-runtime acceptance evidence — 22 December 2026

[Workflow run #51070395982](https://github.com/Shrulex/chain2wire-soc/actions/runs/51070395982) completed with both jobs successful on exact current-main SHA `61d2e717d618400d1cd6b2ff2096bb7e3df8e8af`. LIVE exercised full startup, JWT ingestion, durable worker persistence, encrypted S3/PostgreSQL backup and restore checks, tenant RLS/runtime grants, dashboard access and S3/Kafka isolation. DEMO exercised full startup, the real simulator-to-broker-to-worker pipeline, dashboard integration, tenant/runtime boundaries and reset. Both jobs restricted published ports to loopback and destroyed ephemeral test resources afterwards. This is full-stack integration evidence for the merged implementation, not production certification, HA, off-host DR or real-data detection validation.

| Gate | Current evidence | Acceptance still required |
|---|---|---|
| DEMO/LIVE isolation | Shared engine; mode-scoped credentials; separate schemas/roles, buckets/prefixes, Kafka topics/ACLs/mTLS identities and DEMO epoch fencing. PR #155 verified schema-bound fixed-tenant RLS for LIVE; PR #158 checked 40 DEMO privileges, seven forced-RLS tables, seven explicit denials, spoofed-LIVE-row isolation and dedicated reset-token/epoch fencing. | Independent security review and cross-mode fault/penetration tests across object store, broker/ACL, API/dashboard, simulator/reset and network paths. |
| Durable ingestion | PR #155 restarted PostgreSQL, MinIO, Redpanda, worker and API after synthetic ingest; the persisted LIVE event remained readable, the raw object SHA-256 re-verified, the worker heartbeat recovered and `/live` returned HTTP 200. | Test abrupt process/container kill, power-loss equivalents, broker/database/object-store unavailability, uncertain acknowledgements, duplicate/replay and backpressure. |
| Continuous processing | PR #161 verifies PostgreSQL-outage replay; PR #172 MinIO outage replay; PR #195 single-node Redpanda stop/restart replay in both modes; PR #197 fake-consumer ambiguous-commit redelivery; PR #170/#192 fail-stop when rewind itself fails; PR #200 graceful second-member join/leave; PR #203 ungraceful SIGKILL of a temporary member after an uncommitted consume; and PR #205 two-burst worker pause/backlog/exact-once drain. PRs #203/#205 exact-head CPU, dependency and full DEMO/LIVE Compose checks passed. | Repeated rebalance churn, arbitrary partition revocation during persistence, real broker crash in the commit-ack window, multi-broker leader failover, long-running sustained load and quantitative production SLOs remain untested. PR #197 is fake-consumer evidence; #203/#205 are single-node bounded CI experiments. |
| Evidence integrity | Separate versioned S3-compatible raw/evidence buckets, content addressing, byte re-download verification and metadata-only quarantine. PR #159 verified application-role restoration of a synthetic raw object after a versioned delete marker. PR #191 adds a bounded age-encrypted snapshot of currently visible canonical LIVE raw/evidence objects; real age/wrong-key checks and a disposable LIVE Compose snapshot/delete-marker/restore drill passed. PR #217 adds a publisher for already-age-encrypted PostgreSQL/object artifacts: dedicated off-site credentials, required destination bucket versioning, AES256/KMS, content-addressed keys, and remote exact-version SHA-256/size read-back. Its fake-S3 suite passed, including disabled-versioning rejection, KMS selection, sidecar/plaintext rejection and tamper detection. | No real destination account/bucket has been provisioned or used. Independent account/admin ownership, separate age-key custody, off-host transfer, Object Lock/immutable retention, cross-region copy, S3 version-history preservation and restore into a separate recovery host remain untested. PR #191 snapshots only currently visible raw/evidence objects; it does not include keys already hidden by delete markers, Kafka offsets, secrets, PKI or configuration. The publisher's storage identity strings are operator attestations, not proof of account separation. |
| Database security | PR #155 tested 75 LIVE table privileges, six denials, tenant-bound RLS and a `pg_dump` scratch restore; PR #158 tested 40 DEMO privileges, seven forced-RLS tables, seven denials, spoofed-tenant read/insert/delete isolation and dedicated reset authorization. Remote PostgreSQL requires `sslmode=verify-full` plus a CA certificate. | Validate CA/hostname enforcement against an external PostgreSQL endpoint; test independently stored encrypted backups, PITR, key custody and complete disaster restoration; retain the actual-role privilege/RLS checks for deployment-specific IAM. |
| Sandbox isolation | Bounded static ZIP/TAR inspection does not extract or execute package contents. | This is not arbitrary hostile-code execution, a malware verdict or an escape-proof sandbox. A production code-execution boundary needs an independently reviewed microVM/gVisor-class design and adversarial escape testing. |
| Case management | LIVE case fields are separate from the immutable machine I-C-J verdict; role-gated case updates are audited. | Validate full case lifecycle, concurrent updates, audit behaviour and the UI against a running LIVE database. |
| SOAR | JWT-gated plan generation, per-playbook controls, rate limits and audit hooks are implemented; plans are DRY_RUN and no execution adapter is enabled. | External approval authority, vendor adapters, rollback/kill-switch tests and operator approval are missing. No response action is executed. |
| Detection evaluation | Benchmark/training admission now requires manifest schema 2.0.0 with a structured licence review, explicit allowed uses, HTTPS evidence reference/digest, two distinct label reviewers, class/unknown definitions and a named inter-rater metric with predeclared threshold (PR #206). Reports preserve review provenance; the GNN training gate requires training permission. | Exact-head PR #206 CPU/contract, real-age and both dependency audits passed. | No balanced independently reviewed benign telemetry corpus or trained Chain2Wire graph/GNN checkpoint is admitted. CAM-LDS and THEIA baseline metrics exist but do not constitute production detector results. The schema validates evidence references/digest syntax; it does not authenticate reviewers, decide legal rights or fetch remote evidence. No production precision/recall/FPR/AUROC/latency/generalisation claim is made. |
| Hosted operations | Existing Render Free deployment remains the older read-only synthetic showcase. The new DEMO/LIVE Compose profiles are local deployment targets only. | Hosted LIVE requires approved durable infrastructure, external identity, TLS, monitoring, off-host backups, recovery exercises and independent security review. |

## Exact-head CI evidence

The following runs passed on PR #146 head `788a24dd3ddf51cb0131a98bf85db877ec972b4d`:

- [Chain2Wire-SOC CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100249) — 652 passed, 11 skipped, 1 warning.
- [Dependency Security Audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100222).
- [Live Relay Runtime Smoke](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100219).
- [Real public telemetry input smoke](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100204).
- [Live malicious package manifest compatibility](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100355).
- [Live CISA KEV feed compatibility](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100214).
- [OpenSSF malicious package dataset admission](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100277).
- [SmartBugs Curated parser preflight](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100255).

The 11 CPU-job skips were optional PyTorch/LangGraph tests and Foundry tests assigned to separate execution. The separate post-merge [Dual-runtime Compose integration run #5](https://github.com/Shrulex/chain2wire-soc/actions/runs/49124257318) supplies full-stack happy-path evidence: DEMO scenario completion and LIVE synthetic ingest, object hash, worker persistence, PostgreSQL event read-back and dashboard HTTP response. It is not a browser-interaction test, failure/recovery exercise, cross-mode penetration test, backup restore, hostile-code isolation proof or detection-effectiveness benchmark.

## Post-merge Compose integration evidence

Run [#49124257318](https://github.com/Shrulex/chain2wire-soc/actions/runs/49124257318) executed two independent jobs on GitHub-hosted Docker runners:

- **Interactive DEMO:** built and started PostgreSQL, S3-compatible storage, Redpanda, migration/runtime-role initialization, worker, API and dashboard. The verifier confirmed `SOC_MODE=demo`, `tenant_id=DEMO`, PostgreSQL backend, four inert scenarios, simulator/broker/ingestion stages, successful run completion, `DRY_RUN` with no execution, and HTTP 200 from `/demo-lab`.
- **LIVE:** built and started its separate PostgreSQL, S3-compatible storage, Redpanda, migration/runtime-role initialization, worker, API and dashboard. The verifier generated a short-lived CI JWT, submitted one synthetic Suricata-style record, checked the raw object SHA-256, read the corresponding event after worker persistence into the LIVE PostgreSQL event store, observed a healthy worker heartbeat and received HTTP 200 from `/live`.
- Both jobs verified that API and dashboard host ports were bound to `127.0.0.1`. They removed their ephemeral `.env` files, test PKI and Compose volumes after the run; artifacts were retained for seven days.

**What this proves:** the declared local deployment profiles can build, start and complete these bounded synthetic happy paths on the recorded runner. It does not prove cross-tenant attack resistance, outage recovery, backup restore, long-duration reliability, browser interaction, external identity integration or real-data detection performance.

## PR #155 security and recovery acceptance

The following results passed on exact PR #155 head `f85d89aff3325675b0636488e5ab82b63c5f566d`:

- [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49147385209) — success.
- [Dependency Security Audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49147385076) — success.
- [Dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49147385150) — DEMO and LIVE jobs both successful.
- The new checksum-pinned migration drops legacy policies and hard-binds each SOC schema's RLS policy to its selected tenant; RLS is enabled and forced on seven SOC tables.
- The LIVE verifier confirmed the runtime role is not superuser, cannot create databases or roles, does not inherit another role and cannot bypass RLS. It checked 75 table privilege combinations and confirmed six forbidden operations fail.
- With the actual LIVE runtime role, a transaction that changed `app.soc_tenant` to DEMO still could not read the DEMO sentinel or insert a DEMO-tagged row into LIVE.
- A PostgreSQL custom-format dump was restored into a temporary scratch database. The source/restore table-count snapshot and audit-chain continuity snapshot matched; the dump was SHA-256 recorded. This is not an off-host backup, independent storage restore, PITR or disaster-recovery proof.
- After LIVE ingestion, PostgreSQL, MinIO, Redpanda, worker and API were restarted. The event survived, the content-addressed raw object's SHA-256 re-verified, the worker heartbeat recovered and `/live` returned HTTP 200. DEMO's complete integration job passed in the same run.

The evidence is recorded by [workflow run #49147385150](https://github.com/Shrulex/chain2wire-soc/actions/runs/49147385150). All CI databases, credentials, test PKI and Compose volumes were ephemeral and destroyed after each job.


## Post-merge Compose integration evidence — current main

The merge commit `75889cac4c018e304398e09e527381763b482d9f` passed [Dual-runtime Compose integration run #49161175556](https://github.com/Shrulex/chain2wire-soc/actions/runs/49161175556). Both jobs completed successfully:
- Interactive DEMO Postgres + S3-compatible object storage + Redpanda + API/worker + dashboard.
- LIVE JWT + PostgreSQL + S3-compatible object storage + Redpanda + worker + dashboard, including the new object-store backup/delete-marker/restore drill, PostgreSQL role/RLS/scratch restore and S3/Kafka cross-tenant isolation checks.

The associated PR #159 run [#49160897709](https://github.com/Shrulex/chain2wire-soc/actions/runs/49160897709) also passed both jobs and retained seven-day synthetic evidence artifacts. These tests run on ephemeral GitHub-hosted Linux runners; their data and credentials are destroyed after each job. The post-merge run demonstrates the same acceptance on the merged default-branch commit, not a hosted LIVE deployment or production certification.

## PR #158 DEMO security and PR #159 object-store recovery acceptance

### PR #158 — DEMO runtime grants, fixed-tenant RLS and reset

PR [#158](https://github.com/Shrulex/chain2wire-soc/pull/158) merged as `36cf12fe211a13054eaad07e9fcef5562a46e5dc`. Its exact-head [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49153104823), [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49153104900) and [full dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49153104822) passed. The live DEMO database acceptance checked 40 table privileges, seven forced-RLS tables and seven expected permission denials; a spoofed LIVE tenant context could not read, insert or delete the LIVE-labelled sentinel through the DEMO runtime role. The reset route required its distinct reset token, advanced the epoch, hid the prior run and removed six DEMO evidence objects. This is role/RLS/reset acceptance against the ephemeral Compose stack, not a substitute for external independent security review.

### PR #159 — LIVE S3-compatible backup and restore

PR [#159](https://github.com/Shrulex/chain2wire-soc/pull/159) merged as `75889cac4c018e304398e09e527381763b482d9f`. Its exact-head [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49160897783) reported **690 passed, 11 skipped, 1 warning**; the [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49160897707) and [full DEMO/LIVE Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49160897709) passed.

The LIVE integration created a 352-byte synthetic raw object with SHA-256 `0fb002dea7c757ece52ad6978524529643312d34ea0de21b994e9f4bb911beb3`. Using the restricted LIVE application identity, it copied the bytes into the separate evidence bucket and verified them. A temporary Silo administrator utility simulated logical loss by placing a versioned delete marker on the raw key. The restricted LIVE application identity then read the evidence copy, recreated the original canonical raw key and verified that the restored bytes, size and SHA-256 matched. The report confirmed `source_bytes_verified`, `backup_bytes_verified`, `restored_bytes_verified` and `application_role_restored_original_key`.

This proves an **in-cluster, same-object-store** recovery path under the tested local policy. It does not prove off-host backups, independent media/credentials, replication, object lock/WORM, PITR, region-loss recovery or full disaster recovery. The test used disposable synthetic data and an ephemeral Silo volume, which was destroyed after the run.


## Important claims boundary

Do not report production telemetry coverage, real-world detection precision/recall/FPR, malicious-code isolation, autonomous remediation, enterprise availability, HA or compliance certification. The system has no customer telemetry, no hosted durable database/object store/worker, no production identity provider configured, no independently audited LIVE benchmark corpus, no VM-grade hostile-code sandbox and no executing response adapters.

The zero-purchase constraint is preserved. No paid Render resources, managed database, worker, broker, object store, plan upgrades, payment method or paid runner were provisioned. The public Render DEMO must not receive LIVE telemetry.

## Remaining acceptance work

1. Perform cross-mode denial testing across the full broker/ACL, object-store, API/dashboard, simulator/reset and network boundaries, extending beyond the already verified PostgreSQL RLS controls.
2. PostgreSQL dependency outage/replay and LIVE duplicate-idempotency paths now pass in the exact-head [PR #161 dual-runtime Compose run](https://github.com/Shrulex/chain2wire-soc/actions/runs/49186159285). Remaining fault injection: broker and object-store outages, worker termination at arbitrary points, sustained backpressure, retry/replay under load and offset ordering over longer runs.
3. Validate remote PostgreSQL CA/hostname enforcement and production-specific grants/RLS using deployment identities.
4. Test off-host encrypted backups, object-store backup/restore, PITR and complete disaster recovery into an independent environment; preserve key custody and recovery-point evidence.
5. Validate a trusted external identity-provider JWT flow, including issuer, audience, tenant, role, expiry, not-before, JWKS/key rotation and revocation.
   - Operator procedure and required environment variables: [External OIDC identity provider runbook](OIDC_IDENTITY_PROVIDER_RUNBOOK.md).
6. Run browser-level DEMO/LIVE acceptance and independent security review.
7. Admit a licensed, authorised and independently labelled dataset before training or reporting detection metrics; preserve negative results and limitations.

**Go/no-go:** the merged codebase is suitable for continued research development and controlled lab validation. It is not approved for production use until the applicable gates above are demonstrated with reproducible evidence.


## PostgreSQL worker outage/replay acceptance — 14 December 2026

PR #161 is merged at `4cb6b3fcc254bd1adbe3474c351145d9e10d4e34`. Exact PR head `66d421887c474d5c8daabae258b52e641d988fa9` passed CPU/contract CI, dependency audit and the [full DEMO/LIVE Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49186159285). DEMO passed queued-scenario replay after the DEMO PostgreSQL dependency was stopped and restored; LIVE passed offset retention, PostgreSQL recovery, durable event persistence, worker heartbeat and a duplicate-upload idempotency assertion (exact same raw bytes/SHA-256 produced one event). The same run also completed the relevant S3, runtime-grant, fixed-tenant RLS, scratch-restore and cleanup checks.

The worker code now uses kafka-python's synchronous `commit()` and a `TopicPartition` object for seek. This acceptance closes only the named PostgreSQL-outage path on ephemeral Compose stacks. It is not a proof of arbitrary broker/object-store failure tolerance, production HA, independent off-host/PITR recovery or a production SLA.


## PR #165-era main checkpoint — 14 December 2026

At the PR #165 checkpoint, the main commit was `e0f0dae59248d3f1d8b5778798abce4698bff0f3`; this is historical context, not the current main baseline. PR #161 closes the named PostgreSQL outage/replay path for the disposable DEMO and LIVE Compose profiles; it does not test broker/object-store outage or sustained backpressure. PR #164/#165 add a bounded metadata profiler and compressed-input budget for OpTC feasibility work; they do not admit OpTC or create a detector metric. The PR #165 CPU and dependency runs are linked above. The production boundary remains unchanged: local single-node Compose is a controlled lab, the current Render services are read-only synthetic, and LIVE is NO-GO for customer/production traffic.

## PR #170 — worker offset fail-stop acceptance

The LIVE worker previously logged and continued when seeking back to a failed Kafka offset raised an exception. That could allow a later successful commit on the same partition to skip the unprocessed record. PR [#170](https://github.com/Shrulex/chain2wire-soc/pull/170) changes this to a fail-stop: it sets the worker's stop event and raises a fatal error if it cannot rewind, ensuring the process does not continue polling later messages.

Acceptance on exact head `3285585d8d81b0c38dc60a63bac18671385b7562`:
- [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49191797270): 715 passed, 11 skipped, 1 warning.
- [Dependency-security audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49191797226): passed.
- [Dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49191797273): DEMO and LIVE jobs passed.

The unit tests inject an object-store `ConnectionError` and an explicit seek failure; they verify the message is neither quarantined nor committed and that the worker does not poll a second queued record after an unsuccessful rewind. This is not an actual S3 outage test and does not establish arbitrary outage/backpressure tolerance. LIVE remains NO-GO until independent security, failure-injection, off-host recovery and real-data research gates are satisfied.

## Historical main reconciliation — 14 December 2026

**Main checkpoint on 14 December:** `c92721d578da6649502c603f1a4aa41aea31a586` (PR #200 merge; superseded by the 16 December baseline at the top of this file).

### PR #182/#183 — persistent LIVE JWT revocation

The LIVE verifier requires a non-empty `jti` and now checks persistent PostgreSQL revocation state for every protected JWT API operation. Revocation records store a namespaced SHA-256 fingerprint, not the raw identifier. An Admin-only `POST /v1/auth/revocations` records the revocation and hash-chain audit entry in one transaction; repeated revocation is idempotent. The retention window is 61 minutes to exceed the one-hour maximum token lifetime plus the verifier's 30-second clock-skew leeway. If PostgreSQL revocation state cannot be checked, protected API requests fail closed with HTTP 503.

PR #183 extended the disposable LIVE Compose integration to call this endpoint against the actual ephemeral PostgreSQL database. It tested non-Admin denial, Admin success, hash-only persistence, audit actions and chain verification, duplicate-revocation expiry stability, and the target token remaining denied after PostgreSQL/API restart. The exact-head [CPU run](https://github.com/Shrulex/chain2wire-soc/actions/runs/49318770738), [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49318770626) and [dual-runtime Compose run](https://github.com/Shrulex/chain2wire-soc/actions/runs/49318770761) passed. This revokes tokens only within this Chain2Wire LIVE API; it does not revoke tokens at an external identity provider or across other services.

### PR #184 — PostgreSQL backup encryption

The PostgreSQL backup and restore scripts now use age encryption by default. The dump stream is piped into encryption without writing a named plaintext archive; the ciphertext has a SHA-256 sidecar. Restore verifies the checksum and streams decryption into a single-transaction `pg_restore`. Plaintext mode requires explicit opt-ins and is only for disposable non-sensitive lab data.

The exact-head PR #184 CPU run reported **750 tests, 13 skipped, 1 warning**; its original real-age test skipped on that runner. Subsequent PRs #186 and #189 made real age crypto required and exercised actual age encryption/decryption/wrong-key rejection plus a real PostgreSQL scratch restore. The PR #191 age job also passed on its exact head.

**Remaining storage/DR gate:** PR #184 covers PostgreSQL dumps only. It does not back up SILO objects, broker offsets, secrets, PKI or configuration; automate off-host transfer; provide PITR, replication, WORM/object-lock or host-loss recovery. The private age identity must be separately protected. Operators still need a real age-key restore test and a complete independent recovery exercise.

**Other production blockers remain:** no configured external IdP/MFA lifecycle, no production TLS/ingress and HA service topology, no independent security review, no hostile-code microVM boundary, no admitted balanced independently label-audited dataset, and no real-world detector metrics. Render remains a read-only synthetic showcase. Production LIVE remains NO-GO.

The merged main commit `11963342ea6ea4882a8431db8bceed35f4902158` also passed post-merge [dual-runtime Compose integration run #49323395832](https://github.com/Shrulex/chain2wire-soc/actions/runs/49323395832); both DEMO and LIVE jobs passed the existing startup, ingestion, dashboard, runtime grant, tenant RLS, recovery and isolation checks on disposable runners.


## PR #191 — encrypted LIVE S3 object snapshot and additive restore — 15 December 2026

PR [#191](https://github.com/Shrulex/chain2wire-soc/pull/191) merged as `72f31823bcd1806361882c845bb4e609baaa21fa`. The implementation in `services/live/object_backup.py` backs up currently visible objects from the canonical LIVE raw and evidence SHA-256 prefixes. It streams S3 object bodies into TAR/gzip and through the real `age` executable without publishing a plaintext archive. It verifies source metadata, declared length and actual SHA-256; the output is a restrictive-permission encrypted archive plus SHA-256 sidecar. Restore checks the sidecar, age authentication, manifest schema, LIVE bucket/prefix/key relationships, member type/size and object digests before any writes, then restores additively and idempotently. Existing destination objects are re-read and verified; nothing is overwritten or deleted.

Exact-head validation:
- [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49388554269): passed, including mandatory real `age`/`age-keygen` encryption/decryption and wrong-key rejection.
- [Python and dashboard dependency-security audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49388554204): passed.
- [Dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49388554372): DEMO and LIVE passed. LIVE exercised snapshot, wrong-key preflight denial without destination writes, delete-marker simulation, matching-key additive restore and post-restore content verification with the application role.
- Post-merge [main dual-runtime run #49389567936](https://github.com/Shrulex/chain2wire-soc/actions/runs/49389567936): both runtime jobs passed.

The archive covers only objects visible at the time under the configured canonical raw/evidence prefixes. It does not export S3 version IDs or delete-marker history, recover objects already hidden by delete markers, back up Kafka offsets/secrets/PKI/configuration, or create off-host copies. The private age identity and archive must be copied to separately controlled storage by an operator; that copy/key custody has not been provisioned or exercised by this repository. The optional Compose helper is resource-capped and is not a scheduled backup service or a production DR system.

**Remaining storage/DR gate:** prove separate-host/account transfer, independent key custody, scheduled verification/retention, restore into a separate environment, PostgreSQL/object consistency, broker offset recovery, PITR and full host-loss exercise. No HA or production readiness is implied.


## PR #192 — shared DEMO/SOC worker offset fail-stop — 15 December 2026

PR [#192](https://github.com/Shrulex/chain2wire-soc/pull/192) merged to main as `9f5684171f1b67e444f865dbb810147b901d0b85`. The shared DEMO/SOC worker now sets its stop event and raises a fatal error if it cannot seek back to the failed Kafka offset. This prevents that worker process from polling later records after a failed rewind and potentially committing past the unprocessed record. The regression test verifies one poll, zero commits, one seek to the original offset and consumer closure.

Exact PR-head checks passed: [CPU/age cryptographic workflow](https://github.com/Shrulex/chain2wire-soc/actions/runs/49587178411), [dependency-security audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49587178541), and [dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49587178427), with both DEMO and LIVE jobs successful.

This is offset-safety behavior for the tested exception path, not broker HA. Redpanda service outage/recovery, partition rebalances/revocation, uncertain commit acknowledgements and sustained backpressure remain acceptance work.


## PR #195 — Redpanda stop/restart recovery in both modes — 16 December 2026

PR [#195](https://github.com/Shrulex/chain2wire-soc/pull/195) merged as `d6412ad6a539862ec50df2daa094ce5c17675631`. The Compose verifier queues a synthetic record, stops the selected mode's Redpanda service, verifies the event is not yet durable, restarts the broker and waits for its health check, then verifies DEMO pipeline completion or exactly-one LIVE persistence. Both workers reconnect without a container restart; DEMO remains DRY_RUN. Exact-head [CPU CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49698181158), [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49698181071) and [dual-runtime Compose](https://github.com/Shrulex/chain2wire-soc/actions/runs/49698181126) passed, with both mode jobs successful.

This is a controlled single-node broker interruption/reconnect test. It does not establish multi-broker HA, leader election, partition rebalances or production failure tolerance.

## PR #197 — ambiguous commit acknowledgement and idempotent replay — 16 December 2026

PR [#197](https://github.com/Shrulex/chain2wire-soc/pull/197) merged as `60e2954b0eabb4a010b557da342e9c1bcf83cc57`. Its unit test injects a timeout on the first Kafka commit call after repository persistence, rewinds the original partition/offset, redelivers the same record and verifies one durable event, one duplicate recognition and a successful retry commit. Exact-head [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49699369863), including age crypto, and [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49699370046) passed. The test uses a fake consumer; it does not claim exactly-once delivery or model a real broker crash.

## PR #198 — fault-injection cleanup after partial Docker actions — 16 December 2026

PR [#198](https://github.com/Shrulex/chain2wire-soc/pull/198) merged as `b33c10a85b04ae6b6d1882429785a6d356e1ada6`. The Compose helper compensates for pause/stop operations even when Docker returns an error after a partial side effect, and nested cleanup still attempts to unpause the worker if broker restoration fails. Tests cover partial pause and stop failures. Exact-head [CPU CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49699576710), [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49699576650) and [dual-runtime Compose](https://github.com/Shrulex/chain2wire-soc/actions/runs/49699576657) passed, both runtime jobs successful. This hardens CI fault-injection cleanup rather than production failover.


## PR #200 — consumer-group rebalance and offset replay — 16 December 2026

PR [#200](https://github.com/Shrulex/chain2wire-soc/pull/200) merged as `c92721d578da6649502c603f1a4aa41aea31a586`. A temporary second consumer joins the same mode-specific group using the existing worker mTLS identity and topic, obtains a strict subset of three partitions, consumes one of the queued test events without committing, then leaves. The original worker reclaims the group and drains the batch.

The DEMO artifact records partitions 0 and 1 assigned to the probe, zero probe commits, four completed scenario runs, all 15 expected records ingested once, no worker restart, and SOAR execution remained false. The LIVE artifact records the same 2/3 partition assignment, zero probe commits, all 24 expected event IDs persisted exactly once, and no worker restart.

Exact-head [CPU/age crypto CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49703393576), [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49703393552), and [dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49703393466) passed; both DEMO and LIVE jobs were successful.

This closes only the tested graceful second-member join/leave path. It does not establish multi-broker HA, leader election, repeated group churn, abrupt member loss during persistence, every partition-revocation timing or sustained backpressure.


## PR #203 — abrupt consumer-group member loss — 16 December 2026

PR [#203](https://github.com/Shrulex/chain2wire-soc/pull/203) extends the existing graceful second-member join/leave test with an ungraceful container SIGKILL after the temporary member consumes an expected record with auto-commit disabled and zero explicit commits. In both DEMO and LIVE, the original worker regains the partition and persists every event in a separate unique batch exactly once without restarting its own container.

Exact-head [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49711475473), [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49711475576) and [dual-runtime Compose](https://github.com/Shrulex/chain2wire-soc/actions/runs/49711475480) passed, including both mode jobs. This is a single abrupt member-loss scenario on the disposable single-node broker. It does not establish leader failover, repeated churn, arbitrary revocation timing or multi-broker HA.

## PR #204 — CI smoke-token log masking — 16 December 2026

PR [#204](https://github.com/Shrulex/chain2wire-soc/pull/204) masks generated random dashboard smoke bearer tokens before exporting them to later GitHub Actions steps. The exact CI job log was inspected: generated 64-character random tokens were redacted; only the pre-existing fixed test placeholder remained visible. This is CI credential hygiene, not a production identity or secrets-manager integration.

## PR #205 — worker backlog drain after pause — 16 December 2026

PR [#205](https://github.com/Shrulex/chain2wire-soc/pull/205) pauses the real DEMO or LIVE worker, queues two distinct synthetic event bursts through the respective API path, verifies that those IDs are not durable while the worker is paused, then unpauses and requires every ID to persist exactly once within a bounded timeout. It records observed pause time, drain time and records/second, and fails if the worker container restarts. Cleanup attempts unpause even if the pause command reports an error or the held-state assertion fails.

Exact-head [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49713068154), [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49713068180) and [dual-runtime Compose](https://github.com/Shrulex/chain2wire-soc/actions/runs/49713068309) passed both DEMO and LIVE. The rate is a bounded single-node CI observation—not a Kafka consumer-lag metric, production throughput SLA, sustained-load or HA result.

## PR #206 — evidence-backed dataset admission schema — 16 December 2026

PR [#206](https://github.com/Shrulex/chain2wire-soc/pull/206) upgrades generic benchmark/training manifests to schema 2.0.0. It requires a licence review matching the top-level licence, explicit allowed-use permissions, timezone-aware review time and HTTPS evidence URL/digest; label provenance must define positive, negative and unknown labels, name two distinct independent reviewers, state the agreement metric and predeclared threshold, and retain a hashed evidence reference. Training is blocked unless the licence review includes `training`; evaluation requires `evaluation`. Generic and real-telemetry evaluation reports preserve review metadata.

Exact-head [CPU/contract and mandatory real-age CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49714754150) and [Python/dashboard dependency audits](https://github.com/Shrulex/chain2wire-soc/actions/runs/49714754171) passed. The validator checks schema/scope/timezone/evidence URL and digest syntax; it does not independently fetch/hash evidence, authenticate reviewer identity or make a legal determination. No dataset was admitted or model trained by this PR.


## Late-context correlation and restart durability acceptance — 22 December 2026

**Verified commit:** `72a9d12713bb3f635b7085d30e49aef4539370e5`  
**Pull request:** [#230 — Zeek and supply-chain context end to end](https://github.com/Shrulex/chain2wire-soc/pull/230)  
**Full dual-runtime acceptance:** [GitHub Actions run 51085905695](https://github.com/Shrulex/chain2wire-soc/actions/runs/51085905695) — completed successfully.

The LIVE Compose acceptance now exercises a real worker-backed investigation rather than checking only service health:

- Ingest code and encrypted-flow alerts and create one incident.
- Attach a typed build event sharing an explicit commit identifier.
- Ingest a Suricata EVE telemetry record and a Zeek `conn.log` record through the telemetry API.
- Persist a bounded endpoint/time association with matched candidate IDs; preserve ambiguity rather than manufacturing a causal edge.
- Re-analyze late context into the existing incident without changing its incident ID or creating a duplicate case.
- Retrieve all five evidence types and the contextual association from incident detail.
- Restart PostgreSQL, MinIO, Redpanda, the worker and API; verify the original event, incident, association and evidence links remain available.
- Verify LIVE backup/restore, encrypted bucket snapshot, fixed-tenant RLS, runtime grants, dashboard access, S3 prefix isolation and Kafka ACL isolation.

The same workflow completed the interactive DEMO profile. The commit also passed the repository CI, dependency security audit, public telemetry smoke, CISA KEV compatibility, malicious-package compatibility and OpenSSF dataset-admission checks.

### Interpretation and deployment boundary

- Endpoint/time matching between telemetry and Zeek is **contextual evidence**, not a causal provenance edge, execution proof or detector verdict. Only explicit identifiers can support deterministic provenance links.
- The context API accepts typed pull-request, build and Zeek records; identifiers are bounded and reject control characters. Stable event IDs support idempotent retries.
- The hosted Render Free API/dashboard remain a **read-only showcase**. The successful LIVE Compose run is not evidence that a public LIVE data plane has been deployed to Render.
- No paid services, billing changes or new hosted infrastructure were used. A real production deployment still requires an appropriately provisioned private data plane, organization-specific identity/secrets, operational monitoring, incident-response procedures and an independent security review.
- Integration acceptance proves the tested execution paths and isolation controls; it does not establish detector accuracy, GNN generalization, dataset representativeness or research-effectiveness claims. Those require separate licensed-dataset admission, leakage-controlled evaluation and reported baselines.



## Final-lap acceptance register — 22 December 2026

The merged-main dual-runtime gate is now green: [run #51117885485](https://github.com/Shrulex/chain2wire-soc/actions/runs/51117885485), commit `349c730a6ff8ad78839d8a70108686778b282fff`. Both Render Free services deployed the same commit successfully. This closes the previously pending post-merge acceptance and deployment-version alignment gates; it does not close production LIVE readiness.

| Final gate | Evidence required before green | Current state |
|---|---|---|
| Core DEMO/LIVE integration | Repeatable post-merge full Compose run with both jobs passing | **PASS** — run #51117885485 |
| Public showcase deployment | API and dashboard deploy events point to the accepted main SHA and finish successfully | **PASS** — both Render deployments are live on `349c730` |
| Input and correlation hardening | Valid/invalid/partial/oversized/duplicate/conflicting input tests; causal/contextual boundary tests | **PARTIAL** — core parser, bounds, stable-ID, ambiguity and late-context tests pass; complete adversarial matrix remains to be executed |
| Recovery and resilience | Repeated worker/database/object-store/broker interruption, restart, replay and rebalance tests | **PARTIAL** — bounded CI scenarios pass; sustained load, repeated rebalance churn and multi-broker failover remain unproven |
| Browser-level workflow | Authenticated UI import, incident enrichment, case update and denial paths tested in browser automation | **OPEN** — HTTP/API and build checks are not equivalent to browser E2E |
| Real-data experiment readiness | Licensed dataset admitted with verified hashes/labels, reproducible preprocessing, leakage-controlled splits and baseline runner | **PARTIAL** — CAM-LDS and THEIA public-data baselines are reproducible; no trained Chain2Wire graph/GNN checkpoint, balanced independent benign corpus or production effectiveness evidence is admitted |
| Research effectiveness | Reproducible baseline/ablation metrics and uncertainty intervals on eligible data | **OPEN** — synthetic mechanism tests only; no real-world detection claim |
| Off-host DR | Independently administered destination, independent key custody, off-host transfer and separate-host restore | **OPEN** — publisher contract/fake-S3 tests do not prove real DR |
| High availability | Multi-broker replication, leader failover and sustained workload evidence | **OPEN** — single-node lab/CI broker only |
| Independent security review | External threat model, penetration test and remediation evidence | **OPEN** |
| Production LIVE release | All required security, DR, HA, identity, monitoring, SLO and data-evaluation gates pass | **NO-GO** |

### Final-lap testing sequence

1. Run the Python contract/unit/security suite, dashboard lint/typecheck/build and dependency audits against the accepted main commit.
2. Run the DEMO and LIVE Compose integration independently and together; retain artifacts and verify their JSON summaries, not just job conclusions.
3. Execute negative-input, duplicate/replay, identifier-conflict, malformed Zeek, oversize, timestamp-quality, ambiguity, NAT/clock-skew and cross-tenant denial tests.
4. Execute recovery/fault tests for database, object store, broker and worker, including repeated restart/rebalance and bounded backlog drain. Record at-least-once semantics accurately.
5. Add browser E2E for login/token handling, upload, incident context refresh, case workflow, denied actions and error states.
6. Run dataset admission checks before any training/evaluation; verify licence, SHA-256, labels, group identity, time order and split leakage. Do not infer benign labels from unlabelled data.
7. Run and report isolated baselines and ablations: rule-only, provenance-only, context-only, provenance+context, I-C-J stages and graph model only if a valid dataset is admitted. Include macro/per-class precision/recall/F1, PR-AUC, FPR, calibration, uncertainty and latency where supported.
8. Re-run the full acceptance matrix after fixes and update this register with exact workflow, commit, artifact and deployment references.

No production-ready or 100%-complete claim is permitted while any production gate above remains open. The zero-purchase constraint remains in force; no paid infrastructure should be provisioned as a shortcut.


## 24 December 2026 release-candidate refresh

- PR #282 merged after DEMO and LIVE both passed [run #51554282256](https://github.com/Shrulex/chain2wire-soc/actions/runs/51554282256).
- PR #283 merged temporal GraphSAGE/CESNET calibration as main `319c11758ec781ccc3a15f850c2b360be645c96d`; main CI #51563850083, security #51563850145 and R1 evaluation #51563850050 passed.
- R1 calibration: frozen GraphSAGE CESNET benign FPR 78.8984%; W44–W46 validation-only threshold calibration gave 4.8193% on untouched W47. CESNET has no attack labels; the graph is not cross-layer provenance.
- R3 current reproduction [#51565320648](https://github.com/Shrulex/chain2wire-soc/actions/runs/51565320648) confirms 33-row/9-repository Bastet test: TF-IDF macro-F1 .3624, text-only LLM .1133, ICJ .0370; fixed Judge predicts Access Control 32/33.
- R4 [#51561906477](https://github.com/Shrulex/chain2wire-soc/actions/runs/51561906477): causal median first classifier-alert delay 234.93s, p95 955.57s; TTA did not improve frozen recall/FPR and confidence-only pseudo-labeling admitted malicious updates.
- R2 remains blocked: four mechanism rows reuse two Forge and two package executions; no independent non-circular labels or valid grouped inference.
- PR #292 exact-head LIVE mixed-load run #51578937027 passed a 600.02-second profile: 9,600 writes, 1,928 overview reads, 11,528 HTTP requests, zero dropped iterations, zero failed requests, p95 46.99 ms, p99 169.24 ms; all 9,600 accepted writes persisted after a worker restart, with a 0.0083-second measured post-run drain wait. This is a one-host synthetic CI workload, not a production SLO.
- PR #292 exact-head Redpanda HA run #51578937045 passed: 900/900 acknowledged records recovered, no missing or duplicate acknowledged IDs, broker recovery 6.39 seconds, backlog drain 2.24 seconds. One timed-out quorum-loss probe remained explicitly ambiguous. All three brokers shared one Docker host; this is not multi-host HA.
- PR #292 exact-head clean-clone run #51578936444 passed 940 tests, skipped 15, one warning; `git fsck`, dependency lock installation, synthetic drift smoke and dataset-manifest structural audit passed. The audit covered 27 manifest rows / 6 admitted rows but did not download and re-hash external archives or independently verify rights.
- PR #292 exact-head TLS run #51578936614 passed local Caddy internal-CA, dashboard/API route and security-header acceptance. This does not provision production DNS or a publicly trusted certificate.
- Production LIVE remains NO-GO. Local/CI acceptance cannot substitute for an independently administered offsite target/key custody, external identity/TLS sign-off, third-party penetration review or multi-host fault-domain test.


### Self-hosted TLS profile added to the release candidate

PR #292 candidate adds a loopback-only Caddy TLS reverse proxy for the local LIVE profile, with an internal development CA, dashboard/API routes, security headers, root-CA export/verification scripts and an isolated CI TLS smoke. See [TLS reverse-proxy runbook](TLS_REVERSE_PROXY_RUNBOOK.md). This closes the self-hostable local TLS configuration task only; it does not satisfy production DNS/CA, deployment OIDC/JWKS, secret custody/rotation or external monitoring sign-off. Exact workflow evidence is pending on the final candidate head.

## Render hosted-service observation — 2 January 2027

Read-only inspection of the connected Render workspace found two Chain2Wire services:

| Service | Plan / region | Branch / auto-deploy | Health-check path | Latest live deployment |
|---|---|---|---|---|
| [Dashboard](https://chain2wire-soc-dashboard-y299.onrender.com) | Free / Singapore | main / checksPass | /api/health | b5b215f02df3486af704369d40ba4e5261da12ab |
| [API](https://chain2wire-soc-api-y299.onrender.com) | Free / Singapore | main / checksPass | /healthz | b5b215f02df3486af704369d40ba4e5261da12ab |

Both are one-instance public web services with an IP allow-list of 0.0.0.0/0. The latest Render deployment for each was marked live. GitHub's compare API shows the deployed b5b215f commit is the direct parent of audited main ec02b28 and that the single intervening PR #387 commit changed documentation files only. The deployed application code therefore matches the code tree at that audited main snapshot, even though the deployment SHA itself is b5b215f.

Render returned two sparse CPU/memory sample points around 20:40Z and 20:45Z on 1 January 2027; it returned no HTTP request-count, HTTP latency or instance-count series in that query. The WARN/ERROR application-log query over its returned seven-day window contained no entries. These empty/absent series do not demonstrate alert delivery, complete telemetry coverage, absence of incidents, SLO attainment or tested incident response. No service settings, environment variables, deployments or infrastructure were changed during this inspection.

**Acceptance interpretation:** this confirms a live free-tier showcase deployment and configured platform health-check paths. It does not close C2 production identity/key governance, C4 monitoring/alert/SLO acceptance or C5 authenticated browser/RBAC/tenant/revocation acceptance. The public services remain a showcase, not evidence of production approval.