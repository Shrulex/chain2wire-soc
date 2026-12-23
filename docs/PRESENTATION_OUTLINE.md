# Chain2Wire-SOC — Presentation Outline

**Audience:** final-year project review / technical examiner  
**Target length:** 12–15 slides, 10–12 minutes  
**Status:** outline draft; align figures/screenshots with the final local demo before presenting.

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

## Slide 12 — What is proven and what is not
- Proven: working pipeline, controlled failure/recovery, evidence-link integrity, read-only public surface, reproducible baselines.
- Not proven: GNN superiority, deterministic-verification lift, multi-agent triage lift, benign FPR on CAM-LDS, production readiness.

## Slide 13 — Remaining work
- Graph/provenance detector training and ablations.
- Deterministic verification and I-C-J stage ablations.
- Drift/TTA chronological evaluation.
- Off-host DR, multi-broker HA, external IdP, independent security review.

## Slide 14 — Conclusion and demo plan
- Chain2Wire-SOC is ready for controlled academic/lab demonstration.
- LIVE production remains NO-GO.
- Demo sequence: start local DEMO, run one scenario, inspect incident/evidence, show API/dashboard, then show LIVE acceptance artifact and research results.
