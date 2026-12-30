# Chain2Wire-SOC — final project status and verdict

## Immutable release snapshot — RC.7 (30 December 2026)

**Audited main SHA:** 9cb2db493f14fdb93ff1a53d33a380693114c9b9.  
**Immutable release:** [v1.0.0-rc.7](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.7).  
**Annotated tag object:** `93ce571d352bfba5ab1efea069d11b327679f56d` (unsigned), targeting the exact audited SHA.  
**Repository visibility:** public. **Open PRs:** 0 at the RC.7 release-gate evaluation; later post-release research/documentation PRs are tracked in the machine-readable ledger.  
**Release gate:** [run #52756511654](https://github.com/Shrulex/chain2wire-soc/actions/runs/52756511654).  
**15/15 workflows successful, 0 failed, 0 in progress** on the exact RC.7 target SHA.

| Acceptance workflow | Exact-SHA run |
|---|---:|
| Core CI | [#52752418966](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418966) |
| Dependency Security Audit | [#52752418912](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418912) |
| DEMO + LIVE Compose Integration | [#52752419031](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752419031) |
| Keycloak OIDC/RBAC | [#52752419073](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752419073) |
| Clean-clone reproducibility | [#52752419120](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752419120) |
| CISA KEV compatibility | [#52752418878](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418878) |
| Kubernetes LIVE manifest validation | [#52752418917](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418917) |
| Local LIVE TLS reverse proxy | [#52752419057](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752419057) |
| Optional GNN tests | [#52752418991](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418991) |
| Deterministic verification ablation | [#52752418894](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418894) |
| Encrypted PostgreSQL backup/restore | [#52752419002](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752419002) |
| TQH-C2 TTA evaluation | [#52752418932](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418932) |
| Three-broker Redpanda HA/failover | [#52752418902](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418902) |
| Bastet ICJ evaluation | [#52752418903](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418903) |
| TQH-C2 GraphSAGE evaluation | [#52752418940](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418940) |

## Current main and release-ledger reconciliation

**Current main SHA at this report revision:** `79394c84d248cdec135dbcef303685445c9900d4` (PR #354). PR #354 adds a class-stratified paired group bootstrap for R2; its exact-head CI passed before merge.

The push-triggered matrix on `79394c84` exposed one CPU contract failure: the immutable RC.7 ledger's post-snapshot PR allowlist did not yet include the then-open post-release PRs. The failure is a stale ledger metadata assertion, not a research metric or application-code regression. This documentation update reconciles the ledger with the post-release PR set. The exact-main push gate must be rerun after this PR merges; do not call `79394c84` fully green.

## Research findings and claim boundaries

### R1 — SynthChain v4 event lineage

Pinned archive SHA-256: `b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893`.

The exact-field feasibility audit processed all 82,094 publisher step-event rows and resolved their source-file paths to archive members. It found 2,619 unique candidate raw-record links (3.1902%) with zero reverse collisions; 77,157 rows had no exact candidate, 2,312 lacked sufficient shared identifiers and six `auth.log` rows remained unsupported. All 2,619 candidates are SC4 `OUTBOUND_CONN` step rows linked to Zeek DNS/HTTP/file records; no AUTH, INSTALL, DOWNLOAD or EXFIL step row was linked. A shared-precision fallback (truncation only, no rounding) requiring the complete five-field network tuple recovered no additional unique links; no exact candidate was found for the 74,257 Suricata `eve.json`-referencing rows.

A hash-only review packet is generated with up to 100 candidate links and 100 unresolved rows for two independent reviewers. Candidate links are not yet independently adjudicated. R1 remains **PARTIAL / NOT ADMITTED**; the paired graph/tabular experiment is not admitted, and no event-level FPR, specificity or detection lift is claimed.

### R2 — deterministic verification

The four-case mechanism corpus reuses two Forge and two package execution pairs, with labels derived from verifier evidence. It is not an independent effectiveness benchmark. PR #354 implements class-stratified cluster bootstrap, preserves the observed malicious/benign group counts and reuses identical resampled groups across all arms; exact-head tests passed.

Public alternatives screened include Datadog's manually triaged but positive-only package set, Backstabber's historical positive-only package set, SmartBugs Curated, SmartBugs CGT's source-level positive/negative assessments and HORUS historical-chain analysis. None is a drop-in source of independent Foundry/host execution groups with labels for this verifier.

R2 remains **BLOCKED_EXTERNAL / NOT ADMITTED** pending independent execution groups, non-circular label evidence, two blinded reviewers, adjudication and custodian attestation.

### R3 — ICJ triage: negative result preserved

Bastet includes 166 findings across 42 repository groups.

| Method | Macro-F1 | Group-bootstrap 95% CI |
|---|---:|---:|
| TF-IDF + LinearSVC | 0.2815467 | 0.2290640–0.3392886 |
| Text-only Qwen 0.5B | 0.0895319 | 0.0484094–0.1299752 |
| Calibrated ICJ Judge | 0.0000000 | 0–0 |

ICJ coverage is 0%; all 166 findings were referred for human review. Stable validation precision across folds was 0.2222–0.4286; Wilson lower bounds were 0.0632–0.1582, below the frozen 0.70 acceptance target. Prompt-order Macro-F1 was 0.0707885 forward and 0.1146502 reverse; only 50/166 predictions were order-stable. This is selected vulnerability-finding taxonomy classification, not end-to-end SOC incident triage.

**R3 verdict: NEGATIVE.** Do not lower the acceptance gate or tune on the held-out test set to force coverage.

### R4 — test-time adaptation: no improvement

On 11,528 held-out TQH-C2 flows, recall was 2.2912%, FPR 1.3384%, precision 26.01% and F1 0.0421; median alert delay was 234.93 s and P95 955.57 s. Frozen, pseudo-label-gated and quarantine-without-review metrics were identical. Pseudo-label stress accepted three attack updates. Durable quarantine staged 23 candidates and applied zero without authenticated reviewer approval.

**R4 verdict: NEGATIVE / SAFETY CONTROL PRESERVED.** TTA remains disabled from scorer use.

### GraphSAGE transfer

On 80,013 benign CESNET-QUIC22 flows, frozen GraphSAGE FPR was 78.8984% versus 8.0074% for frozen edge-logistic. After temporal calibration, held-out-week FPR was 4.8193% for GraphSAGE and 4.8143% for edge-logistic. Day-bootstrap intervals overlap. CESNET is benign-only in this evaluation; attack recall is not estimable. No graph advantage is demonstrated.

## Production verdict

**Production LIVE remains NO-GO.** Independent penetration testing and retest, PII/privacy review, external identity/DNS/TLS/secrets governance, separately administered off-host disaster recovery and offline key custody, multi-host/multi-zone SLO validation, authenticated LIVE browser acceptance and operator sign-off remain external gates.

## Completion verdict

RC.7 is a successful immutable research/lab candidate, not production certification. The engineering platform and bounded lab acceptance are substantial, but the central cross-layer provenance-plus-verifier hypothesis is **not established**. R1 and R2 remain scientifically incomplete; R3 and R4 negative findings are preserved.

## Reproduction

```bash
git clone https://github.com/Shrulex/chain2wire-soc.git
cd chain2wire-soc
git checkout v1.0.0-rc.7
git rev-parse HEAD
# expected: 9cb2db493f14fdb93ff1a53d33a380693114c9b9
git cat-file -t v1.0.0-rc.7
# expected: tag
python -m pip install -r requirements/ci-py311-linux.lock
pytest -q
```

A clean-clone test does not automatically acquire all external datasets or rerun every research experiment. Dataset acquisition, licensing, split manifests and experiment commands are documented under `docs/research/`.


## Track B supporting evidence

- [Research manuscript](RESEARCH_MANUSCRIPT.md)
- [R1 bounded lineage protocol and review packet specification](research/R1_SYNTHCHAIN_V4_BOUNDED_ABLATION_PROTOCOL.md)
- [R2 independent adjudication protocol](research/R2_INDEPENDENT_ADJUDICATION_PROTOCOL.md)
- [R2 external dataset screening](research/R2_EXTERNAL_DATASET_SCREENING.md)
- [Track B evidence closeout](research/TRACK_B_RESEARCH_COMPLETION_STATUS_2026-12-30.md)
- [R1 exact-lineage audit and blinded review packet workflow run #52768558444](https://github.com/Shrulex/chain2wire-soc/actions/runs/52768558444)
