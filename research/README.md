# Chain2Wire-SOC research workspace

This branch is a literature and methodology update based on the current application state. It is intentionally separate from main; it changes no runtime service, dashboard, API, deployment configuration or main-branch CI behavior.

## Current application baseline

Research documents must be read against the current main commit recorded on 12 December 2026: cc4350664cece31719b9165b5a616f531978902b.

The current application includes typed heterogeneous telemetry normalization, SOC/ingestion persistence, explicit provenance correlation, deterministic Investigator/Challenger/Judge policy, Sigma context, CISA KEV and exact-version malicious-package context, Redpanda mTLS/ACL relay integration, encrypted local SQLite backup/restore tools, and a read-only dashboard/API demo on Render Free.

Engineering evidence is not empirical detection evidence. Current main records successful CPU/application CI, dependency audit, relay runtime smoke, public telemetry normalizer compatibility, Sigstore provenance and OpenSSF dataset admission. The hosted Render demo is empty, read-only and ephemeral; do not import real evidence there.

## Research state

- **Overall base paper:** CrossHound (IEEE TIFS 2026), DOI 10.1109/TIFS.2026.3734719.
- **Package/code sub-base:** ProfMal (IEEE/ACM ASE 2025), DOI 10.1109/ASE63991.2025.00042.
- **Additional IEEE papers:** DySec, HyperVision and Alert2Vec; additional provenance PIDS papers are listed in the shortlist.
- **Dataset status:** OpenSSF and Datadog package reports are positive-only analyst context. DIVE is a candidate but not admitted; its exact Zenodo version/files/checksums and label audit remain outstanding. SmartBugs is weakly supervised exploration. CESNET-QUIC22 remains rights-gated. No balanced, independently label-audited public corpus has been admitted for model-performance evaluation.
- **Model training:** no public dataset model has been trained and no public benchmark metric is claimed.
- **PDF status:** citations and access routes are recorded. No PDF binary is added unless exact-version redistribution rights are confirmed.
- **Research paper:** a paper should not claim full-system empirical detection gains until a joined multi-source, independently labelled evaluation is available. Subsystem studies must be labelled as such.

## Core research question

Does explicit, auditable cross-source provenance correlation combined with independently measured deterministic verification improve multi-stage attack evidence and SOC disposition compared with isolated detectors and text-only alert triage?

The key falsifiable comparison is CrossHound-style endpoint-plus-time matching versus Chain2Wire's explicit identity/evidence-reference links. Measure both false-link precision and evidence-link recall under realistic missingness, clock skew, NAT, address/port reuse and delayed telemetry. Do not infer causality from timestamp proximity.

## Contents

- literature/IEEE_BASE_PAPER_SHORTLIST.md — five primary IEEE papers, method fit and limitations.
- literature/PDF_ACCESS_AND_RIGHTS_REGISTER.md — PDF access and lawful redistribution decisions.
- base-paper/README.md — recommended reading and critical-review template.
- method/RESEARCH_PROTOCOL_2026-12-12.md — hypotheses, task boundaries, dataset admission, metrics and exit criteria.

## Branch discipline

This branch is research-only. Keep it separate from application code until the protocol and rights decisions are reviewed. Before merging, reconcile all claims against current main, inspect every changed file, and rerun relevant main-branch checks. Never merge the older, diverged research/ieee-base-paper-and-study-plan branch wholesale.

## Zero-purchase rule

No paid compute, cloud database, API, model service, subscription, payment method or hardware is part of this research plan. Use bounded CPU CI and already available free resources only. Do not download large datasets to the researcher's laptop.
