# Dataset candidate screen — 12 December 2026

**Purpose:** determine whether currently discoverable public data can support a real-data Chain2Wire research track without weakening the rights, label, safety, or zero-purchase gates.

**Result:** four candidates reviewed; none admitted for training or detection-performance evaluation. No corpus was downloaded, no package was installed or executed, and no labels were promoted to ground truth.

## 1. DARPA Operationally Transparent Cyber (OpTC)

**Source:** [FiveDirections/OpTC-data](https://github.com/FiveDirections/OpTC-data). The public release README says DARPA released the files into the public domain, describes approximately one terabyte of compressed JSON-compatible telemetry from a two-week instrumented evaluation, and notes that data were collected from 500 rather than the 1,000 planned hosts. The environment ran benign traffic continuously while a red team injected malware. It includes endpoint eCAR records, Bro network sensor data, and an OpTC red-team ground-truth PDF; the `ecar-bro` folder supports pivots between endpoint and network records.

**Potential value:** the strongest current candidate for a bounded end-to-end cross-layer experiment. It offers both red-team ground truth and endpoint/network sources, which is much closer to the CrossHound research question than isolated package or flow corpora.

**Risks / unresolved gates:**
- The full source is approximately 1 TB compressed and hosted outside the repository. It is not suitable for CI, laptop download, or automatic bulk ingestion.
- The release describes research-prototype data and explicitly disclaims correctness/usefulness warranties; the separate `errata.md` must be audited.
- The ground-truth PDF must be mapped to stable event, endpoint, flow, time and scenario identities. A red-team narrative is not automatically row-level labels.
- Pin the exact release inventory and each selected file's size/SHA-256; record time-zone/clock semantics, missingness, duplicates and host coverage.
- Do not cherry-pick only easy attack events after seeing model outcomes. Define sampling and split policy before scoring.
- Public-domain status applies to the DARPA release; separately inspect notices and terms for any embedded third-party artefacts or tools.

**Decision:** high-priority candidate, not admitted. First acquire only a deliberately bounded, checksummed, ground-truth-linked slice after a full inventory confirms the slice is manageable and legally clear. If only the incomplete `short` partition is small, do not substitute it for the complete evaluation partition without documenting missing-data bias.

## 2. LANL Unified Host-and-Network Dataset (2017)

**Source:** [official LANL dataset page](https://csr.lanl.gov/data/2017/) and [COMIDDS dataset catalogue](https://fkie-cad.github.io/COMIDDS/content/datasets/unified_host_and_network_dataset/).

**Verified description:** approximately 90 days of LANL production-network data. Host events are Windows event JSONL, including authentication and process activity; network events are NetFlow CSV. De-identified device identities match across host and network data. LANL states that it waived copyright and related rights to the extent possible under law. The download page asks users to provide an email address and intended-use description. The independent catalogue describes both host and network datasets as unlabelled, no attack categories, and no known attacks in the period.

**Potential value:** test real-world schema handling, host identity joins, network/host temporal coverage, parser failures and orphan-event rates. Exact device identity matching is stronger than endpoint names inferred from unstructured text, but the dataset does not provide a ground-truth causal edge for every host-flow pair.

**Risks / unresolved gates:**
- No malicious events or incident labels are present; absence of known attacks does not certify every event as benign.
- Matching device IDs do not prove that an individual process caused a particular network flow.
- The official access form requires an intended-use statement; no form was submitted on the researcher's behalf.
- Download links can be unavailable. Verify exact selected daily file inventory and checksums before any acquisition.
- Preserve de-identification; do not attempt re-identification or enrich user/device identities externally.

**Decision:** candidate for ingestion and unlabelled correlation-coverage analysis only. It cannot validate attack recall, detection precision, false-positive rate or attack-path truth. No data acquired.

## 3. MalwareBench — package malware benchmark

**Source:** [MalwareBench project](https://github.com/MalwareBench); [Zenodo sample record](https://zenodo.org/records/10573494).

**Verified description:** the public project README describes 20,792 npm/PyPI packages, including 6,659 labelled malware. It defines the other label as “Neutral” packages with no discovered malware. It says full data access is provided on reasonable request because real-world malware may contain sensitive content. A small metadata sample is published on Zenodo.

**Potential value:** a potentially useful package-level corpus with both labelled groups and family/version metadata.

**Risks / unresolved gates:**
- “No discovered malware” is not equivalent to independently proven benign; false-negative contamination is possible.
- The full dataset is access-gated. The public Zenodo sample is metadata, not a licence for all package source/archive contents.
- Source code and packages have third-party licensing and safety risks; static inspection only unless an independently approved sandbox boundary is built.
- Confirm the exact upstream version/commit, label adjudication, ecosystem breakdown, family/maintainer grouping and acquisition/redistribution terms.

**Decision:** candidate only. Request/obtain author-approved access and exact terms before considering import. Do not bypass the request gate, scrape mirrors, or execute packages.

## 4. Malicious NPM Package Detection Dataset — Mendeley V2

**Source:** [Mendeley Data V2, DOI 10.17632/6tc8wrp62g.2](https://data.mendeley.com/datasets/6tc8wrp62g/2); [NLM Dataset Catalog record](https://datasetcatalog.nlm.nih.gov/dataset?q=0003280518).

**Verified description:** Version 2 was published 6 September 2026; the record lists a 20.5 MB `MaliciousNPM.zip`, describes extracted JavaScript source files in malicious/benign labelled folders, and records CC BY 4.0. The NLM catalogue reports no associated publication.

**Potential value:** small enough for a bounded static-source experiment in an isolated research runner, after content-level audit.

**Risks / unresolved gates:**
- The metadata page does not identify the package names/versions, source URLs, collection snapshot, labeler/adjudication rules, class counts or duplicate/family construction.
- “Benign” semantics are not documented at the record level; do not assume absence of an advisory proves safety.
- The dataset-level CC BY 4.0 record does not automatically relicense third-party JavaScript source files contained in the archive. Inspect per-file notices and package source licences.
- Acquire the exact V2 archive only after a full file inventory can be recorded; compute archive and extracted-file SHA-256, then reconcile every label to a package/version/source identity.
- The description mentions phishing URL identification; ensure there is no out-of-scope sensitive data, URL credentials or unsafe payload. Treat source as untrusted text and never run install scripts.

**Decision:** promising small candidate, not admitted. It becomes eligible only after content-level label, identity, rights and duplicate audits. No archive was acquired and no hash is available yet.

## 5. Evaluation design lessons from 2026 literature

- [Metadata Compressibility and Evaluation Bias in Malicious Package Detection for NPM and PyPI](https://www.mdpi.com/2624-800X/6/5/160) distinguishes presumed-benign samples from verified benign packages and uses package/maintainer/name-similarity grouping plus temporal evaluation.
- [Version context and control construction in machine learning detection of malicious package updates across npm and PyPI](https://www.nature.com/articles/s41598-026-71750-5) illustrates pairing a reported-malicious package version with its immediate predecessor as a candidate control and using package-grouped and temporal splits.

These are design references, not a substitute for source-data audit. A previous version can still be compromised or suspicious, and no-advisory is still not synonymous with verified benign.

## 6. Recommended next data sequence

1. **OpTC:** inspect the exact manifest and errata; identify a modest set of full-fidelity attack and benign files with event/flow ground-truth mapping; hash before parser ingestion. Do not mirror the 1 TB release.
2. **LANL:** only request access if normal background and identity-join coverage will materially improve the experiment. Use it for parser/coverage stress, not attack evaluation.
3. **MalwareBench:** author-approved access could provide a stronger package candidate. Record the neutral label as “no malware discovered” and conduct independent negative review.
4. **Mendeley V2:** if it remains directly accessible, audit the archive and package/version lineage before use; reject labels that cannot be traced to the source artefact.

## 7. Acceptance checklist (all mandatory)

- [ ] exact source URI, release/version/commit and acquisition time
- [ ] declared licence and per-source/per-file rights; redistribution separately recorded
- [ ] archive and selected-file byte sizes plus SHA-256
- [ ] original label vocabulary, annotator/source, adjudication and unknown semantics
- [ ] package/host/session/incident identity and duplicate/family groups
- [ ] pre-registered train/validation/test and chronological holdout manifest
- [ ] parser/extractor version, exclusions, malformed records, missingness and resource ceiling
- [ ] privacy/sensitive data screen; no secrets, PII or re-identification
- [ ] static-only package handling; no install, execution or network callbacks
- [ ] evidence artifact and raw held-out predictions linked to a pinned project commit
- [ ] no fees, paid compute, billing enablement or laptop data dump

Until each applicable item is complete, keep the source as an unevaluated candidate.
