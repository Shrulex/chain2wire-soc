# Chain2Wire-SOC research workspace

This branch contains research documentation only. It is reconciled against application `main` at `b4e503640252c48781e3378f689b3335e623c18d` (12 December 2026). It does not change application runtime, API, dashboard or deployment configuration.

## Current application baseline

The current code includes typed telemetry normalization and ingestion, SQLite evidence storage, provenance-linked correlation, deterministic Investigator–Challenger–Judge policy, Sigma-derived evidence, CISA KEV and exact-version malicious-package context, Sigstore/in-toto provenance preparation, backup/restore utilities, a read-only SOC API/dashboard, and the local graph-analysis subsystem.

The graph subsystem supports heterogeneous Solidity/JavaScript/TypeScript source graphs, optional graph scoring/training components, static sink candidates, an opt-in source-free candidate evidence bridge, bounded multi-file npm package analysis, and a bounded in-memory gzip-tar npm archive reader. The package endpoints are local-only: they never install dependencies or execute source code. The archive endpoint has strict resource limits and is not a general-purpose archive service or a VM sandbox. Candidate records remain `static_candidate_not_a_verdict`, unverified, unscored and alert-free. No trained Chain2Wire graph checkpoint or public-dataset model is available.

The private `/code-candidates` dashboard page is a read-only operator surface. Render's configured environment-variable name inventory includes `SOC_CANDIDATES_UI_TOKEN` on the dashboard and `SOC_API_READ_TOKEN` on the dashboard/API; secret values have not been read. Authenticated public-browser use has not been independently verified. The hosted SOC API remains read-only and has no candidate-writer credential, so hosted candidate writes are disabled. The graph-analysis service is not deployed on Render, telemetry file ingestion through the dashboard proxy is disabled, and the hosted candidate inventory may be empty. Do not describe Render as a live package scanner or full data-ingestion deployment.

Both existing Render services report one-instance Free plans in Singapore and live deploys on `b4e503640252c48781e3378f689b3335e623c18d`:
- API: [https://chain2wire-soc-api-y299.onrender.com](https://chain2wire-soc-api-y299.onrender.com), deploy `dep-dcenpa95efls7392gdhg`.
- Dashboard: [https://chain2wire-soc-dashboard-y299.onrender.com](https://chain2wire-soc-dashboard-y299.onrender.com), deploy `dep-dcenpa95efls7392gdm0`.

PR #126 fixed a timing-sensitive rate-limit regression test by injecting a monotonic clock into the app factory for deterministic testing; production RPM/burst defaults were unchanged. Its full application CI, dependency audits, public telemetry smoke and live relay smoke passed. PR #127 added a pinned SmartBugs parser preflight; PR #128 added visible run identity and non-cancelling concurrency controls. On `f447dff`, application CI, dependency audits, live relay smoke, Sigstore provenance and the first SmartBugs preflight all passed. The follow-up commit `b4e5036` reran the SmartBugs preflight successfully with the same 143/143 import and aggregate counts. On `b4e5036`, application CI passed 546 tests (11 documented optional skips, 1 warning), dependency audit, live relay runtime smoke, Sigstore source-provenance preparation and SmartBugs preflight all passed. Both existing Render services have since completed live deploys on `b4e5036` and remain Free, single-instance services in Singapore. These are engineering/parser checks, not detection metrics.

## Research question and evaluation boundaries

**Question:** Does explicit, auditable cross-source provenance correlation combined with independently measured deterministic verification improve multi-stage attack evidence and SOC disposition compared with isolated detectors and text-only alert triage?

The falsifiable comparison is exact identity/evidence-reference matching versus endpoint-plus-time matching, measuring both false-link precision and evidence-link recall under missing identifiers, clock skew, NAT, endpoint/port reuse and delayed telemetry. Temporal proximity alone is not causal proof. The paper must separate provenance correlation, package/code analysis, encrypted-flow analysis, contract analysis and SOC triage unless an independently labelled dataset truly joins them.

## Literature

- **Overall architectural comparator:** CrossHound, IEEE Transactions on Information Forensics and Security (2026), DOI 10.1109/TIFS.2026.3734719. Its reported metrics belong to its authors and datasets; Chain2Wire has not reproduced them.
- **Package-analysis comparator:** ProfMal, IEEE/ACM ASE 2025, DOI 10.1109/ASE63991.2025.00042.
- **Additional package-feature comparator:** MalPacDetector, IEEE TIFS 2025, DOI 10.1109/TIFS.2025.3580336.
- The shortlist screens 20 IEEE works across provenance, supply-chain/package analysis, traffic, smart contracts and SOC intelligence. It is a focused shortlist, not a systematic review or novelty proof.
- Access and redistribution rights are tracked separately. No paper PDF binary is claimed as stored unless its exact bytes, version, licence and SHA-256 are verified. Do not redistribute restricted IEEE PDFs.

## Dataset status

No balanced, independently label-audited public dataset has been admitted for Chain2Wire model training or performance evaluation. No public-dataset model has been trained and no Chain2Wire detection-performance metric is claimed.

- **OpenSSF and Datadog package reports:** admitted only as positive-only SBOM/analyst context, not classifier ground truth.
- **SmartBugs Curated:** the pinned full-corpus preflight imported 143/143 contracts (zero skipped) from upstream commit `230e649123477eff332742a59a1c7cc6dc286cab`. It emitted 72,028 syntax nodes across deterministic 100/21/22 train/validation/test contract splits; 212 nodes mapped to upstream annotated vulnerable source lines. Category counts were access control 18, arithmetic 15, bad randomness 8, denial of service 6, front running 4, other 3, reentrancy 31, short addresses 1, time manipulation 5, and unchecked low-level calls 52. All 143 contract files lacked SPDX declarations; licence status remains `UNREVIEWED`, `license_verified=false`. This validates importer/parser coverage and weak line-localization only. It does not admit safe negatives, clone-family separation, model training, false-positive measurement or vulnerability-detection performance.
- **DIVE:** the bounded ephemeral preflight verified the selected preprocessed and consensus-label archives, including publisher MD5 and independent SHA-256, and found two 22,330-row feature tables (177/222 columns) plus a 22,330-row eight-label table. Positive counts are documented in the dataset screen; labels remain tool-voted/post-processed. Main run `49002597741` confirmed exact 22,330/22,330 identifier-set equality between the consensus labels and each feature table (100% coverage, Jaccard 1.0). Repeated opcode skeletons and source/proxy/clone lineage still require grouped splits; timestamp semantics must be verified before a chronological split. DIVE remains unadmitted for predictive evaluation.
- **OpTC:** high-value candidate for cross-layer telemetry, but the full release is roughly terabyte-scale and its ground-truth artefact needs event-level identity mapping. No archive acquired.
- **LANL Unified Host-and-Network:** candidate for real parser/identity-join coverage only; unlabelled and not verified benign.
- **ASE 2026 NPM benchmark, MalwareBench and Mendeley NPM V2:** remain unadmitted pending reconciliation of label semantics, lineage, access and per-source rights.
- **CESNET-QUIC22:** flow/drift context only unless a separate maliciousness label set is independently justified.

Every dataset import must pin the release, exact file inventory, sizes and SHA-256; preserve the publisher's label semantics; record per-file/source rights; group duplicate/family/session/host/incident identities before splitting; and freeze a deterministic split manifest before training. No-advisory and unannotated records are not verified benign examples.

## Model and evaluation state

The generic graph-level HeteroGNN trainer, dataset loader and held-out benchmark evaluator are implementation components only. Their manifest gate requires verified licence and label fields, exact dataset hashes, group-disjoint splits and commit-bound predictions. No public dataset currently passes that gate. SmartBugs has now passed a pinned static parser/localization preflight, but its 143 source licences remain unreviewed and exact-SHA grouping does not prevent clone/template/repository lineage leakage. It remains excluded from classifier training and detection-performance claims pending rights, annotation and lineage review.

Do not run arbitrary package scripts or hostile binaries in the ordinary shared-kernel Docker fixture. Docker/Foundry/strace tests establish only the behavior of the named repository-owned fixtures, not hostile-code isolation or VM-grade sandbox security.

## Contents

- `literature/IEEE_BASE_PAPER_SHORTLIST.md` — the focused IEEE literature shortlist and critical comparisons.
- `literature/PDF_ACCESS_AND_RIGHTS_REGISTER.md` — access and lawful redistribution status.
- `literature/CHAIN2WIRE_BASE_PAPER_EXPERIMENT_MAP.md` — implementation-to-literature mapping and proposed baselines/ablations.
- `datasets/CANDIDATE_DATASET_SCREEN_2026-12-12.md` — candidate corpus rights, scale, label quality and admission decisions.
- `method/RESEARCH_PROTOCOL_2026-12-12.md` — hypotheses, split/metric protocol and claim boundaries.
- `../docs/research/DATASET_MANIFEST.md` — canonical dataset admission status.
- `../docs/research/ENGINEERING_EVIDENCE_LEDGER_2026-12-12.md` — implementation and runtime evidence with limitations.

## Branch discipline

This is a research-only branch. Keep it separate from application code until the protocol, dataset rights, and admission decisions are reviewed. Do not merge the previous stale research branch wholesale. Reconcile against current `main` before merge, inspect every changed path, and rerun the relevant current-main CI checks.

## Zero-purchase rule

No paid compute, cloud database, model/API service, subscription, payment method, billing activation, licensed dataset or additional hardware is part of this plan. Use open-source tools, pinned public data with lawful access, and existing Free resources only. Do not download large datasets to the researcher's laptop.


## Solidity API verification — PR #125
PR #125 merged the end-to-end regression for the generic `POST /analyze/code` Solidity path. The tests verify `.sol` extension inference, explicit `language=solidity`, and the conservative `address.call`, `delegatecall`, and `selfdestruct` sink candidates with source locations. Exact-head CI passed 546 tests, 11 skipped and 1 warning, with both dependency audits green. These are static operation indicators only—not exploitability or DIVE labels. No symbolic execution, reentrancy proof, DIVE data adapter, dataset acquisition, or Chain2Wire metric is present.

## DIVE split feasibility

A pinned ephemeral-runner audit (main run `49003497954`) validated all 22,330 timestamps and identified 19,516 conservative opcode-feature families. The frozen chronological split is train through 2020 (8,480 contracts/6,200 families), validation 2021–2023 (9,634/9,120), and test 2024 (4,216/4,196). The family key uses exact opcode-metric vectors across both pre/post feature views; it prevents identical vectors crossing splits but can over-merge and does not establish source/proxy clone lineage. This supports only an exploratory tabular model of agreement with DIVE's tool-consensus labels, not true vulnerability detection; Front Running has only 9 validation and 11 test positive families. No model is trained yet.
