## Canonical release evidence — v1.0.0-rc.4

**Exact final `main` commit and 15-workflow run matrix:** see the immutable [v1.0.0-rc.4 release](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.4).  
**Annotated tag:** [`v1.0.0-rc.4`](https://github.com/Shrulex/chain2wire-soc/tree/v1.0.0-rc.4)  
**Published GitHub prerelease:** https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.4  
**Release-gate run:** The rc.4 release-gate run is linked from the release's Actions evidence.  
**Pull requests:** zero open at release-gate time.  
**CI:** all 15 required push-triggered workflows passed on the exact tagged SHA. The complete exact-SHA matrix is embedded in the published release body; this release body is the canonical run-ID index. The release gate also verifies zero open PRs. Repeated/cancelled release-gate attempts are not part of the 15-workflow matrix.

### Final bounded research findings

- **R1 — partial / central provenance claim untested.** Flow-interaction GraphSAGE on TQH-C2 Testbed-D: three-seed AP 0.9559–1.0000 and F1 0.9640–0.9934. Independent CESNET benign FPR: frozen GraphSAGE 78.8984% versus edge-logistic 8.0074%; after validation-only W44–W46 calibration and untouched W47 test: 4.8193% versus 4.8143%. CESNET has no attack labels. No direct PR/build/container cross-layer provenance-versus-tabular ablation has been run.
- **R2 — open.** The verifier ablation still has four mechanism rows from two Forge and two package executions; the labels derive from the same runtime evidence consumed by the verifier. No independent execution-group effectiveness estimate, valid grouped bootstrap CI, or independent FP/FN analysis is supported.
- **R3 — fail-closed, classifier unresolved.** Four-fold repository-disjoint Bastet evaluation: 166 single-tag rows across 42 repository groups. TF-IDF macro-F1 0.2815 (95% group-bootstrap CI 0.2291–0.3393); text-only LLM 0.0895 (0.0484–0.1300). ICJ abstained on 166/166 (100% human review) because every validation fold failed the predeclared Wilson precision lower-bound threshold of 0.70. Raw forward-order Judge chose Access Control on 162/166; reverse-order diagnostic macro-F1 0.1147, below TF-IDF. Safe abstention is not a successful automated triage model.
- **R4 — quarantine safety primitive passes; no detection lift.** On 11,528 TQH-C2 Testbed-D flows, frozen and quarantined-without-review TTA both achieved recall 2.2912%, FPR 1.3384%, precision 26.01%, F1 0.0421; group-bootstrap 95% CIs: recall 0–2.870%, FPR 1.159–1.487%. Median/p95 causal alert delay 234.93/955.57 s. Confidence-only self-training accepted 8 malicious updates across three seeds and 100/9,820 forced-drift attack attempts; durable quarantine committed zero unreviewed updates, rejected 5,184 over-capacity attempts, and rollback left no pending/committed candidates. Detection effectiveness remains poor and LIVE reviewer auth integration remains open.

### Engineering and production boundary

The exact-main matrix validates CPU/contract tests, security audits, dual-runtime Compose, GraphSAGE/TTA/ICJ/verifier experiments, three-broker single-host failover, encrypted PostgreSQL backup/cross-runner restore, clean clone, local TLS, Keycloak OIDC/RBAC lifecycle, Kubernetes manifest/schema/config validation and CISA KEV compatibility. The 10-minute single-host workload recorded 9,600 writes and 1,928 reads, zero dropped iterations/failures, p95 46.99 ms and p99 169.24 ms; three-broker single-host recovery restored 900/900 acknowledged records. These are bounded lab results, not production SLOs or multi-host availability.

Kubernetes manifests, TLS ingress, NetworkPolicies, PDB/HPA, restricted pods, migration Job and monitoring configs are validated but not applied to an operator-owned cluster. Compose LIVE is single-host. Independently administered off-site backup/retention and offline key custody, production DNS/CA/IdP secrets, multi-host cluster, browser E2E, independent pentest, external reviewer adjudication and operator sign-off remain unperformed.

**Verdict: NOT 100% READY.** Engineering lab release acceptance passed. R1–R3 remain research blockers; R4 has no detection lift. Production LIVE is NO-GO until external deployment/security/operations gates are completed. No paid service is required to reproduce the CI/lab evidence; real deployment requires operator-owned infrastructure and human sign-off.

---

# Chain2Wire-SOC — Presentation Outline

**Audience:** final-year project review / technical examiner  
**Target length:** 15 slides, 10–12 minutes  
**Status:** consolidated research/technical document for supervisor and examiner review; not peer-reviewed publication acceptance or production certification.nsolidated technical presentation outline, 25 December 2026. Prior exact-main snapshot: `197128b2e9f9bff670a29caa44ae54d32d87f34d` ([v1.0.0-rc.2](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.2)); this predates PR #296. The final merged SHA and exact 15-workflow matrix are published in the v1.0.0-rc.3 GitHub Release. Refresh screenshots and run the clean-clone demo on the release tag before viva.

## Historical snapshot — superseded by the canonical v1.0.0-rc.3 release evidence

The earlier snapshot below is retained only as a historical audit trail. It is not the final-main run matrix or final experiment result. Use the canonical release addendum at the beginning of this document and the published release page for the final commit, 15-workflow matrix, and final R1–R4 findings.

## Final-main evidence snapshot — 25 December 2026

**Prior main baseline before PR #296:** `197128b2e9f9bff670a29caa44ae54d32d87f34d`  
**Published research/lab prerelease:** [v1.0.0-rc.2](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.2). All 13 required push-triggered workflows passed on this exact SHA; all 30 commit check-run records concluded success. Zero open PRs were returned by the repository PR query.

| Gate | Exact-main run |
|---|---:|
| Core CI | [#51644718051](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718051) |
| CISA KEV | [#51644718025](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718025) |
| Security audit | [#51644718170](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718170) |
| Dual-runtime DEMO/LIVE | [#51644718096](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718096) |
| GraphSAGE/CESNET | [#51644718020](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718020) |
| TTA/causal replay | [#51644718016](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718016) |
| Bastet ICJ | [#51644718092](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718092) |
| Three-broker HA | [#51644718056](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718056) |
| Encrypted backup/restore | [#51644718042](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718042) |
| Clean clone | [#51644718037](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718037) |
| Local TLS | [#51644718149](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718149) |
| Keycloak OIDC | [#51644718027](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718027) |
| Verifier ablation | [#51644718022](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718022) |

**R1:** TQH-C2 v1.2.5 archive SHA-256 values: `c68ab96cd429bf2b999be9d1b6467cf9860b7292e9fc3ead5e79680215723617` and `5f1c6c26329f2d68079514b3cfc926931f4fcfe34284862b2681bf213d11a412`. GraphSAGE Testbed-D AP 0.9559–1.0000/F1 0.9640–0.9934; independent CESNET benign FPR 78.8984% versus edge-logistic 8.0074%. W44–W46 validation-only calibration then untouched W47 gave 4.8193% versus 4.8143%. CESNET has no attack labels and no direct cross-layer provenance-versus-tabular ablation was run. R1 remains partial.

**R2:** four mechanism rows from two Forge and two package executions; verifier labels derive from the same runtime evidence, so accuracy is circular. No independent grouped bootstrap or effectiveness lift. R2 remains open.

**R3:** the PR #296 four-fold candidate run on 166 findings/42 repositories reports TF-IDF macro-F1 .2815 (95% group-bootstrap CI .2291–.3393), text-only LLM .0895 (.0484–.1300), and calibrated ICJ macro-F1 0.0 because all 166 rows are abstained to human review. All four validation folds failed the predeclared Wilson lower-precision bound .70. Raw forward Judge still selected Access Control 162/166; reverse-order diagnostic macro-F1 .1147 remains below TF-IDF. This is safe abstention, not a fix to class collapse.

**R4:** 11,528 TQH-C2 flows; frozen and quarantined-without-review TTA both recall 2.2912%, FPR 1.3384%, precision 26.01%, F1 .0421. Median/p95 causal alert delay 234.93/955.57 s. Confidence-only self-training accepted 8 malicious updates across three seeds and 100/9,820 forced-drift attempts; durable quarantine committed zero unreviewed candidates, bounded pending at 256, rejected 5,184 overflow attempts and rolled back cleanly. No detection lift; LIVE JWT/role/tenant reviewer adapter remains open.

**Deployment boundary:** Compose LIVE is one host/one broker/local S3-compatible storage; TLS and Keycloak are local integration profiles; off-site encrypted backup publisher/runbook exist but no independently administered destination was exercised. Prometheus/Grafana configs exist. PR #296 adds Kustomize Kubernetes LIVE manifests and strict schema validation; PR candidate run #51724372270 passed Kustomize render, kubeconform, Prometheus config/rules and Grafana JSON validation. No cluster apply/acceptance has been performed. No independent pentest, external operator sign-off or multi-host DR/HA has been performed. **Production LIVE: NO-GO.**

## Evidence update — candidate acceptance
- Exact PR #292 head passed CI, dependency security, DEMO/LIVE, GraphSAGE, TTA, Bastet, verifier, three-broker HA, encrypted backup/restore, clean-clone reproducibility, local TLS and OIDC workflows.
- Ten-minute single-host LIVE test: 9,600 writes + 1,928 reads; zero dropped iterations/failures; p95 46.99 ms, p99 169.24 ms; all writes persisted after worker restart.
- Three-broker single-host test: 6.39 s recovery; 900/900 acknowledged messages drained in 2.24 s; no duplicates or missing IDs.
- Research findings remain negative/partial; the central hypothesis is not proven and production LIVE remains NO-GO.

## Slide 1 — Title
- Chain2Wire-SOC: provenance-aware security operations for multi-stage CI/CD attack investigation.
- Research question and project team/author details.
- One-line boundary: controlled lab/demo implementation; production certification not claimed.

## Slide 2 — Problem and motivation
- Multi-stage software supply-chain attacks cross repository, build, host and network layers.
- Isolated alerts lose context; text-only triage can overstate causality.
- Need stable evidence identity, cross-layer association and reproducible verification.

## Slide 3 — Research question and hypothesis
- Does cross-layer provenance correlation plus deterministic verification improve detection and reduce false-positive SOC decisions?
- Compare isolated baselines, text-only triage and provenance-aware analysis.
- State clearly: hypothesis is not yet proven; this submission reports architecture and preliminary baselines.

## Slide 4 — Architecture overview
- Source adapters → Redpanda → normalization → evidence store → incident correlation → I-C-J triage → API/dashboard.
- Show raw evidence SHA-256 references and incident identity.
- Distinguish causal provenance edges from contextual associations.

## Slide 5 — DEMO and LIVE isolation
- DEMO: inert scenarios, resettable synthetic state.
- LIVE: authorised telemetry, separate credentials and persistence.
- Render: synthetic, read-only showcase only.
- Emphasise no cross-mode database, broker, bucket or credential reuse.

## Slide 6 — Evidence and security controls
- JWT/RBAC and revocation.
- PostgreSQL RLS and tenant boundaries.
- Content-addressed evidence object keys and SHA-256.
- Idempotency, audit-chain checks and read-only hosted surface.

## Slide 7 — End-to-end LIVE example
- Suricata telemetry and Zeek connection context.
- Endpoint/time association within a bounded window.
- Stable incident ID after enrichment.
- Label association as non-causal; show evidence references.

## Slide 8 — Reliability and integration testing
- DEMO: 30-event backlog, consumer loss/rejoin, RLS/reset boundary.
- LIVE: 48-event backlog, broker/database/object-store recovery, JWT revocation persistence.
- Evidence links and event IDs survive restart.
- Encrypted PostgreSQL backup/restore across separate CI runners.
- k6: 720 requests, zero failures, 14.68 ms p95; single-host synthetic benchmark.
- Dashboard returns 200; SOAR not executed.

## Slide 9 — Public Render verification
- 20/20 read-only checks.
- Seven dashboard pages 200.
- Ingestion disabled 503; missing token 401; write probes 405.
- Render is not the interactive LIVE data plane.

## Slide 10 — CAM-LDS experiment
- 883 steps, 34 scenario groups, 97 labels.
- 5-fold GroupKFold by scenario variant.
- Text-only micro-F1 28.75%, macro-F1 47.80%.
- Structured-only 3.66% micro-F1; combined 28.21%.
- Interpret: no observed gain from simple structured block; attack-only dataset, no FPR.

## Slide 11 — THEIA T3 baseline
- Official temporal split, active process nodes only.
- Executable novelty FPR 0.24%; full-command novelty FPR 9.19%.
- Similar recall but full-command baseline has many more false positives.
- Explain audited REAPr negative semantics and contamination exclusion.

## Slide 12 — TQH-C2 GraphSAGE and independent benign transfer
- Three GraphSAGE seeds: Testbed-D holdout AP 0.9559–1.0000, F1 0.9640–0.9934.
- External CESNET known-service benign cohort: exact-current-main GraphSAGE run #51644718020; frozen FPR 78.8984%.
- Edge-logistic baseline FPR 8.007%; validation-only W44–W46 calibration on untouched W47 gives GraphSAGE 4.8193% and logistic 4.8143%; three-seed gated TTA FPR 8.187–8.249%.
- Interpretation: strong internal holdout does not transfer; TTA does not improve benign FPR.

## Slide 13 — Real-data ICJ and deterministic verification
- Bastet four-fold repository-grouped out-of-fold evaluation (166 findings/42 repo groups): TF-IDF macro-F1 0.2897 (95% group-bootstrap CI 0.2195–0.3552); text-only LLM 0.0895 (0.0484–0.1300); ICJ 0.0566 (0.0313–0.0845).
- Judge predicted Access Control on 158/166 (95.18%); raw abstention 4.22% is not calibrated. Reverse-label-order diagnostic macro-F1 0.1049 with 21.08% review, still below TF-IDF. No ICJ lift; taxonomy task, not SOC incident triage.
- M4-E2 verifier exact-current-main run #51644718022; mechanism test derives labels from raw Foundry invariant and sinkhole HTTP evidence.
- Four rows reuse two base Forge and two package executions; verifier-only 1.0 accuracy is circular, no independent lift claim. Exact-current-main TTA run #51644718016 shows no lift; median/p95 causal alert delay 234.93s/955.57s.

## Slide 14 — Security, operations and production boundary
- Gitleaks full history: 0 findings; Trivy config/dependency: 0 HIGH/CRITICAL; Syft SBOM: 126 components.
- k6: 720 requests, zero failures, p95 14.68 ms.
- Encrypted cross-runner backup/restore passed; durable offsite/host-loss recovery remains open.
- Render is synthetic read-only; no public LIVE data plane; SOAR remains dry-run.

## Slide 15 — Conclusion and remaining gates
- Chain2Wire-SOC is ready for a controlled academic/lab demonstration.
- The central cross-layer provenance + deterministic-verification hypothesis remains unproven; negative findings are reported honestly.
- Three-broker single-host HA and Keycloak OIDC/RBAC lifecycle checks passed on the tagged baseline; multi-host resilience and production issuer/secret configuration remain open.
- Browser E2E, external security review, durable off-host DR, production SLOs and independent detection effectiveness remain gates.
- Demo sequence: start local DEMO, run one scenario, inspect incident/evidence, show API/dashboard, then show acceptance and research artifacts.


## Latest validation evidence update

**Historical evidence baseline:** merged main `8d057505e8d93f283440e1171abca78820c9303e`. This is historical only; use the 24 December exact-main matrix in the final-year report addendum for the tagged baseline. Research gates R1–R4 and external production gates remain open. Do not describe the project as production-certified or claim the central hypothesis is proven.


## Research evidence update for final slides — 24 December 2026

Use the final-main R3 four-fold result:
- 166 selected findings across 42 repository groups; each row tested once.
- Macro-F1: TF-IDF 0.2897 (95% group-bootstrap CI 0.2195–0.3552), text-only LLM 0.0895 (0.0484–0.1300), ICJ 0.0566 (0.0313–0.0845).
- Fixed Judge predicted Access Control on 158/166 (95.18%); raw abstention 4.22% is not calibrated. Reverse-order diagnostic macro-F1 0.1049, review 21.08%.
- Show the updated class-wise confusion matrix from the R3 result report and explain this is DeFi vulnerability taxonomy classification, not SOC incident triage.

Update the TTA slide:
- Causal classifier-alert delay median 234.93 s; p95 955.57 s.
- Frozen vs pseudo-label-gated recall/FPR unchanged at 2.291%/1.338%.
- Eight malicious updates across three ordinary seeds; 100/9,820 attack rows accepted in forced-drift confidence-only replay.
- Conclusion: no TTA improvement; adaptation gate requires independent trusted feedback.

Update the GNN slide:
- Keep the frozen CESNET benign FPR 78.90% visible.
- Add W44–W46 validation-only threshold calibration and untouched W47 benign FPR 4.8193% GraphSAGE vs 4.8143% edge logistic.
- Explicitly state CESNET has no attack labels and this is not cross-layer provenance evaluation.

Update the final conclusion:
- R1 partial; R2 blocked by independent ground truth; R3 negative ICJ comparison; R4 no TTA lift.
- Central thesis unproven; project is a controlled lab/research candidate, not production-certified.
- The ten-minute mixed-load and sustained three-broker HA benchmarks passed on PR #292's exact head; they remain single-host synthetic CI evidence, not production SLO or multi-host availability proof.


## Final evidence and claim boundary

The exact-current-main commit `197128b2e9f9bff670a29caa44ae54d32d87f34d` passed all 13 required workflows listed in the Final-main snapshot above. PR #296 adds the Kubernetes schema-validation workflow; the next immutable release body will carry the exact tag-target SHA and all 15 required workflow links after merge. The central research hypothesis remains unproven; production LIVE remains NO-GO pending external infrastructure, independent human review and operator sign-off.


## PR #296 candidate evidence addendum

- R3's calibrated ICJ gate sent 166/166 cases to human review; the raw Judge class collapse remains unresolved. R4's quarantine replay committed zero unreviewed candidates but did not improve recall/FPR.
- Kubernetes manifests and monitoring configuration pass schema/config validation; this does not constitute deployment to a live cluster.
- Use the published v1.0.0-rc.3 release page for the exact merged commit SHA and 15-workflow exact-main matrix after the release gate completes.


---

## Post-rc.4 final-lap update — 26 December 2026

**This section is a current working-branch status update. It does not rewrite the immutable v1.0.0-rc.4 release evidence above.** At the time of this update, main is `eef957abbf6b2f3425b0d7996e955bdac4683e3e`; the following post-release changes are in open PRs and are not yet part of main.

### Engineering changes since rc.4
- PR #301 merged: public read-only dashboard Chromium E2E, 4/4 tests; authenticated LIVE browser operations remain a separate gate.
- PR #302 merged: R2 intake metadata validator and frozen reviewer protocol; no reviewer identity or ground truth is fabricated.
- PR #303 merged: SynthChain admission audit.
- PR #305 merged: telemetry request-boundary and Zeek context edge-case tests; exact-head CI 949 passed, 21 skipped, 1 warning; clean-clone and security audits passed.
- PR #299 remains open at `659723ef7872fad4387d2f2cfddee034d0e19e91`: core CI, clean clone, PostgreSQL 17.6 TTA 18/18, OIDC, security audits, verifier and exact-head DEMO+LIVE dual-runtime Compose passed. The LIVE run included sustained mixed load, worker restart during burst and acknowledged-write drain. A security COMMENT review (#6515328144) is not an independent human approval; the PR is not merged.
- PR #304 remains open: its code/test head `1ac5e3a4217dc5263e4ac1fec751f5ee99c32576` passed core CI (955 passed, 21 skipped, 1 warning), clean-clone and security audits. The corrected SynthChain v4 annotation audit passed in [run #51968088673](https://github.com/Shrulex/chain2wire-soc/actions/runs/51968088673); the PR adds acquisition/audit tooling, not an admitted dataset or a completed R1 experiment.

### Updated research evidence
- **R1:** v1 is integrity-verified but not selected: its 82,094 event-step rows cover only SC1/SC2/SC4 and its 43-row derived evaluation table is not independent ground truth. The latest public v4 archive (Zenodo 23884315) and appendix are integrity-verified. Publisher DATA.md reports 593,729 normalized records and 2,919 unique positive IOC-labelled records across seven scenarios (SC1 656, SC2 78, SC3 289, SC4 51, SC5 833, SC6 377, SC7 635). The corrected IOC JSON audit verified 22/22 files with labels and 3,223 raw line references deduplicated within files to 2,919 unique file-line records ([artifact #17920256139](https://github.com/Shrulex/chain2wire-soc/actions/runs/51968088673/artifacts/17920256139)). Separate event-step exports still cover only SC1/SC2/SC4 (82,094 rows). Positive IOC labels do not make all unmatched events benign.
- The v4 publisher's `benign_fp_eval.py` computes false positives only when supplied a caller-asserted “pure benign” DataFrame. Its 74-to-21 candidate-window reduction is explicitly a candidate-volume proxy, not detector accuracy: attack/benign labels derive from scenario attack intervals, and joins can fall back to host, user or time-only context. The publisher event graph uses time-adjacency, entity, flow-ID and IP-pair edges; it is not explicit PR/build/container provenance. R1 is therefore not complete: no Chain2Wire graph-versus-tabular experiment, FPR/specificity estimate or PR/build/container provenance lift has been produced. See `docs/research/SYNTHCHAIN_V4_ARCHIVE_AUDIT_2026-12-26.md`.
- **R2:** still open. Four existing mechanism rows reuse two Forge and two package executions. No independent human-adjudicated execution groups or independent verifier effectiveness estimate exist.
- **R3:** final negative benchmark outcome: 166 Bastet findings/42 repositories. TF-IDF macro-F1 0.2815 (95% group-bootstrap CI 0.2291–0.3393); text-only LLM 0.0895 (0.0484–0.1300); calibrated ICJ gate abstained on 166/166 and routed all to human review. This is not autonomous triage.
- **R4:** no detection lift. On 11,528 TQH-C2 Testbed-D flows, frozen and quarantined-without-review TTA both had recall 2.2912%, FPR 1.3384%, precision 26.01%, F1 0.0421. PostgreSQL quarantine controls improve update governance, not detection efficacy. Keep `tta_adapted=false`.

### Current completion decision
The engineering/lab platform is substantially advanced, but the central research hypothesis remains unproven. R1 and R2 are not complete; R3 is a documented negative result; R4 has no measured lift. Production LIVE remains no-go until independent off-site backup/key custody, separate-host recovery/failover, external IdP/DNS/certificates, independent penetration testing, authenticated LIVE browser acceptance and operator sign-off are completed. No billing or paid infrastructure changes are part of this work.
