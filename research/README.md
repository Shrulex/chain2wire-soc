# Chain2Wire-SOC research workspace

This branch is a literature and methodology update based on the current application state. It is intentionally separate from main; it changes no runtime service, dashboard, API, deployment configuration or main-branch CI behavior.

## Current application baseline

Research conclusions are reconciled against application main commit `aec2358a609c98c5ee5d6092ff20cea21dd8754d` (12 December 2026), which includes PR #114. The current research branch contains only literature, dataset-screening, and protocol documentation; it does not change the production runtime.

The current application baseline includes typed heterogeneous telemetry normalization, SOC/ingestion persistence, explicit provenance correlation, deterministic Investigator/Challenger/Judge policy requiring every code/flow detector alert to be explicitly verifier-bound before automatic disposition (PR #103), versioned Sigma match events through the durable outbox and mTLS/ACL Redpanda relay (PR #98), CISA KEV and exact-version malicious-package context, Sigstore/in-toto source provenance, encrypted local SQLite backup/restore tools, a read-only dashboard/API demo on Render Free, and PR #114's opt-in static-code-candidate evidence bridge and PR #119's bounded local multi-file npm static-candidate route. That bridge persists source-free metadata/hashes under a separate SOC credential, keeps candidates out of alert/triage verdicts, and makes the local graph API loopback-only unless its own bearer token is configured. The private read-only candidate inventory is deployed with its dashboard/API read credentials configured, but Render keeps SOC writes disabled and does not configure the candidate-writer credential. No graph-analysis service is deployed there; hosted candidate writes remain disabled. The package route parses text only, never installs or executes packages, and does not add a trained scorer.

PR #114 passed exact-head CPU/application, dependency, Redpanda, telemetry, CISA, malicious-package and OpenSSF checks before merge; the post-merge main OpenSSF replay is still running at this branch update, while the other post-merge push workflow groups have passed. Engineering evidence is not empirical detection evidence. PR #98 passed CPU/application CI, dependency audit, relay runtime smoke, public telemetry normalizer compatibility, CISA KEV and malicious-package feed compatibility, and OpenSSF dataset admission on its exact head. PR #99 and PR #101 merged request-correlation work into this baseline. PR #103 requires every code/flow detector alert to have an explicit deterministic-verifier reference before automatic disposition. PR #106 requires a separate SOC_VERIFIER_TOKEN for remote sandbox-verdict writes; that token is credential separation, not signed attestation. PR #107 completed the Setup Node v7 migration. PR #108 reconciled verifier-credential and CI documentation; PR #109 applied the Next.js 16.5.1 / React 19.3.1 patch updates. Neither changes the research claims or data-admission status. PR #103 additionally requires explicit verifier bindings for all code/flow detector alerts before automatic escalation or dismissal; partial coverage remains NEEDS_HUMAN. The API services now emit redacted route-template access logs and server-minted request IDs; the middleware disables Uvicorn's raw access logger even if a Render dashboard-level start command omits `--no-access-log`. This remains operational telemetry, not a durable audit trail. The hosted Render demo is empty, read-only, ephemeral, and configured on Render Free; do not import real evidence there.

## Research state

- **Overall base paper:** CrossHound (IEEE TIFS 2026), DOI 10.1109/TIFS.2026.3734719.
- **Package/code sub-bases:** ProfMal (IEEE/ACM ASE 2025), DOI 10.1109/ASE63991.2025.00042, for static/dynamic behaviour graphs; MalPacDetector (IEEE TIFS 2025), DOI 10.1109/TIFS.2025.3580336, for LLM-generated package features.
- **IEEE literature screening set:** 20 relevant IEEE works (six primary cross-layer/package/SOC papers plus 14 additional provenance, supply-chain and smart-contract comparators) are screened in the shortlist. Full-text access and redistribution rights are tracked separately; not all 20 PDFs are legally mirrorable.
- **Dataset status:** OpenSSF and Datadog package reports are positive-only analyst context. DIVE is a candidate but not admitted; its exact Zenodo version/files/checksums and label audit remain outstanding. SmartBugs is weakly supervised exploration. CESNET-QUIC22 remains rights-gated. OpTC, LANL Unified Host-and-Network, MalwareBench and Mendeley NPM V2 were screened but not admitted. No balanced, independently label-audited public corpus has been admitted for model-performance evaluation.
- **Model training:** no public dataset model has been trained and no public benchmark metric is claimed. The 12 December candidate screen found OpTC, LANL, MalwareBench and Mendeley NPM V2 but did not admit any of them.
- **PDF status:** citations and access/rights routes are recorded. The MalPacDetector author manuscript is explicitly CC BY 4.0 but has not been fetched into this repository; DySec arXiv v1 is still awaiting exact-version licence/binary verification; the IEEE Access expert-rules paper is marked CC BY-NC-ND 4.0 and must remain unchanged. Other PDFs remain link-only unless permission is confirmed. No binary is marked as stored until original bytes, version, notice and SHA-256 have been verified.
- **Research paper:** a paper should not claim full-system empirical detection gains until a joined multi-source, independently labelled evaluation is available. Subsystem studies must be labelled as such.

## Core research question

Does explicit, auditable cross-source provenance correlation combined with independently measured deterministic verification improve multi-stage attack evidence and SOC disposition compared with isolated detectors and text-only alert triage?

The key falsifiable comparison is CrossHound-style endpoint-plus-time matching versus Chain2Wire's explicit identity/evidence-reference links. Measure both false-link precision and evidence-link recall under realistic missingness, clock skew, NAT, address/port reuse and delayed telemetry. Do not infer causality from timestamp proximity.

## Contents

- literature/IEEE_BASE_PAPER_SHORTLIST.md — five primary IEEE papers, method fit and limitations.
- literature/PDF_ACCESS_AND_RIGHTS_REGISTER.md — PDF access and lawful redistribution decisions.
- base-paper/README.md — recommended reading and critical-review template.
- method/RESEARCH_PROTOCOL_2026-12-12.md — hypotheses, task boundaries, dataset admission, metrics and exit criteria.
- literature/CHAIN2WIRE_BASE_PAPER_EXPERIMENT_MAP.md — implementation-to-literature mapping, exact comparisons, baselines, metrics and claim boundaries.
- datasets/CANDIDATE_DATASET_SCREEN_2026-12-12.md — cross-layer/package corpus rights, labels, scale and admission decisions.
- ../docs/research/DATASET_MANIFEST.md — canonical dataset admission status and limitations.

## Branch discipline

This branch is research-only. Keep it separate from application code until the protocol and rights decisions are reviewed. Before merging, reconcile all claims against current main, inspect every changed file, and rerun relevant main-branch checks. Never merge the older, diverged research/ieee-base-paper-and-study-plan branch wholesale.

## Zero-purchase rule

No paid compute, cloud database, API, model service, subscription, payment method or hardware is part of this research plan. Use bounded CPU CI and already available free resources only. Do not download large datasets to the researcher's laptop.


PR #116 adds an operator-facing, private read-only `/code-candidates` inventory. The page uses separate `SOC_CANDIDATES_UI_TOKEN` and server-only `SOC_API_READ_TOKEN`; it fails closed without both credentials and validates records remain source-free/context-only. Neither credential is configured on Render, so the hosted endpoint remains disabled. This improves operator evidence inspection, not detector accuracy or alert quality.


## Current package-analysis implementation
PR #119 merged the bounded local `POST /analyze/package` route. It accepts a matching root npm manifest and up to 50 JS/TS source files (1 MiB per file, 4 MiB aggregate); output stays source-free, unverified, unscored and alert-free. It does not install or execute packages or invoke a GNN. PR #121 is merged and adds a bounded in-memory `.tgz` reader. Both routes are local-only and are not deployed to Render.


## Latest package-analysis engineering update

PR #119 merged the bounded local `POST /analyze/package` route. It requires a matching root npm manifest and parses at most 50 JS/TS/manifest files under strict per-file/aggregate bounds. It emits lifecycle and static sink candidates as source-free, unverified, unscored context; no code is run, no dependency installed, no GNN invoked, and no detector alert created. The exact PR-head suite passed 533 tests (11 skipped, 1 warning); main-branch post-merge application CI, dependency audit, Redpanda relay runtime smoke and Sigstore provenance also passed. This is not a hosted Render scanner or detection-performance result.

The ASE 2026 NPM benchmark remains unevaluated and not admitted. The paper's 6,420 human-reviewed malicious versions and 7,288 presumed-benign package versions are not yet reconciled with the replication archive's 6,546 malware tarballs and 7,132 benign names. Its replication ingest code labels every malware tarball without filtering to the final expert-reviewed paper set; archive rights, source lineage and labels remain gates. No corpus was downloaded and no model was trained.


## DIVE smart-contract data candidate

DIVE is the leading candidate for a focused Solidity-code experiment, not a whole-SOC or cross-layer benchmark. The paper reports 22,330 verified Ethereum contracts, eight multi-label categories and six-tool Power-voted labels followed by post-hoc source-evidence filtering. These are not manually audited labels; the paper reports no formal precision/recall estimates. It also reports 15.47% repeated normalized opcode skeletons, so source/opcode/clone-family group splits and chronological holdouts are mandatory. The article states CC BY 4.0 for the dataset and CC BY-NC 4.0 for the separately released framework code; do not conflate or copy the latter under the dataset licence. The schema has exactly eight vulnerability labels and no separate Safe label; a zero/no finding is not a verified-benign outcome. Data Records describes raw API outputs, cleaned/preprocessed data, and contract labels in CSV/XLSX/Solidity/JSON formats, plus a feature registry and profiling reports. The exact Zenodo file list, bytes/checksums and source-level SPDX/LicenseType rights remain unverified; no data was acquired and DIVE is not admitted.

The Solidity grammar is already listed in the generic graph extractor, but the package API is npm-specific and no DIVE adapter exists. See the dated candidate screen and experiment map before any future acquisition or training.


## Safe npm archive input — merged PR #121

PR #121 merged as `7a06cd70162d03758ec6629109d2d19bc8085f69`. The local graph service exposes `POST /analyze/package/archive` for raw gzip-tar input. It applies compressed, expanded, member-count, file-count, per-file and aggregate-source limits; requires a single shallowest `package.json` matching the caller's package name/version; rejects unsafe/duplicate paths; skips links and non-regular members; and drains the bounded gzip stream to validate its CRC/ISIZE footer. It retains only UTF-8 manifest/JS/TS text in memory and never extracts files to disk or executes package scripts.

Exact-head CI passed **544 tests, 11 skipped, 1 warning**; Python and dashboard dependency audits passed. This parser is deliberately limited to 10 MiB compressed archives and is not suitable for the full 4.8 GB ASE release. It is not a sandbox or a malware verdict system. The route is local-only and is not deployed on Render.

The DIVE smart-contract candidate remains a separate track; no dataset was acquired, no labels admitted, and no model/Chain2Wire metrics have been produced.


## Documentation reconciliation — PR #123
PR #123 merged as `7a06cd70162d03758ec6629109d2d19bc8085f69`, aligning README, changelog, Render runbook and M2 integration guide with the merged PR #119/#121 local npm analysis routes and the current Free Render deployment. Its four checks passed: application/CPU CI, Python dependency audit, dashboard dependency audit and live CISA feed compatibility. This was documentation-only and did not change deployment resources or runtime behavior.
