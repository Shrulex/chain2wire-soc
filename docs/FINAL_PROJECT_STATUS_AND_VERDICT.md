# Chain2Wire-SOC — final project status and verdict

## Authoritative release snapshot — 30 December 2026

**Immutable release:** [v1.0.0-rc.7](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.7)  
**Exact tag target:** `9cb2db493f14fdb93ff1a53d33a380693114c9b9`  
**Annotated tag object:** `93ce571d352bfba5ab1efea069d11b327679f56d` (unsigned).  
**Release class:** research/lab prerelease only; not production certification, peer review, or proof of the central hypothesis.

All 15 mandatory workflows completed successfully on the exact RC.7 target SHA. The release gate is [run #52756511654](https://github.com/Shrulex/chain2wire-soc/actions/runs/52756511654). The matrix below links to the individual exact-SHA runs.

| Acceptance workflow | Exact-main run |
|---|---:|
| Core CI | [#52752418966](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418966) |
| Dependency Security Audit | [#52752418912](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418912) |
| DEMO + LIVE Compose Integration | [#52752419031](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752419031) |
| Keycloak OIDC/RBAC | [#52752419073](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752419073) |
| Clean-clone reproducibility | [#52752419120](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752419120) |
| CISA KEV compatibility | [#52752418878](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418878) |
| Kubernetes LIVE manifest validation | [#52752418917](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418917) |
| Local LIVE TLS reverse proxy | [#52752419057](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752419057) |
| Optional GNN model tests | [#52752418991](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418991) |
| Deterministic verification ablation | [#52752418894](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418894) |
| Encrypted PostgreSQL backup/restore | [#52752419002](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752419002) |
| TQH-C2 TTA evaluation | [#52752418932](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418932) |
| Three-broker Redpanda HA/failover | [#52752418902](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418902) |
| Bastet ICJ evaluation | [#52752418903](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418903) |
| TQH-C2 GraphSAGE evaluation | [#52752418940](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418940) |

## Research findings and claim boundaries

### R1 — SynthChain v4 lineage

The publisher reports 593,729 normalized records and 2,919 manually verified positive IOC references across seven scenarios. The exported 82,094 step-event rows resolve to archive source members, but the exports do not contain source-line identifiers. The byte-level audit found 2,152 literal IOC matches, 685 non-literal UNKNOWN, four blank UNKNOWN and 78 Parquet/binary UNKNOWN offsets. UNKNOWN is not benign. Dataset admission and the paired graph/tabular experiment remain **BLOCKED_EXTERNAL / NOT_ADMITTED**. No event-level FPR, specificity, accuracy or provenance lift is claimed.

### R2 — deterministic verification

The existing four-case corpus reuses two Forge and two package execution pairs; labels are derived from verifier evidence. It is a mechanism test, not independent accuracy evaluation. Distinct vulnerable and benign execution groups, blinded independent adjudication and custodian attestation remain outstanding. R2 is **BLOCKED_EXTERNAL / NOT_ADMITTED**.

### R3 — ICJ triage

The four-fold repo-disjoint Bastet evaluation includes 166 findings from 42 repository groups. Calibrated ICJ macro-F1 was 0.0000, coverage 0%, and human review 100%; all 166 findings abstained. TF-IDF macro-F1 was 0.2815467 and Qwen 0.5B text-only macro-F1 was 0.0895319. The result is **NEGATIVE**; no automated workload reduction is established. This is vulnerability-finding taxonomy classification, not end-to-end SOC incident triage.

### R4 — test-time adaptation

On 11,528 held-out TQH-C2 flows, frozen and gated TTA were identical: recall 2.2912%, FPR 1.3384%, precision 26.01%, F1 0.0421. TTA did not improve detection. Keep it quarantined from LIVE scoring and retain `tta_adapted=false`.

### GraphSAGE transfer

On the CESNET known-service benign cohort, validation-only calibration yielded GraphSAGE FPR 4.8193% versus edge-logistic 4.8143%. No graph advantage was demonstrated. CESNET is benign-only, so attack recall is not estimable.

## Engineering and production verdict

RC.7 demonstrates a reproducible research/lab platform and a successful 15-workflow exact-main acceptance matrix. These checks are not independent external production acceptance. Production LIVE remains **NO-GO** pending independent penetration testing and retest, PII review, external identity/DNS/TLS/secrets governance, separately administered off-host disaster recovery and offline key custody, multi-host/multi-zone failover and SLO validation, authenticated LIVE browser acceptance, monitoring/incident-response ownership and operator sign-off.

**Overall completion verdict:** repository engineering and the RC.7 lab release baseline are established. The central research hypothesis is not established; R1/R2 remain blocked and R3/R4 remain negative. This project must not be described as a production-certified SOC or as having proven detection lift.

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

A clean-clone test does not automatically acquire all external datasets or rerun every research experiment. Dataset acquisition, licensing, split manifests and experiment commands are documented separately under `docs/research/`.
