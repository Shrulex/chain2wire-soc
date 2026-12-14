# Chain2Wire-SOC research protocol

**Version:** 0.1.0  
**Protocol date:** 12 December 2026  
**Status:** pre-registration draft; public-data performance gate remains closed. Reconciled to application main on 14 December 2026.  
**Code branch:** main at `e0f0dae59248d3f1d8b5778798abce4698bff0f3` (includes PR #114's context-only static candidate evidence bridge, dedicated candidate credentials, local graph API access boundary and loopback HTTP integration regression).

## 1. Research question

Does combining (a) code and build provenance, (b) privacy-bounded runtime/network observations, (c) explicit cross-source identity links, and (d) independently measured deterministic verification improve the correctness and auditability of multi-stage SOC triage compared with isolated detectors and text-only alert reasoning?

The hypothesis must be tested by component and by evidence class. A single dataset cannot be assumed to contain package/build provenance, endpoint telemetry, encrypted flows, smart-contract exploit traces and SOC decisions with aligned labels.

## 2. Pre-registered hypotheses

- **H1 — provenance linkage:** explicit stable identifiers and exact evidence references reduce incorrect cross-source edges compared with tuple/time-window or weak-fallback matching, but may lower link recall when upstream events omit identifiers.
- **H2 — evidence-gated triage:** deterministic verdicts and the Investigator/Challenger/Judge policy reduce unsupported escalations and false dismissals compared with score-only and text-only triage, at a possible cost in unresolved cases or analyst-review rate.
- **H3 — runtime corroboration:** combining static package/code signals with safely obtained runtime observations improves detection over either evidence source alone, only when the evaluation data are independently labelled and package execution is performed in an approved isolation environment.
- **H4 — encrypted-flow contribution:** flow-interaction structure may add information beyond single-flow summary features for a separately defined traffic task; distribution drift alone must not be interpreted as maliciousness.
- **H5 — contract verification:** learned/static candidates followed by deterministic Foundry invariant outcomes improve the reliability of contract-security disposition compared with either learned scores or tests alone. A fixture result is mechanism validation, not vulnerability-detector performance.

No hypothesis is accepted from software tests alone.

## 3. Evaluation units and boundaries

Use five separate evaluation tracks unless a genuinely joined dataset with stable identifiers is admitted:

1. **Provenance correlation:** a candidate edge or source-to-evidence association is the unit. Independent grouping is by incident/session/trace or provenance family, not individual pair if pairs share identifiers.
2. **Package/code detection:** one package release/version or source lineage group is the unit. npm and PyPI tasks remain separate until label semantics are demonstrably compatible.
3. **Encrypted traffic:** one capture/session/host group is the unit. APP/service classification is not maliciousness detection.
4. **Smart contracts:** one contract/source/opcode lineage group or verified exploit scenario is the unit. Do not mix different vulnerability classes into an undocumented generic safe/unsafe label.
5. **SOC triage:** one independently labelled incident/evidence bundle is the unit. Synthetic policy fixtures are only for deterministic regression tests.

The M4 verifier currently supports fixed repository-owned fixtures. Do not feed arbitrary third-party packages or genuine malware to the current shared-kernel container.

## 4. Dataset admission contract

Before importing data, create a manifest record containing:

- dataset name, publisher, stable landing page and immutable release/version/commit;
- exact files selected, byte size and SHA-256 for each file and archive;
- licence for dataset and separately for source code, images, labels and third-party content;
- access and redistribution conditions, attribution and permitted use;
- collection window, source ecosystem/protocol, sampling frame and unit of observation;
- label definitions, who/what produced them, adjudication evidence, known false positives/negatives and unknown-label semantics;
- class balance at row and independent-group levels;
- exclusions, malformed records, withdrawn labels and parser failures;
- deduplication/family grouping and split-manifest SHA-256;
- privacy review and confirmation that packet payloads, credentials, secrets and personal data are not retained;
- acquisition environment and confirmation that no payment or paid resource was used.

Fail closed when a required licence, source checksum, label definition or split group is unknown. Positive-only sources can be admitted for analyst context, but not balanced training/evaluation.

## 5. Candidate data decisions as of this protocol date

### 5.1 OpenSSF Malicious Packages

The current main branch admits a pinned OpenSSF OSV metadata snapshot for local SBOM analyst context. PR #98 additionally makes validated Sigma matches first-class derived SOC evidence events using an exact source-event link; those matches remain context-only and do not create an incident or automatic response. It retains active MAL report identifiers, exact package identities and explicit affected versions, excludes withdrawn reports, hashes source reports and does not acquire or execute package archives.

**Permitted role:** positive threat-intelligence context for exact-version SBOM candidate review.

**Not permitted role:** benign/malicious classifier training, performance evaluation, precision/recall/F1 or false-positive estimation. The admitted feed is positive-only, upstream-adjudicated, not independently relabelled, and absence is inconclusive. SBOM metadata also does not prove the registry from which a same-name package was fetched.

### 5.2 DIVE smart-contract dataset

Candidate paper: Alsunaidi et al., *DIVE: A Multi-Label Smart Contract Vulnerability Dataset*, Scientific Data 13, Article 664 (12 March 2026), DOI [10.1038/s41597-026-07025-5](https://doi.org/10.1038/s41597-026-07025-5). Dataset DOI: [10.5281/zenodo.18519253](https://doi.org/10.5281/zenodo.18519253).

The article reports a collection funnel of 32,766 queried addresses, 23,228 with complete returns from three Etherscan APIs, and 22,330 analysed by at least one tool. The final dataset contains exactly eight DASP-aligned vulnerability labels: Reentrancy, Access control, Arithmetic issues, Unchecked low-level calls, DoS, Bad randomness, Front running and Time manipulation. Short address attack and Unknown unknowns are excluded; the schema does not define a separate Safe label. A tool's 0/no finding is not proof of safety. The article reports 221 pre-deployment and 176 post-deployment features. Labels use six analyzers and Power-based voting followed by post-hoc filtering; the paper reports corrections to some category false positives and warns that opcode-structure duplicates can inflate results.

**Status:** feature/label archive integrity and schemas have been verified in bounded ephemeral GitHub runners, but DIVE is still not admitted for predictive evaluation. Record run `49001244338` verified record ID 18519253 and dataset-level CC BY 4.0. Schema run `49002085450` verified publisher MD5 and computed SHA-256 for the selected preprocessed archive (`2b8891c25d79f2a6b92a8cc458637302e2936f7534bc130524672dca91720df8`) and labels archive (`fba327761d8aec2b75c19acf97211f85a83e48fa900304ca942a8a7ed863baaf`). The consensus-label table has 22,330 rows/unique IDs and eight targets; the two feature tables have 22,330 rows/unique IDs each and 177/222 columns. The analyzer-level table has 26,071 rows and 3,741 repeated-ID rows. Category positive counts are recorded in the candidate screen/manifest. The raw data and EDA/profiling archives were not downloaded. Main run `49002597741` of the PR #133 cross-table hashed-ID check verified exact set equality: all 22,330 consensus-label IDs match each of the two feature-table ID sets (100% coverage; Jaccard 1.0; equal sets). Raw IDs/digests were not retained. Before training, still audit numeric feature quality, exact feature-vector duplicate groups, and any available opcode/source/proxy/clone lineage; also establish whether `timeStamp` is a valid deployment-time field before using a temporal holdout. The paper's 15.47% repeated opcode-skeleton rate makes random row splits invalid. Labels remain tool-consensus annotations, not independently audited ground truth; a zero means not labelled by the tool-vote process, not secure. For Reentrancy one-vs-rest, label 0 must mean “not labelled Reentrancy by this dataset”, not “secure”.

The dataset article states CC BY 4.0 for the dataset; the separately released framework is CC BY-NC 4.0. Do not copy the framework into this repository under the dataset licence.

### 5.3 SmartBugs Curated

Use only for weakly supervised vulnerable-line localization exploration unless per-file source licenses and annotations are independently reviewed. Unannotated lines are not verified benign. No performance claim is authorised from this source as currently admitted.

### 5.4 CESNET-QUIC22 and encrypted traffic

The CESNET-QUIC22 candidate remains rights-gated and no real cached corpus has been evaluated. If access and data-use terms become clear, begin with a small documented sample and treat APP labels as application/service labels. They are not malicious traffic ground truth. Keep attack detection separate and require an independently labelled malicious-flow source.

### 5.5 Package feed and arbitrary execution

Datadog and OpenSSF package manifests are useful positive-only threat context. They do not authorise downloading, installing or executing the underlying packages. A future package behaviour benchmark requires a reviewed source corpus, safe isolation, package/version/lineage grouping and independent negative labels.

## 6. Baselines and ablations

Keep the operational pipeline unchanged; evaluation baselines do not weaken production disposition policy.

| ID | Comparator | Question |
|---|---|---|
| B0 | simple rule / majority baseline | How much does the task achieve without learned components? |
| B1 | code/package-only | What does source evidence contribute alone? |
| B2 | flow-only | What does network evidence contribute alone? |
| B3 | score fusion without deterministic verifier | What does the verification gate add? |
| B4 | one text-only investigator | Does structured evidence change unsupported claims? |
| B5 | text-only Investigator/Challenger/Judge | Does deterministic evidence verification add value beyond dialectical text? |
| B6 | full evidence-gated pipeline | Does the proposed system improve adjudication on joined evidence bundles? |
| B7 | drift-only | Does the monitor detect distribution change without asserting maliciousness? |
| B8 | frozen versus gated adaptation | Is adaptation useful without contaminating labels or learning from untrusted traffic? |

For provenance, compare exact stable-ID/evidence-reference matches with endpoint-tuple plus time-window linkage, scenario grouping and conservative abstention. Make matching semantics explicit and record all unmatched/orphan evidence.

## 7. Metrics and statistical reporting

### Provenance and correlation
- Edge precision, recall and F1; false-link rate; orphan/coverage rate; false causal-link count.
- Report separately by identifier availability, clock skew, NAT, endpoint reuse, delayed/missing telemetry and evidence-reference conflicts.
- Confidence intervals must be bootstrapped by incident/trace/provenance family, not by correlated edge pairs.

### Package, graph and traffic classifiers
- Primary metric: PR-AUC when classes are imbalanced.
- Secondary: recall at a pre-registered false-positive rate, precision, F1, ROC-AUC, per-class confusion counts, calibration and inference/feature-extraction latency.
- Report coverage and abstention for samples that cannot safely execute or cannot be parsed.
- Split by source/package family/contract lineage/capture session and chronological cutoff where appropriate.

### SOC decisions
- False escalation, false dismissal, correct decision, abstention/unresolved rate, human-review rate, evidence completeness, unsupported-claim rate and decision latency.
- Treat ambiguous or incomplete evidence as a separate review/abstain outcome; do not force it into benign or malicious labels.

### Required statistical disclosures
- sample and independent-group counts per class/split;
- test-set prevalence, exclusions and missingness;
- thresholds selected only on validation;
- group-level uncertainty intervals;
- seeds and repeat runs where feasible;
- all failed runs, null results and protocol deviations.

Do not report statistical significance from small fixture samples. Accuracy alone is insufficient on imbalanced data.

## 8. Synthetic mechanism tests versus empirical results

Synthetic tests are permitted for parser, schema, retry/idempotency, security-boundary, deterministic-verdict and policy regression. They must carry the label **synthetic mechanism evidence** in reports and manuscript tables.

The main branch records prior M6 synthetic ablations and a 2,400-pair/24-condition synthetic provenance stress test on the separate research branch. These can justify that a mechanism executes under controlled cases; they cannot justify generalisation, field false-positive rates, maliciousness detection accuracy or superiority over published baselines.

Engineering integration evidence (CI, real upstream feed compatibility, real telemetry parser smoke, live broker/relay and Render route checks) must be reported as interoperability/operational evidence, not ML metrics.

## 9. Reproducibility package

Each experiment should emit:
- immutable source commit and code version;
- dataset manifest and per-file checksums;
- split manifest, grouping algorithm/version and SHA-256;
- config, random seed, environment/dependency lock;
- predictions and decision trace for every held-out unit;
- raw confusion counts and metrics script version;
- stdout/stderr logs, exit status and run URL/artifact ID;
- resource/time consumption and any free-tier quota caveat.

No experiment is complete merely because a workflow says “success”; inspect the output artifact and confirm it contains predictions, split identity, metrics and provenance.

## 10. Compute and safety envelope

- No paid cloud compute, GPU endpoint, hosted database, paid LLM API, subscription, or payment method.
- Use existing GitHub Actions CPU runs for bounded tests and no large dataset downloads.
- A free notebook is optional only when its quota/storage are confirmed; no continuous workflow may depend on it.
- Do not stage large archives or model weights on the laptop.
- Do not run genuine malware or arbitrary third-party packages in the current M4 container.
- Do not add a Docker socket mount to untrusted worker containers or claim shared-kernel containers are VM-grade isolation.
- Render remains a read-only empty-state research demo on ephemeral SQLite storage; do not upload real or irreplaceable telemetry there.

## 11. Exit criteria for a defensible empirical paper

A paper may claim empirical detection/triage performance only after at least one primary task has:
1. a licensed immutable dataset snapshot with checksums;
2. reviewed task labels and explicit unknown/negative semantics;
3. group-disjoint or chronological holdout with leakage analysis;
4. reproducible model/baseline training and held-out predictions;
5. independent evaluation artifacts and uncertainty reporting;
6. comparison with appropriate baselines and ablations;
7. a transparent limitations/threats-to-validity section.

For the full cross-layer hypothesis, a further joined multi-source dataset with stable identity references and incident-level ground truth is required. A subsystem benchmark alone cannot validate the entire Chain2Wire system hypothesis.

## 11. 12 December 2026 candidate corpus screen

The full read-only screen and references are in `research/datasets/CANDIDATE_DATASET_SCREEN_2026-12-12.md`.

- **OpTC:** highest-value potential cross-layer red-team corpus because endpoint and Bro network data are linked by eCAR/Bro IDs and a red-team ground-truth artefact is published. The release is approximately 1 TB compressed, external-hosted and imperfect; a bounded, immutable, checksummed sample and event-level label mapping are prerequisites. No archive was acquired.
- **LANL Unified Host-and-Network:** 90 days of Windows host events and NetFlow with matched de-identified device identities. It is unlabelled and contains no known attacks in the independent catalogue. Use only for parser and association-coverage analysis; do not call it a malicious/benign benchmark.
- **MalwareBench:** a promising malicious/neutral package source, but full access is request-gated and the README defines neutral as no discovered malware. Require source-level rights and independent negative-label review.
- **Mendeley NPM V2:** the landing record identifies CC BY 4.0 and a 20.5 MB ZIP containing labelled JavaScript source folders, but no associated publication is recorded and label provenance, package/version identity, class counts and per-source licences remain unknown. A dataset-record licence is not a blanket grant over third-party package source files.

No new public corpus is admitted by this screen. Before any import, pin exact release and selected files, record archive/file SHA-256 and size, inspect per-source licences, preserve label semantics, deduplicate and split by package/family/host/session/incident group, and store a deterministic split manifest. Missing advisory reports are not benign labels.

## 12. Deterministic verifier-binding completeness gate (PR #103)

The SOC adjudicator now requires every code/flow detector alert in an incident to have an explicit identity binding to a deterministic sandbox result before it can emit an automatic disposition. The current implementation records the set of verifier-bound alert IDs and the set of unbound detector alert IDs. If any code/flow alert is unbound, if any verifier outcome is TIMEOUT/HARNESS_ERROR/INCONCLUSIVE, if linked outcomes conflict, or if a verdict is orphaned, the result remains `NEEDS_HUMAN`.

This is a **reference-completeness rule**, not proof that the alert was independently reproduced or that a verdict is correct. A single verifier object may have an explicit code-event and flow-alert reference; this establishes two identity links to the same deterministic result, not two independent experiments. Report the verifier's scope and fixture/harness context. Never describe an explicit binding as cryptographic provenance or as a complete behavioral validation of every detector.

`ESCALATE_BLOCK` is an adjudicated SOC disposition label. The current policy path does not itself execute an isolation, firewall, package quarantine or blocking action. Any future response automation requires a separate authorization, dry-run, approval and rollback design.

## 13. Verifier submission privilege and CI baseline

PR #106 separates the credential that can write a `SandboxVerdict` from the general SOC ingestion credential. For remote verifier-result ingestion, a client must hold both `SOC_API_TOKEN` and the dedicated `SOC_VERIFIER_TOKEN` (sent as `X-Chain2Wire-Verifier-Token`). If the dedicated token is unset, remote verdict writes fail closed; loopback/local test clients preserve the development workflow. The ordinary Redpanda relay does not possess or forward the verifier token.

This reduces privilege but does not cryptographically attest the producer, runtime, binary, isolation boundary or verdict. A compromised dedicated token can still be used to forge a record. Do not treat the credential as a sandbox attestation.

PR #107 completes the Setup Node v7 upgrade in both the main CPU/application workflow and dependency-security audit workflow. Current code main is `701ec4faf6b55dd50aa0cd3cd125cba0466320a5`.


## 11. PR #114 code-baseline update (12 December 2026)

The current application baseline includes source-free static candidate evidence persistence. Candidates are intentionally excluded from detector alert identity, correlated alert prerequisites and automatic Judge disposition. The graph API defaults to loopback-only source analysis, with a separate bearer token and HTTPS required for remote access. The code path is opt-in and not deployed as a public Render or graph-analysis service.

This change only enables reproducible engineering tests for bounded transport, provenance identity, persistence and privacy. It does not establish scanner precision, vulnerability exploitability, graph anomaly detection, causal path reconstruction, model performance or a safe arbitrary-code execution sandbox. Any future model experiment must treat these candidates as weak contextual features until independent package/code labels are admitted and the extractor version is fixed.


## PR #116 — private candidate inventory boundary

The operator dashboard can inspect candidate context through a read-only, token-gated server proxy. The UI operator token and SOC read token are independent; the latter never reaches the browser. No token is stored in the URL, cookies or browser storage. The API responds 503 when either secret is absent and never offers a write action. Public Render remains unconfigured, so no candidate record is available through the hosted demo.

This is not a detector or analyst verdict. It must not be used to label candidates malicious, calculate detection metrics, or claim reduced false positives without a separately adjudicated dataset and leakage-safe evaluation.


## 14. Hosted/demo boundary reconciliation — 12 December 2026

The private candidate dashboard read page is deployed, and Render's environment-variable inventory lists the dashboard UI credential name and the API/dashboard SOC read credential name. Secret values were not read and authenticated external use was not independently verified. The hosted SOC API remains read-only, candidate-write credentials are not configured, and the graph-analysis publisher is local-only. Hosted candidate reads may return an empty inventory. The dashboard's generic telemetry ingestion proxy is disabled because its ingestion URL/token are absent. Therefore, live end-to-end code scanning and telemetry ingestion are not claimed for Render; these remain local integration paths pending separate approved operational setup.


## 15. Package-level static analysis implementation status — 12 December 2026

PR #119 is merged into main. The local graph API accepts an already-extracted root `package.json` plus bounded JavaScript/TypeScript files through `POST /analyze/package`. It validates package identity, paths and size limits, parses lifecycle hook declarations and conservative source sink indicators, and may persist source-free hashes/provenance metadata only when explicitly requested with the dedicated local candidate-writer credential.

This implementation is a static candidate generator, not malware classification. A declared install/postinstall hook is not malicious by itself; process execution, network access and dynamic-code sinks can be legitimate package behaviour. Every candidate remains unverified, unscored and alert-free. It does not run npm, install dependencies, invoke a runtime or train/load a GNN. The route is not deployed on Render. Archive extraction is a separate required boundary: do not pass untrusted tar members through ordinary filesystem extraction or run package scripts. No package benchmark is admitted and no Chain2Wire package-detection metric exists.


## 16. DIVE smart-contract benchmark admission and evaluation plan — 12 December 2026

DIVE is a high-priority candidate for the smart-contract static-code sub-track. The paper describes 22,330 verified Ethereum contracts deployed 2016–2024, eight multi-label categories, and 221 pre-deployment plus 176 post-deployment features. Labels are aggregated from six analyzers with Power-based voting and post-hoc source-evidence filtering. They are not manual expert adjudications; the article notes no external manual audit or formal precision/recall estimates.

The article states the dataset is CC BY 4.0; the separately released DIVE framework code is CC BY-NC 4.0. The article describes raw API outputs, cleaned/preprocessed data and contract labels in CSV/XLSX/Solidity/JSON formats with a feature registry and profiling information. Obtain the Zenodo record's exact per-file names, sizes, checksums and licence metadata; inspect included source SPDX/LicenseType fields before reuse/redistribution. Do not copy the NC framework code under the data licence. No DIVE data have been acquired, and the dataset is not currently approved for training/evaluation.

Mandatory split constraints: grouping on identical source SHA-256, normalized opcode skeleton, contract address, proxy/clone lineage and source similarity; separate deployment-year/compiler-version chronological holdout; report group counts and label prevalence per split. The published duplication figure (3,455/22,330 = 15.47%; largest duplicate opcode family 241) makes random row-level splitting invalid. Preserve all individual tool labels and the aggregate final DIVE label; do not replace missing or negative tool outputs with proven-safe labels. Report per-class precision/recall/F1, macro/micro/weighted scores, calibration, and bootstrap confidence intervals after label audit. Include threshold sensitivity, class imbalance and multi-label co-occurrence analyses.

Scope restriction: DIVE can test source/static smart-contract code models, not host/network telemetry correlation or cross-layer SOC triage. A Solidity-specific DIVE data adapter, static baseline set and independent label-review plan are still required; no trained Chain2Wire model or DIVE metric exists.

Source: [Scientific Data article](https://doi.org/10.1038/s41597-026-07025-5); [Zenodo dataset DOI](https://doi.org/10.5281/zenodo.18519253).


## 17. Bounded npm archive reader implementation status — 12 December 2026

PR #121 is merged. The local `POST /analyze/package/archive` endpoint reads a small raw npm gzip tar stream in memory and passes only UTF-8 root manifest/JS/TS source to the PR #119 analyzer. The decompressor and archive parser are bounded at 10 MiB compressed, 32 MiB expanded stream, 24 MiB declared regular-file content, 1,000 members, 50 retained source files, 1 MiB each and 4 MiB aggregate. Paths and duplicates are validated; links and non-regular entries are skipped; the gzip footer is consumed to force checksum validation. No archive members are written to disk or executed.

The endpoint is not a VM/container sandbox, cannot safely process unbounded samples, and is not appropriate for the full 4.8 GB ASE archive. It is not deployed on Render. It emits source-free, unverified/unscored candidate context only; this is not proof of vulnerability or malware detection. Exact-head validation passed 544 tests, 11 skipped, 1 warning; Python/dashboard dependency audits passed.


## 18. Release documentation baseline — 12 December 2026
PR #123 merged as `a969b573a9296d93db8ff079cdc7a87ca84d7b5b`. Documentation now distinguishes the local npm static-candidate routes from the hosted read-only Render dashboard and records the current configured variable names without exposing secrets. PR #123's four checks passed; no application runtime or deployment configuration was changed.


## 19. Solidity parser/API verification status — 12 December 2026
PR #125 is merged and adds end-to-end regression coverage for the generic `POST /analyze/code` route on Solidity. It verifies `.sol` inference and explicit `language=solidity`, and surfaces operation candidates for `address.call`, `delegatecall`, and `selfdestruct` with line context. All candidates remain unverified, unscored, not a verdict and do not create detector alerts. Exact-head CI passed 546 tests, 11 skipped, 1 warning; Python/dashboard dependency audits passed. This is not symbolic execution, reentrancy detection, control-flow/dataflow proof, or DIVE-compatible classification. No DIVE data were acquired and no package/contract performance metric is claimed.

## 20. DIVE weak-label experiment — preregistered split and limits

The selected DIVE preprocessed/label archives have passed publisher-MD5, ZIP-CRC and independent SHA-256 checks. Exact identifier sets match across both feature tables and the 9-column consensus label table (22,330 IDs, 100% coverage, Jaccard 1.0).

Before any model fitting, freeze the split rule: use SHA-256 of the canonicalized 168 pre-deployment and 158 post-deployment opcode-derived feature vectors to create connected duplicate families across the two lifecycle views. Assign an entire component by its latest `timeStamp` deployment year. This creates 19,516 families across 22,330 contracts; 725 contain repeated vectors (3,539 contracts), the largest contains 241, and 208 families span more than one year. Exact metric-vector grouping is conservative and can over-merge distinct opcode sequences; it does not detect source/proxy/clone/repository lineage. It is not claimed to reproduce the paper's normalized-opcode-skeleton grouping.

**Frozen chronological split:** train families with latest year ≤2020 (8,480 contracts, 6,200 families); validation latest year 2021–2023 (9,634 contracts, 9,120 families); untouched test latest year 2024 (4,216 contracts, 4,196 families). The timestamp parsed for all 22,330 contracts without errors. Positive-family support per split is recorded in the dataset screen; Front Running is sparse (498 train, 9 validation, 11 test positive families).

The primary experiment target is *DIVE consensus-label agreement*, not ground-truth vulnerability detection. A zero target means the DIVE analyzer-voting/post-filtering process did not assign that category, not that the contract is secure. The primary feature view is pre-deployment; `contractID` and `timeStamp` are excluded from predictors, with `timeStamp` used only for the chronological split. The post-deployment feature view must remain a separate hindsight comparator and must never be described as pre-deployment detection. No source code or raw bytecode is acquired.

Model selection/threshold rules must use train/validation only. Test metrics are computed once after the protocol, model family and thresholds are frozen. Retain only aggregate scores, class support, confidence intervals and environment fingerprints; do not persist contract IDs, feature rows, prediction vectors or model checkpoints. Report per-class average precision/precision/recall/F1 and macro/micro summaries; explicitly compare against label-prevalence baselines and qualify rare-class uncertainty. No public-data HeteroGNN is trained by this tabular experiment.

The split audit completed in main workflow run `49003497954` on commit `b6e13a189e86c69130174b57ca13508102df080a`. This preregistration is frozen before model fitting; if any code change alters the split algorithm or features, amend the protocol before running the model and do not silently revise cutoffs after inspecting test results.

### Split interpretation clarification

The split assigns each **entire family** according to its latest member deployment year: train if latest year ≤2020, validation if latest year is 2021–2023, and test if latest year ≥2024. Therefore, an earlier-deployed member of a family containing a later deployment is moved with that family into validation/test. This is a family-disjoint temporal grouping, not a strict row-wise holdout where every test member itself must have a 2024 timestamp. The baseline report records the actual member-year histogram for each assigned split; include it in result tables and avoid describing the test rows as exclusively deployed in 2024.


## 21. Current engineering baseline and research gate — 14 December 2026

The current application baseline is 4cb6b3fcc254bd1adbe3474c351145d9e10d4e34. Since the earlier draft, PR #146 merged the shared typed SOC engine with isolated SOC_MODE=demo and SOC_MODE=live runtimes, local Compose profiles, DEMO-only inert scenario simulation/reset, LIVE API/worker and case workflow, JWT/RBAC boundary, S3-compatible evidence storage, Kafka transport and DRY_RUN-only SOAR planning. PR #155 added fixed-tenant PostgreSQL RLS, restrictive runtime grants and LIVE database restore/restart acceptance. PR #158 added DEMO runtime-role/RLS/reset-credential acceptance. PR #159 added restricted-role S3-compatible backup/restore acceptance after a synthetic delete-marker simulation.

Engineering evidence: PR #146 exact-head CPU CI reported 652 passed, 11 skipped and one warning, with all eight configured workflows passing. PR #159 exact-head CPU CI reported 690 passed, 11 skipped and one warning; dependency audit and both DEMO/LIVE Compose integrations passed. The post-merge main dual-runtime Compose integration also passed. These are controlled software/integration tests, not real-world detection metrics or independent security certification. Refer to docs/live/PRODUCTION_READINESS.md for the run-level details.

Research hypotheses H1–H5 remain unconfirmed. No balanced, independently label-audited public corpus has passed the admission gate; no public benchmark model/checkpoint or Chain2Wire real-world precision/recall/FPR is claimed. M6 synthetic ablations and M4 fixed fixtures are mechanism evidence only. DIVE may support an exploratory tabular study of agreement with its eight tool-consensus labels after the source/split limitations are preserved; that would not establish true vulnerability detection or the cross-layer SOC hypothesis.

The most valuable next experiment remains a bounded, rights-cleared OpTC study only if event-level joins from endpoint/network records to red-team ground truth can be audited independently. Otherwise, keep subsystem tracks separate and report what each dataset supports. LANL can inform ingestion/identity coverage only, not labelled attack detection. Do not create a pseudo-joined corpus from unrelated package, flow and contract datasets.

Current operational boundary: public Render API/dashboard remain a read-only synthetic showcase; interactive DEMO and LIVE profiles are local Compose lab targets. LIVE has not been deployed for customer/production traffic. Off-host/PITR disaster recovery, full cross-mode penetration testing, abrupt outage/backpressure/replay campaigns, independent security review, external IdP production acceptance, VM-grade arbitrary-code isolation and real-data evaluation remain open. Preserve the no-purchase constraint.


## 22. Worker recovery baseline update — 14 December 2026

Application main is `4cb6b3fcc254bd1adbe3474c351145d9e10d4e34`. PR #161 corrected kafka-python worker commit/seek semantics and added database-outage fault injection to both DEMO and LIVE. Exact PR head `66d421887c474d5c8daabae258b52e641d988fa9` passed CPU/contract CI, dependency audit and the [dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49186159285). The test verified offset retention and replay after PostgreSQL recovery; LIVE additionally verified that duplicate upload processing leaves one event for the original raw SHA-256. This strengthens software reliability evidence but does not change the research data gate: H1–H5 remain unconfirmed and no public dataset model or Chain2Wire real-world detection metric is claimed.


## 23. Dataset-label and OpTC admission clarification — 14 December 2026

### DIVE labels

DIVE is a weak-label exploratory candidate, not an independent vulnerability ground-truth corpus. The 2026 Scientific Data article says labels use Power-based multi-tool voting followed by post-hoc validation and provides per-tool outputs. For any experiment, retain the raw per-tool label matrix, the aggregate label, post-hoc corrections, and an explicit provenance field for each. Report agreement against the aggregation procedure. Do not describe it as exploit-confirmed detection accuracy. License scope: dataset CC BY 4.0, framework code CC BY-NC 4.0, article CC BY-NC-ND 4.0. The paper and archive are linked in the candidate screen.

### OpTC

The official release metadata/errata audit and bounded pilot protocol are in [OPTC_FEASIBILITY_GATE_2026-12-14.md](../../docs/research/OPTC_FEASIBILITY_GATE_2026-12-14.md). Its `ecar`, `bro` and `ecar-bro` groups have the required modalities and an explicit candidate `bro-id` bridge, but the release also documents missing/duplicated identifiers and other defects. A first experiment is contingent on transcribing the red-team ground-truth PDF, pinning and hashing a small complete file subset, verifying `bro-id` cardinality/coverage, reviewing matched benign controls, preserving unknown labels, and freezing host/time group splits. No full release download, telemetry archive, event-level ground-truth table, admitted OpTC dataset or OpTC model has been produced by this metadata audit.



## DIVE label provenance and licensing

DIVE is eligible only for an explicitly weak-label experiment unless a separate independent validation set is constructed. Its 2026 Scientific Data paper describes Power-based voting over multiple tools followed by post-hoc validation and provides individual tool outputs. Retain the raw per-tool matrix, aggregate label and post-hoc corrections separately. Report agreement with the DIVE label-generation process, not exploit-confirmed vulnerability detection. Licence scope must also be separated: dataset CC BY 4.0, framework code CC BY-NC 4.0, paper CC BY-NC-ND 4.0. The [paper](https://www.nature.com/articles/s41597-026-07025-5) and [framework](https://github.com/DIVE4Data/DIVE) are the primary references.


## 24. OpTC profiler resource boundary — 14 December 2026

PR #164 added the bounded, dependency-free `eval.optc_profiler` utility for JSONL/JSONL.gz metadata and known-errata profiling. PR #165 added a per-file decompressed-byte budget and regression tests for gzip expansion, exact-budget acceptance and invalid limits. Its exact PR head passed 704 CPU/contract tests, with 11 optional/integration skips and one warning; Python and dashboard dependency audits passed. The change merged as current main `e0f0dae59248d3f1d8b5778798abce4698bff0f3`.

The profiler reads bounded input only. It does not download OpTC, parse the separate ground-truth PDF, validate the semantic correctness of the candidate eCAR-BRO bridge, generate attack/benign labels, or admit a benchmark. The OpTC admission checklist in `docs/research/OPTC_FEASIBILITY_GATE_2026-12-14.md` remains the controlling gate. H1 and all other hypotheses remain unconfirmed until independently reviewed data and labels are available.

## 25. Corrected OpTC Version 1.0 label and rights gate — 14 December 2026

The preferred H1 data candidate is now the INRIA/DGA/AMIAD [Corrected version of the DARPA OpTC dataset](https://doi.org/10.57745/UXCWOC), Version 1.0 (published 28 January 2026), described in [A New Hope for DARPA OpTC](https://doi.org/10.1109/ACSACW69556.2025.00064). The original Five Directions release remains the upstream provenance and correction-comparison source, not the preferred fresh pilot input.

The Data Gouv rights field is **Custom Dataset Terms**. Treat permitted-use, redistribution, retention and attribution conditions as unresolved until the exact terms are reviewed; do not accept them on the researcher's behalf. The deposit contains ten daily TAR archives plus a README. The smallest listed TAR is 12.5 GB; some are above 100 GB. The current project environment does not justify a bulk download, and the existing `eval.optc_profiler` accepts bounded extracted JSONL/NDJSON rather than TAR.

The label methodology is not a claim of independently adjudicated event truth. Network labels use C2/compromised-client context, selected Zeek filtering and manual verification; some C2-pattern-similar clients without eCAR are labelled malicious. Host labels use malware-agent PIDs and process-tree lineage; descendants inherit malicious labels from a malicious parent. The authors report that label choice changes IDS results and list future work to merge label sources and distinguish malicious, related-to-malicious and benign. Preserve the exact upstream label, source, construction method, host/network scope, confidence and unknown semantics. Do not infer benign from absence. Do not use the PID/C2 evidence used to construct labels as model features without a leakage-controlled ablation.

Before any H1 experiment, freeze: the exact Data Gouv version and terms; selected archive/member IDs, sizes and hashes; correction script commit/hash and transformation log; original-to-corrected lineage; label provenance and disputed/unknown records; host/scenario/time split; and matched benign coverage. Compare exact actor/process/flow IDs against weaker endpoint/time baselines, report network-only and orphan events separately, and retain a corrected-vs-original ablation. If a complete, authorized, bounded attack/background slice cannot be staged for free, record a negative feasibility result. This protocol addition does not admit OpTC or authorize data acquisition. See `docs/research/CORRECTED_OPTC_DATASET_GATE_2026-12-14.md`.