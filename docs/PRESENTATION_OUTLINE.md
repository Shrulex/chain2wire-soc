# Chain2Wire-SOC — Presentation Outline

**Audience:** final-year project review / technical examiner  
**Target length:** 15 slides, 10–12 minutes  
**Status:** final evidence refresh, 24 December 2026; merged main baseline `75cdf3f5f87f20b4eba73f35ff88cfc4dc460865`. Align figures/screenshots with the final local demo before presenting.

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
- External CESNET known-service benign cohort: frozen GNN FPR 78.90%.
- Edge-logistic baseline FPR 8.007%; three-seed gated TTA FPR 8.187–8.249%.
- Interpretation: strong internal holdout does not transfer; TTA does not improve benign FPR.

## Slide 13 — Real-data ICJ and deterministic verification
- Bastet vulnerability-finding taxonomy: ICJ macro-F1 0.0667; text-only LLM 0.0694; TF-IDF 0.1606.
- Judge selected Access Control for all 20 test rows; no ICJ lift.
- M4-E2 verifier mechanism test derives labels from raw Foundry invariant and sinkhole HTTP evidence.
- Four rows reuse two base Forge and two package executions; verifier-only 1.0 accuracy is circular, no independent lift claim.
- Bastet is vulnerability-finding taxonomy, not incident-level SOC triage; no ICJ lift.

## Slide 14 — Security, operations and production boundary
- Gitleaks full history: 0 findings; Trivy config/dependency: 0 HIGH/CRITICAL; Syft SBOM: 126 components.
- k6: 720 requests, zero failures, p95 14.68 ms.
- Encrypted backup S3 API publication/read-back and cross-runner restore passed against Moto; separate operator-controlled offsite target/host-loss restore remains open.
- Three-broker RF=3 failover passed on one Docker host; Keycloak 26.3.3 OIDC lifecycle/RBAC passed with PostgreSQL-backed dev profile.
- Render is synthetic read-only; no public LIVE data plane; SOAR remains dry-run.

## Slide 15 — Conclusion and remaining gates
- Chain2Wire-SOC is ready for a controlled academic/lab demonstration.
- The central cross-layer provenance + deterministic-verification hypothesis remains unproven; negative findings are reported honestly.
- Three-broker lab failover and Keycloak OIDC/RBAC lifecycle validation are now complete within single-host/dev-profile scope.
- Production gates remain: independently administered offsite DR, multi-host fault domains, production IdP/secret custody, external penetration review, sustained capacity/SLOs, and independently labelled SOC incident data.
- Demo sequence: start local DEMO, run one scenario, inspect incident/evidence, show API/dashboard, then show acceptance and research artifacts.


## Final evidence note for presenter

- Attack-side TTA replay: frozen and pseudo-label-gated recall/FPR/F1 were both 2.291%/1.338%/4.212%; the confidence-only gate accepted 3 malicious C2 flows among 23 updates.
- Retrospective KSWIN distribution-shift signal timing: 11/12 attack captures signalled after onset; median 746.86 seconds, p95 3,529.94 seconds. Do not present this as classifier alert latency.
- Research claim boundary: no evidence yet that cross-layer provenance plus deterministic verification reduces real-world false positives or improves SOC incident detection.
