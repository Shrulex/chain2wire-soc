# Chain2Wire-SOC — final project status and verdict

**Assessment date:** 30 December 2026  
**Repository:** https://github.com/Shrulex/chain2wire-soc  
**Repository visibility:** public  
**Audited main SHA:** 9cb2db493f14fdb93ff1a53d33a380693114c9b9  
**Latest published prerelease:** [v1.0.0-rc.7](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.7)  
**RC.7 tag object:** `93ce571d352bfba5ab1efea069d11b327679f56d` (annotated, unsigned); target commit is the exact main SHA above. RC.6 remains unchanged and immutable.  
**Open PRs at last verified release gate:** 0.  
**Release gate:** [run #52756511654](https://github.com/Shrulex/chain2wire-soc/actions/runs/52756511654) completed successfully.

## Executive verdict

Chain2Wire-SOC is a substantial research/lab SOC platform with a dual DEMO/LIVE runtime, telemetry ingestion and normalization, durable evidence processing, identity and tenant controls, deterministic-verification/provenance components, graph-learning and adaptation evaluation harnesses, an investigation/triage pipeline, API/dashboard surfaces, and extensive automated integration and release checks.

**Engineering/lab release status: RC.7 published; exact-main release gate passed.** The 15 mandatory workflows passed on the exact RC.7 target SHA. This is strong repository-executable CI evidence, not proof of production certification or research-hypothesis success.

**Research status: incomplete.** R1 and R2 remain blocked by independent data/ground-truth requirements. R3 remains a negative ICJ result. R4 shows no detection lift and remains quarantined from LIVE scoring. The GraphSAGE transfer experiment does not demonstrate a graph advantage.

**Production LIVE remains **NO-GO**.** Independent security testing, external identity and secrets governance, off-site disaster recovery and key custody, multi-host/multi-zone validation, authenticated LIVE acceptance, and operator sign-off remain outstanding.

Do not describe the entire project as 100% complete, claim the central hypothesis is proven, or call RC.7 production certified.

## Exact-main engineering and release evidence

**15/15 workflows successful, 0 failed, 0 in progress** on main SHA `9cb2db493f14fdb93ff1a53d33a380693114c9b9`:

| Workflow | Run |
|---|---:|
| Core CI | [#52752418966](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418966) |
| Dependency Security Audit | [#52752418912](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418912) |
| DEMO + LIVE Compose Integration | [#52752419031](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752419031) |
| Keycloak OIDC/RBAC | [#52752419073](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752419073) |
| Clean-clone release reproducibility | [#52752419120](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752419120) |
| CISA KEV compatibility | [#52752418878](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418878) |
| Kubernetes LIVE manifest validation | [#52752418917](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418917) |
| Local LIVE TLS reverse-proxy acceptance | [#52752419057](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752419057) |
| Optional GNN model tests | [#52752418991](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418991) |
| Deterministic verification provenance ablation | [#52752418894](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418894) |
| Encrypted PostgreSQL backup/cross-runner restore | [#52752419002](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752419002) |
| TQH-C2 held-out TTA evaluation | [#52752418932](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418932) |
| Three-broker Redpanda HA/failover | [#52752418902](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418902) |
| Bastet real-data ICJ evaluation | [#52752418903](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418903) |
| TQH-C2 held-out GraphSAGE evaluation | [#52752418940](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418940) |

The release workflow [#52756511654](https://github.com/Shrulex/chain2wire-soc/actions/runs/52756511654) then completed successfully and published RC.7. The release workflow enforces a same-SHA gate, no open PRs, and successful required main-push workflows. The RC.7 annotated tag is unsigned; no cryptographic signature is claimed.

### Engineering scope

- DEMO and LIVE compose/runtime separation, with Redpanda transport and telemetry normalization.
- Durable event/evidence persistence and idempotent processing. Delivery is at-least-once with idempotent persistence; do not describe it as exactly-once delivery.
- ICJ investigation/triage flow and provenance/evidence correlation.
- Keycloak OIDC/RBAC and tenant-aware controls, PostgreSQL-backed LIVE TTA quarantine/audit/rollback controls.
- API and dashboard surfaces, Kubernetes manifest validation, local TLS reverse-proxy tests.
- GNN and TTA experiment harnesses, reproducibility checks, dependency/security workflows, encrypted backup/restore tests.
- The public Render showcase is read-only and does not constitute authenticated LIVE production acceptance.

The CI results are bounded automated lab evidence. Local TLS and Kubernetes schema checks do not prove external certificates, production identity governance, multi-zone resilience, independent DR custody, or production SLOs.

## Research status and findings

### R1 — adapter verified; paired experiment BLOCKED_EXTERNAL (NOT_ADMITTED)

Dataset DOI record: [Zenodo 23884315](https://doi.org/10.5281/zenodo.23884315). Archive SHA-256: `b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893`; appendix SHA-256: `c902ee217740b22fe269880f4a82540b52da8e3a4383777905eadcaa85daf526`.

The publisher reports 593,729 normalized records and 2,919 unique manually verified positive IOC-labelled references across seven scenarios. The separate step-event case exports contain 82,094 rows and cover SC1/SC2/SC4. All 82,094 `source_file` references resolve to one archive member, but raw source-line identifiers are absent; exact step-event-to-IOC-line linkage is therefore unproven.

The source-line audit records 2,152 IOC_POSITIVE literal matches, 685 non-literal UNKNOWN, 4 blank UNKNOWN and 78 Parquet UNKNOWN offsets. UNKNOWN is not benign. No independently labelled benign event cohort is established. Attack-window reduction is only a proxy, not ground truth. Consequently, no event-level detector metric, FPR or lift is claimed; specificity and detector accuracy are also not estimable. Runtime telemetry graph edges do not establish PR/build/container provenance.

### R2 — BLOCKED_EXTERNAL / NOT_ADMITTED

The current four-case mechanism evidence reuses two Forge and two package execution pairs; labels are derived from verifier evidence. This is circular and is not an independent accuracy evaluation. Required evidence includes genuinely distinct vulnerable and benign execution groups, blinded independent reviewers who cannot see verifier predictions, frozen group splits, and custodian attestation. No independent verifier-accuracy claim is justified.

### R3 — NEGATIVE_RESULT_VERIFIED (Bastet / ICJ)

The latest exact-main four-fold repository-disjoint evaluation [#52752418903](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418903) scored 166 eligible findings from 42 repository groups. TF-IDF macro-F1 was **0.2815467** (100% coverage); text-only Qwen 0.5B macro-F1 was **0.0895319** (98.19% coverage); calibrated ICJ Judge macro-F1 was **0.0000**, with **0% coverage** and **100% human review** (all 166 abstained). Raw Judge prompt-order diagnostics were **0.0707885** forward (99.40% coverage) and **0.1146502** reverse (96.39% coverage). The calibration gate required at least 10 stable validation predictions and a Wilson 95% lower precision bound of 0.70; no fold met the gate.

The exact-main artifact ZIP SHA-256 is `bb17192e4787a5193257638b13df83886f03d1239eed5dcb2475ddcd458a5e3a`; embedded report SHA-256 is `e5faae91dc8470a048436bf8870b2a1d94d0076c651227f477a6ee8a9c1931dd`. [Download the Bastet artifact](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418903/artifacts/18242513034).

This is vulnerability-finding taxonomy classification, not end-to-end SOC incident triage. The downloaded CSV has 572 tag-labelled rows versus 849 reported by the paper and lacks row-level reviewer identity/status metadata. Repository-group splits are disjoint and test folds are not used for training or model selection. The result is negative: ICJ does not outperform TF-IDF and provides no demonstrated reduction in human review workload.

### R4 — NEGATIVE_RESULT_VERIFIED (TTA); keep quarantined

The held-out TQH-C2 evaluation [#52752418932](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418932) covered 11,528 flows and reported recall 2.2912%, FPR 1.3384%, precision 26.01%, F1 0.0421 and median alert delay 234.93 seconds (P95 955.57 seconds). Confidence-only acceptance admitted malicious updates in poisoning tests. Keep TTA disconnected from LIVE scoring, with `tta_adapted=false`, until an independently validated checkpoint, exact feature/normalization contract, attack-family evaluation, and controlled efficacy/rollback tests exist.

### GraphSAGE transfer

The held-out GraphSAGE evaluation [#52752418940](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418940) reported benign FPR 78.8984% for the frozen model, 4.8193% after validation-only calibration, and 4.8143% for edge-logistic. Calibration is not provenance lift; no graph advantage is demonstrated. CESNET-QUIC22 is a benign background/chronological drift cohort and cannot establish attack recall without separately labelled attack families.

## Production acceptance — NO-GO

The following remain external operational gates and are not satisfied by repository CI:

1. Independently administered off-site encrypted backups, tested retention, offline key custody, and host-loss RPO/RTO.
2. Separate-host restore and multi-host/multi-zone Kubernetes and Redpanda failover.
3. External identity provider, production DNS, TLS certificates, and secrets lifecycle.
4. Independent penetration test, remediation, and retest, plus privacy/PII review.
5. Authenticated LIVE browser acceptance.
6. Monitoring/SLO ownership, incident-response process, and operator sign-off.
7. Academic supervisor/final review and independent ground-truth adjudication.

No paid infrastructure or billing changes are assumed. Render Free remains the constraint for any showcase deployment.

## Final completion classification

| Scope | Verdict |
|---|---|
| RC.7 engineering/lab release gate | **PASS** — exact-main 15/15 mandatory workflows and release gate passed |
| Repository-executable engineering | **Strongly implemented; not a production certification** |
| R1 independent provenance efficacy | **OPEN / BLOCKED_EXTERNAL** |
| R2 independent verifier accuracy | **OPEN / BLOCKED_EXTERNAL** |
| R3 ICJ autonomous triage efficacy | **NEGATIVE RESULT** |
| R4 TTA detection lift | **NOT DEMONSTRATED; quarantined** |
| GraphSAGE advantage | **NOT DEMONSTRATED** |
| Production LIVE | **NO-GO** |
| Whole project 100% complete | **NO** |

## Historical snapshots

Earlier sections and documents may refer to RC.6, earlier main SHAs, and older workflow run IDs. Those are historical audit records only and are superseded by the RC.7 exact-main snapshot at the top of this document. RC.6 remains immutable. The current release notes are [docs/release/V1.0.0_RC_NOTES.md](release/V1.0.0_RC_NOTES.md).

### Clean-clone reproducibility artifact

The exact-main clean-clone run [#52752419120](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752419120) passed its independent clone, exact-SHA checkout, clean Git state, `git fsck`, locked Python 3.11 installation, complete CPU/mock pytest suite, synthetic drift smoke and dataset-manifest structural audit. Artifact ZIP SHA-256: `692bfa41af36a5d36f36a7740218dcc540d1d22f7e2b92c00448be064ea4e141` ([artifact #18241337703](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752419120/artifacts/18241337703)). The manifest audit checks declared metadata and hashes but does not independently download/re-hash external dataset archives.
