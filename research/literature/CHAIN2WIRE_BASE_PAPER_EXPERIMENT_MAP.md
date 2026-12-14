# Base-paper mapping and comparative experiment plan

**Code baseline:** `main` at `a6cdf5621ab0c26fd0e0b7c781a6dd96d28b2e78` (includes the PR #121 bounded in-memory npm archive reader and PR #123 release-documentation reconciliation; the functional graph-analysis baseline is `72190e4bfa69bb5ce41d988b7c411e9407cb1377`). This implementation does not expose a public graph API, train a graph model, or establish candidate precision/recall.
**Role:** an implementation and experiment map; not a systematic literature review and not a novelty claim.



## PR #114 — static candidate evidence boundary

The current code baseline can optionally publish parser/rule sink candidates from local `/analyze/code` requests into typed SOC evidence records. The SOC stores candidate metadata and digests, not source snippets. A dedicated writer credential protects the batch endpoint; reads require the SOC read token. Candidate IDs bind scenario, PR/commit/build/container, source ecosystem, source/evidence hashes, graph/node/rule/sink and extractor version. Exact retries are idempotent; a changed build or extractor context receives a different ID.

The graph-analysis POST routes now accept loopback clients by default and require a separate `GRAPH_API_TOKEN` for remote use, alongside HTTPS termination. The integration is tested through a real Uvicorn TCP listener and local SQLite read-back. It does not run on Render, does not execute package source, and does not turn a static candidate into a vulnerability label or detector alert. This is evidence plumbing, not evaluation evidence.

## Overall architectural comparator — CrossHound

CrossHound is the closest whole-system comparator because it joins host- and network-side provenance and reconstructs multi-source attack paths. Its published OpTC/LANL findings belong to its authors and have not been reproduced by Chain2Wire.

| Dimension | CrossHound | Chain2Wire current implementation | Required experiment |
|---|---|---|---|
| Host/runtime source | Host provenance events | Typed CI/build/container and deterministic verifier records | Define trace/incident identity and label mapping |
| Network source | Network sensor flows | Payload-minimised Zeek/PCAP flow summaries | Preserve capture/flow lineage and time semantics |
| Correlation | Endpoint and temporal evidence | Typed exact identifiers/shared evidence references; time alone does not create an edge | Compare exact-identity vs endpoint/time baselines under missing IDs, NAT, clock skew and identifier reuse |
| Path reconstruction | Candidate anomalous activity and attack paths | Explicit evidence graph with typed edges | Score candidate edge precision/recall and path accuracy against independent ground truth |
| Decision | Investigation context | Investigator–Challenger–Judge with deterministic verifier-binding completeness | Measure false escalation, false dismissal, abstention and evidence completeness |

Exact-ID correlation is a conservative engineering contract, not proven superior correlation. It may reduce false joins while increasing orphan evidence; measure both.

## Subsystem literature-to-code map

### ProfMal — package/static/dynamic analysis
Use as a package-analysis comparator: heterogeneous package metadata, dependency lineage and dynamic observations. Chain2Wire's OpenSSF/Datadog feeds are positive-only SBOM analyst context, not the trained ProfMal detector. M4 is fixed-fixture verification, not dynamic package execution at scale.

### MalPacDetector — LLM-generated package features

Use as a package-level feature-generation comparator, not as an assumption that Chain2Wire needs an LLM in its detection path. The reported MalnpmDB contains 3,258 manually confirmed malicious packages (two researchers, with a third reviewer for disputes) and 4,051 popular packages heuristically treated as benign. The authors report stratified four-fold cross-validation; this is not equivalent to a package-family/maintainer-grouped or temporal holdout. Their reported precision/FPR/FNR/F1 values belong to that dataset and evaluation split. The authors also state that advanced obfuscation and dynamic behaviour remain limitations, and that the method performs less impressively on Python due to limited sample volume/diversity. A fair Chain2Wire comparison would need a rights-cleared package dataset, package-family/version-grouped train/test splits, time holdout, a fixed prompt/model version, and reproducible feature extraction. Current parser candidates are deterministic rule context, not LLM-derived features.

### DySec — eBPF install-time behaviour
Use to frame host runtime instrumentation and observable system-call/filesystem/network behaviour. Chain2Wire does not currently implement DySec's eBPF monitor. Never run untrusted packages in the ordinary shared-kernel Docker fixture. A future runtime study needs a separately threat-modelled isolation boundary, zero credentials, restricted egress, no secrets and independent review.

### HyperVision — encrypted traffic interaction graphs
Use as an encrypted-flow graph comparator. Current Wire ML/parser modules provide features and drift experiments, but there is no admitted malicious encrypted-flow corpus or trained checkpoint with public test metrics. CESNET application categories are not malware/attack labels; a drift signal is not a malicious-flow verdict.

### Alert2Vec — SOC alert representation
Use as a representation/prioritisation comparator. Current triage is evidence-policy-driven. No Alert2Vec-like trained embedding/alert classifier or independently labelled incident benchmark has been reproduced. Compare representation-only, text-only and evidence-gated policies only on independent incident labels.

### Smart-contract deep-learning / expert-rule literature
Use the IEEE Access expert-rule paper and survey to position static/learned vulnerability candidates relative to Foundry invariant/exploit outcomes. A passing test suite is bounded evidence for the tested harness, not a complete “no vulnerabilities” label. Report timeout, harness error and inconclusive outcomes separately.

## Experimental unit, baselines and metrics

| Track | Unit | Baselines | Primary measures | Current evidence ceiling |
|---|---|---|---|---|
| Provenance graph | Incident/trace | Endpoint tuple + time; exact-ID only; isolated source | Edge precision/recall, false-link rate, orphan rate, path accuracy, coverage | Mechanism/fixtures only; no joined independently-labelled public incident set |
| Package/code | Package release + family | Metadata-only, static-only, prior-version control | PR-AUC, recall at fixed FPR, family-disjoint F1, abstention/coverage | Positive-only SBOM context; no balanced audited benchmark |
| Encrypted network | Capture/session/host group | Flow-only, simple statistical baseline | PR-AUC, per-class recall, false alarms, latency, temporal generalisation | Parser and synthetic drift smoke only |
| SOC decision | Independently-labelled incident bundle | Single/text-only triage; multi-agent text-only | False escalation/dismissal, abstention, unsupported claims, evidence completeness | Deterministic policy regression; no independent real incident labels |
| Smart contract | Contract/source lineage group | Static rule, ML candidate, deterministic verifier | Vulnerability-class PR-AUC, exploit confirmation, false positives, inconclusive rate | Fixed fixtures and candidate extraction only |

## Pre-registration and anti-leakage requirements

1. Keep subsystem datasets separate unless a public source provides an auditable join key and independent incident ground truth; do not fabricate a unified benchmark by concatenating unrelated corpora.
2. Split by package family/repository/maintainer, host/session, incident, contract/repository lineage as applicable. Use chronological holdouts. Never randomly split correlated events or sliding windows.
3. Preserve `malicious`, `neutral/no malware discovered`, `presumed benign`, `verified benign`, and `unknown` as distinct labels. Absence of an advisory or detection is not a benign label.
4. Tune thresholds on validation only. Report prevalence, per-group results, confidence intervals, coverage/abstention and all excluded/inconclusive samples.
5. Preserve raw held-out predictions and a deterministic split manifest linked to a pinned code commit and extractor/model version.
6. Keep engineering interoperability (parser compatibility, relay delivery, HTTP smoke, feed ingestion) outside model performance tables.
7. Report negative results and protocol deviations, not only successful ablations.

## Current status and claim boundary

- PR #98 adds a versioned Sigma-derived evidence transport path, but a Sigma match remains context and not ground truth.
- PR #103 makes incomplete verifier references abstain. Explicit identity binding is not proof of causal correlation or independent behavioural validation.
- M6/M8 synthetic scenario fixtures test decision-policy mechanics only.
- No public dataset model is trained; no GNN/TCN/GraphSAGE performance is reported.
- No end-to-end orchestrator combines code-graph, encrypted-flow and verifier results from every incoming PR/build/telemetry record.
- There is no claim that Chain2Wire outperforms CrossHound, ProfMal, DySec, HyperVision or Alert2Vec.

The defensible current contribution is an evidence-governed architecture and a falsifiable evaluation plan. Performance novelty remains unproven pending an admitted, licensed, independently-labelled corpus and reproducible group-held-out evaluation.

## Additional privilege boundary

PR #103 enforces explicit verifier-reference coverage for all code/flow detector alerts before an automatic SOC disposition. PR #106 requires a dedicated credential to submit verifier records. These measures address missing identity references and privilege separation, respectively; neither is a cryptographic attestation or independent behavioral confirmation. Report them separately.


## PR #116 — operator inventory, not detection

The local dashboard now has a read-only `/code-candidates` page for inspecting stored candidate context. Access is split between a UI operator bearer credential and a SOC read credential that remains server-side. The route is disabled unless both secrets are configured; it is no-store, bounds result limits, rejects unauthorized requests and returns no source snippets. The client verifies every returned record remains `code_static_candidate`, `static_candidate_not_a_verdict`, `verified=false`, `model_scored=false`, and carries no alert/source fields.

This is an operator UX/access-control feature only. It does not alter detector logic, train a model, validate candidate exploitability, or provide evidence-retention guarantees. Render's environment-variable name inventory lists the candidate UI token on the dashboard and a SOC API read token on both services. Secret values and an authenticated public session were not verified. The SOC API remains read-only, has no candidate-writer token, and the graph publisher is not deployed; hosted candidate writes remain disabled and the inventory may be empty.


## PR #119 — merged bounded package-level static candidate analysis

PR #119 merged as `a808cd4ae1d5760bb65c89c426d6e555af383361` and adds `POST /analyze/package` to the local Tree-Sitter graph API. It accepts a root `package.json` plus bounded JavaScript/TypeScript source files, validates package identity/path/size limits, parses npm lifecycle declarations and existing static sink rules, and can optionally publish source-free candidate metadata using the dedicated local SOC writer credential.

The route does not accept archives, download packages, install dependencies, execute npm scripts, invoke Node.js, or load/train a GNN. Lifecycle declarations and source sinks are capability/context indicators only. All results remain `static_candidate_not_a_verdict`, `verified=false`, `model_scored=false`; they do not create detector alerts. The route is not deployed on Render, and the hosted SOC API remains read-only without candidate-writer credentials.

Exact PR-head CI passed **533 tests, 11 skipped, 1 warning**; Python and dashboard dependency audits passed. Post-merge main workflows for application CI, dependency audit, Redpanda relay runtime smoke and Sigstore provenance also passed. These verify the bounded parser/API and established project engineering paths, not malware-detection performance.

The ASE 2026 npm benchmark is the leading dataset candidate for this route, but it is not admitted. The paper reports 6,420 expert-adjudicated malicious versions across 4,286 packages and 7,288 popular latest-version packages screened against OSV/Snyk. The replication archive README describes 6,546 malicious tarballs and 7,132 benign names. Inspection of the replication's `npmscan/ingest/ase.py` shows every `zip_malware/*.tgz` member is passed through as a MALICIOUS sample; the copied behavior-label CSV is not used to filter that manifest to the 6,420 final adjudicated versions. The extra tarballs therefore lack demonstrated final expert-adjudication lineage. Rights, file inventory, package/version mapping and label semantics remain unresolved; no archive was downloaded and no Chain2Wire package metric is claimed.


## DIVE smart-contract dataset candidate

The DIVE dataset is a candidate for a separate Solidity/static-code experiment, not a complete cross-layer SOC benchmark. The paper's collection funnel is 32,766 queried SC addresses → 23,228 with complete data from all three Etherscan APIs → 22,330 analysed by at least one tool. The final contracts cover 2016–2024; the paper reports 221 pre-deployment and 176 post-deployment features. There are exactly eight DASP-aligned vulnerability labels (Reentrancy, Access control, Arithmetic issues, Unchecked low-level calls, DoS, Bad randomness, Front running and Time manipulation); Short address attack and Unknown unknowns are excluded, and there is no separate Safe label. A per-tool zero means no finding, not verified-benign. Six analyzers feed Power-based voting and source-evidence post-hoc filtering; these are not manually audited labels, and the paper gives no formal empirical precision/recall estimates. The dataset is CC BY 4.0, while the separately released framework code is CC BY-NC 4.0.

The published 15.47% shared normalized opcode skeleton rate (3,455 contracts; largest repeated family 241) creates a substantial leakage risk. Evaluation must use source and normalized-opcode family grouping, contract/proxy/clone lineage checks, plus chronological holdout by deployment year and compiler version. Multi-label imbalance and co-occurrence must be preserved and reported. The Data Records section describes raw API outputs, cleaned/preprocessed data and contract labels, in CSV/XLSX/Solidity/JSON formats, with a feature registry and profiling/EDA information. Exact Zenodo files, bytes and checksums were not acquired; source-level SPDX/LicenseType rights remain to be inspected. DIVE remains a high-priority candidate, not admitted. The current graph extractor advertises Solidity grammar support, but the npm `/analyze/package` route is specific to JavaScript/TypeScript; a DIVE-specific input/label adapter is not yet implemented.

Primary references: [Scientific Data article](https://doi.org/10.1038/s41597-026-07025-5), [Zenodo dataset DOI](https://doi.org/10.5281/zenodo.18519253). These support dataset-level claims; they are not Chain2Wire experimental evidence.

## PR #121 — merged bounded in-memory npm archive reader

PR #121 merged as `72190e4bfa69bb5ce41d988b7c411e9407cb1377` and adds `POST /analyze/package/archive` to the local graph service. It reads a compressed npm gzip tar stream in memory (10 MiB compressed, 32 MiB expanded tar stream, 24 MiB total declared regular-file content, 1,000 members, 50 retained files, 1 MiB/file and 4 MiB aggregate selected source). It rejects unsafe/duplicate paths and duplicate root manifests; skips links, non-regular members and unsupported content; and passes only UTF-8 `package.json` plus JS/TS source to PR #119's bounded package analyzer. It never writes extracted files or runs package code.

The final exact-head CI passed **544 tests, 11 skipped, 1 warning**; both Python and dashboard dependency audits passed. The CRC regression exposed that `tarfile` may stop at tar end-of-archive before the gzip footer is read. The final implementation drains the same bounded decompressor to EOF, forcing CRC/ISIZE verification, with a corrupt-CRC regression test. This is a bounded static evidence input—not a malware sandbox or verdict engine—and is not deployed on Render.


## Release baseline after PR #123
The current main baseline is `b4e503640252c48781e3378f689b3335e623c18d`. PR #126 made the rate-limit app-factory test deterministic without changing production quotas; PR #127 added a pinned SmartBugs Curated static preflight and PR #128 added run identity/concurrency controls. The Render API/dashboard remain Free and read-only; local graph/npm endpoints are not hosted. The SmartBugs parser preflight imported 143/143 contracts, but no model training or performance evaluation was performed.

## SmartBugs Curated — constrained localization input

The importer maps upstream vulnerable source lines to Tree-sitter syntax nodes and produces weak node-level supervision. The pinned preflight (run `49000179509`) parsed all 143 manifest contracts (0 skipped), yielding 72,028 syntax nodes and 212 annotated positive nodes, split 100/21/22 by contract. It is useful for parser coverage and annotation localization only. It is not a balanced corpus: unannotated nodes are not verified-safe negatives. Exact-source-SHA grouping does not guarantee clone/template/repository family separation. All 143 source files lacked SPDX declarations; the upstream repository licence does not cover these contract files, and per-file licences remain `UNREVIEWED` with `license_verified=false`. Source and graph JSONL were deleted from the ephemeral runner; only aggregate report retained. No model was trained and no detection metric was computed.


## Solidity generic API path — PR #125
The generic graph endpoint `POST /analyze/code` is now covered end-to-end for Solidity sources, including extension inference from `.sol`, explicit language selection, and the existing `SOL-CALL-001`, `SOL-CALL-002`, and `SOL-DESTROY-001` sink rules. This confirms the parser/API can surface a small set of operation candidates with file/line context. It does **not** prove a vulnerability and does not implement reentrancy/dataflow reasoning, symbolic execution, access-control analysis, or a DIVE label adapter. Do not compare these sink indicators to DIVE's eight tool-derived labels as if they were equivalent. Exact PR-head CI passed 546 tests, 11 skipped, 1 warning, with both dependency audits passing. No dataset or model results exist.

## DIVE weak-label baseline protocol

DIVE supports a separate smart-contract tabular sub-track. The two selected archives have passed integrity and exact ID joins. Main run `49003497954` found 19,516 conservative opcode-feature families (725 repeated groups, 3,539 rows in repeated groups, largest 241) and 208 groups spanning multiple deployment years. The split is frozen by the latest deployment year of each family: train ≤2020, validation 2021–2023, test 2024 (8,480 / 9,634 / 4,216 contracts). Identical opcode-feature vectors are grouped across the pre- and post-deployment tables. This proxy may over-merge different bytecode sequences and does not find source/proxy/repository clones.

Primary model target: agreement with the eight DIVE consensus labels. Use pre-deployment features only, excluding contract ID and timestamp predictors; keep post-deployment features a separately labelled hindsight comparator. Tune model hyperparameters and thresholds on train/validation only; evaluate test once. Report per-label AP/precision/recall/F1, macro/micro aggregation and family-cluster bootstrap uncertainty, compared against label-prevalence baselines. The rare Front Running class has 9 validation and 11 test positive families and therefore requires a strong uncertainty caveat. No model, checkpoint or metric currently exists.


## 14 December 2026 current-main reconciliation

The current application also includes the merged isolated DEMO/LIVE runtime, fixed-tenant PostgreSQL RLS, DEMO reset privilege enforcement and in-cluster LIVE object-store recovery. See docs/research/RESEARCH_STATUS_2026-12-14.md and docs/live/PRODUCTION_READINESS.md. These integrations do not change the empirical status in the comparison table: no admitted public-data model, no joined independently-labelled incident set and no Chain2Wire detection-performance claim. Exact-ID correlation remains a conservative contract whose recall/coverage trade-off must be measured against fair baselines; it is not assumed superior.
