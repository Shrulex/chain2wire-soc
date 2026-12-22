# M7 Research Evaluation Protocol

**Status:** generic benchmark evaluator and manifest checks are merged. The dataset-agnostic graph-level HeteroGNN head, group-isolated graph dataset loader, and manifest-gated trainer are also merged. No public dataset is currently approved for the primary binary classifier; no public dataset model has been trained.

## Universal prediction contract

One JSONL row represents one held-out item and contains:
- `sample_id`: unique item ID;
- `group_id`: leakage-control unit (contract source fingerprint, package/repository, or original traffic session/capture);
- `dataset_id`: identifier from a reviewed dataset manifest;
- `dataset_sha256`: exact SHA-256 of the graph/feature dataset JSONL used for training and scoring;
- `split`: train, validation, or test;
- `label`: audited integer 0 or 1;
- `score`: finite probability in [0, 1];
- `model_id`: stable model/checkpoint identifier.

The manifest must use manifest_schema_version 2.0.0 and include dataset_id, release, source_url, license, feature_version, label_policy, dataset_sha256, license_verified=true, labels_verified=true, a structured license_review, and a structured label_provenance. Each prediction row must carry the same dataset_sha256. The evaluator rejects unverified review records, licence-scope mismatches, invalid timestamps/evidence references, insufficient independent label review, invalid labels/scores, duplicate sample IDs, model mixing, incomplete splits, group leakage, and dataset hash mismatch.

## Chronological holdout audit (opt-in)

A dataset manifest may set `evaluation_protocol.temporal_order_required: true`. When enabled, every prediction row in each of the train, validation and test splits must contain an ISO-8601 `timestamp` with an explicit timezone, and all three splits must be non-empty. The evaluator requires strict temporal separation:

```text
max(train.timestamp) < min(validation.timestamp)
max(validation.timestamp) < min(test.timestamp)
```

The benchmark report records the timestamp field, per-split time bounds and strict-order assertion under `split_integrity.temporal_audit`. Missing, malformed or timezone-naive timestamps and overlapping/out-of-order windows fail the run. This is an opt-in chronological leakage guard, not proof that groups, source identities, repositories, campaigns or near-duplicate samples are independent; retain group-level and source-family audits as separate controls. It does not approve a dataset or create labels.

The default remains opt-in for compatibility with existing non-temporal datasets. For time-dependent intrusion-detection claims, the research protocol should enable it and predeclare the time windows before examining test results.



## Machine-readable manifest schema 2.0.0

The benchmark JSON manifest is stricter than this human-readable dataset inventory. The top-level boolean flags remain explicit attestations, but they are not sufficient by themselves.

Required license_review fields: approved=true; license_expression exactly matching the top-level license; a rights basis and approval reference; reviewer identity and timezone-aware reviewed_at; approved_uses; and an HTTPS evidence reference plus SHA-256 of the retained review artifact. approved_uses must explicitly include evaluation for benchmark execution and training for model training. Unknown permission values are rejected.

Required label_provenance fields: label source and annotation protocol; adjudication policy and review reference; lead reviewer and timezone-aware review date; at least two distinct independent reviewer identifiers; numeric inter-rater agreement, its named agreement_metric, and an explicit acceptance threshold; explicit positive and negative class definitions; an unknown-label policy; and an HTTPS evidence reference plus SHA-256 of the retained annotation/review artifact. The negative definition must not be inferred from missing or unreported labels; state what label 0 means within the source's observation scope.

Illustrative test-only shape (replace every value with source-specific reviewed evidence; this is not an approved dataset):

~~~json
{
  "manifest_schema_version": "2.0.0",
  "dataset_id": "dataset-release-id",
  "release": "exact release or commit",
  "source_url": "https://source.example/dataset",
  "license": "SPDX expression or explicit custom terms",
  "license_verified": true,
  "labels_verified": true,
  "dataset_sha256": "64-character dataset digest",
  "feature_version": "feature-pipeline-version",
  "label_policy": "binary mapping and provenance policy",
  "license_review": {
    "approved": true,
    "license_expression": "same as top-level license",
    "basis": "specific source licence or signed permission",
    "approval_reference": "review ticket or terms reference",
    "reviewed_by": "rights-reviewer-id",
    "reviewed_at": "2026-12-16T08:00:00Z",
    "approved_uses": ["evaluation"],
    "evidence_url": "https://evidence.example/license-review",
    "evidence_sha256": "64-character evidence digest"
  },
  "label_provenance": {
    "label_source": "exact upstream label artifact or adjudication source",
    "annotation_protocol": "versioned procedure",
    "adjudication_policy": "how disagreements are resolved",
    "review_reference": "label-audit identifier",
    "reviewed_by": "review coordinator",
    "reviewed_at": "2026-12-16T08:05:00Z",
    "independent_reviewers": ["reviewer-a", "reviewer-b"],
    "inter_rater_agreement": 0.91,
    "agreement_metric": "cohens_kappa",
    "agreement_threshold": 0.80,
    "positive_label_definition": "what label 1 means",
    "negative_label_definition": "what label 0 means within the defined observation window",
    "unknown_policy": "preserve_unknown_and_exclude_from_binary_scoring",
    "evidence_url": "https://evidence.example/label-audit",
    "evidence_sha256": "64-character evidence digest"
  }
}
~~~

The validator checks structure, scope, timezone-aware dates, distinct reviewer identifiers, metric range, HTTPS evidence references and digest syntax. It does not fetch and hash the remote evidence URL, independently authenticate a reviewer, or make a legal determination. Researchers must retain the cited evidence artifacts and recompute their hashes before approval. A valid schema is a necessary admission record, not proof that an unreviewed dataset is scientifically sound.

The decision threshold is selected on validation only: choose the highest score threshold achieving the pre-registered target recall (default 0.90). Apply that frozen threshold to the held-out test split once. Report confusion counts, precision, recall, F1, specificity, FPR, balanced accuracy, average precision, ROC-AUC, and 95% percentile confidence intervals from group-level bootstrap. Bootstrap by group, not overlapping packet windows or graph fragments.

The generic evaluator is `eval/benchmark.py`. It calculates test metrics only from external prediction rows and does not train, select a model, or tune a threshold on test.

## M7-E1: Graph-level contract/property classification (dataset not selected)

The model includes:
- a contract-level loader with unique sample IDs, one dataset ID, binary graph labels, and train/validation/test group isolation;
- a mean-pooled syntax-node graph head alongside the existing syntax-node localization head;
- a graph-level trainer with train-only optimization, validation average-precision checkpoint selection, exact dataset-hash binding, and prediction export;
- no test metrics in the trainer; held-out test metrics remain the evaluator's responsibility.

Training is deliberately fail-closed: the trainer requires both the graph JSONL and a separate reviewed manifest. The manifest must set `license_verified=true` and `labels_verified=true`, identify the same `dataset_id`, and contain the SHA-256 of the exact graph JSONL. The trainer rejects a missing, unreviewed, mismatched, or stale manifest before importing PyTorch or starting training. The manifest's license_review.approved_uses must explicitly include training; evaluation-only permission is insufficient. For a future admitted dataset, the command shape is:

```bash
python -m services.graph_ml.train_contract_gnn \
  --dataset data/reviewed/contracts.graphs.jsonl \
  --manifest data/reviewed/manifest.json \
  --source-commit <chain2wire-commit-sha> \
  --output artifacts/graph-ml/contract-classifier.pt
```

The placeholder command is not runnable until a public dataset has passed source-license and label review. In particular, the quarantined CGT eThor/SWC-107 subset must not be marked verified.

### Graph-data integrity invariants

The graph-level loader now requires:
- `sample_id`, `group_id`, `dataset_id`, and `split` to be non-empty strings (no coercion of nulls or numeric IDs);
- every sample with the same `group_id` to remain in one split, while allowing legitimate mixed labels inside a leakage group (for example, vulnerable and patched versions from the same repository);
- each binary class to be represented by at least two distinct leakage groups in train, validation, and test, so duplicated samples inside a single group cannot manufacture class coverage;
- each graph to contain at least one syntax node, because the graph-level readout pools syntax-node embeddings.

The model also fails with a clear error rather than producing a NaN graph embedding when an empty syntax graph is passed directly. These are input-integrity checks, not evidence that labels are correct or that the dataset has been admitted.

The held-out benchmark evaluator independently enforces the same minimum support: each class must be represented by at least two distinct `group_id` values in train, validation, and test. It records per-split/per-class independent-group counts in the report, rather than relying only on row counts. Prediction records must include a valid Git `source_commit`, and every row must match the commit passed to the evaluator; mixed-commit prediction files are rejected. This binds the report's source provenance to the predictions used for that run.

**The manually verified Reentrancy Detection benchmark is a secondary candidate, not an admitted corpus.** It has strong task-specific label-review claims, but the README's advertised counts do not match the current checked-in source files, its RSD counts conflict internally, and the repository has no top-level license declaration. Exact source counts, lineage, and per-file reuse rights must be reconciled before use. See [manual reentrancy benchmark audit](REENTRANCY_BENCHMARK_AUDIT.md).

**DIVE is a candidate, not an admitted corpus.** A paper-level audit found an openly licensed (CC BY 4.0) Solidity contract dataset with source artifacts and eight DASP labels. Its labels remain tool-voted/post-processed, and the paper reports substantial duplicate opcode families, so no training is approved until the exact record files/checksums, source-license metadata, label semantics, and group-disjoint split are reviewed. See [DIVE dataset audit](DIVE_DATASET_AUDIT.md).

**No primary corpus is admitted yet.** The initially inspected CGT eThor/reentrancy/SWC-107 subset had 702 source assessment rows and 596 normalized source groups (172 positive/424 negative) in its CSV. However, CGT's own paper reports 166 problematic/incorrect eThor classifications for the relevant weakness category. The subset is quarantined for label-noise analysis and must not be trained or evaluated as primary ground truth without a complete, versioned correction. See [CGT eThor label audit](CGT_EVALUATION_PROTOCOL.md).

A separate ReentrancyStudy-Data repository is a candidate, but its exact label semantics, negative-class meaning, source mapping, per-contract license, and feasible small-sample acquisition path are not yet approved. Do not use its name or advertised row counts as validation of labels.

### Dataset candidates for the graph-level Reentrancy subtask

**CVE Smart Contracts 2026-08-14 release — supplementary candidate only; not admitted.** The pinned Zenodo release (10.5281/zenodo.22172881; upstream commit `ed62986909d00f7260e38178fe9a6cd5064c9ef6`) has 491 selected CVE-linked contract records and reviewed function locations. Direct taxonomy counting finds just one SWC-107 / Iuliano 1A1 Reentrancy record (CVE-2023-47033, `executeTransaction(uint256)`); most records concern integer overflow. The upstream project explicitly says its CVE claims are not independently verified: a `match` verifies artifact correspondence, not vulnerability truth. The repository's CC BY 4.0 grant covers only repository-authored dataset/research content; third-party Solidity source, CVE records, explorer data and evidence retain original terms. This release is therefore not suitable for the primary binary Reentrancy task. A supplementary taxonomy/function-localization study remains possible only after per-file source rights and claim labels are reviewed. No archive or source files have been acquired. See [CVE Smart Contracts release audit](CVE_SMART_CONTRACTS_DATASET_AUDIT.md).

**Published DSN 2026 benchmark:** the final IEEE paper reports 432 real-world contracts and 143 handcrafted RSD examples. These counts match the pinned companion-tree file structure; the companion README's 436/154/150 figures are stale. The repository has no top-level licence, and its README restricts source inclusion to what original licences permit. It remains unapproved until a per-file source/provenance licence ledger is complete. See [DSN 2026 benchmark audit](REENTRANCY_BENCHMARK_AUDIT.md).

**Ca' Foscari handcrafted mechanism corpus:** the pinned dataset tree has 365 source files across compiler folders, of which only 125 are in the 0.8 folder. The 0.4/0.5 trees are script-generated syntax rewrites from 0.8 and are not independent samples; path-matched variants must share a split. A sampled source declares GPL-3.0 despite the repository root MIT file. Filename suffixes provide the candidate binary labels, but the labels and supplied runtime harness have not been fully reconciled. Use only as a controlled mechanism/stress-test candidate, not as the real-world primary benchmark. See [handcrafted corpus audit](HANDCRAFTED_REENTRANCY_CORPUS_AUDIT.md).

The inventory utility `python -m eval.audit_solidity_corpus` records exact SHA-256 hashes, filename labels, SPDX declarations, and deterministic group-level splits. It never marks licences or labels verified and does not create graph records or start training. It emits a labelled-sample inventory and a separate auxiliary-source inventory. Each sample records its SPDX declaration status, exact source hash and byte size, plus import references. Relative imports inside the selected compiler tree are resolved to local file hashes, sizes, and SPDX declarations; unlabelled helper files remain auxiliary and are never assigned binary labels. External/base-path imports are listed as `NOT_FETCHED`; missing or outside-root relative imports are explicit. The import scanner is comment-aware lexical analysis, not compiler/AST resolution. Shared local dependencies are surfaced for review. The optional reviewed lineage manifest now lets an investigator join all labelled consumers of a shared dependency or common source lineage into a single transitive leakage group before splitting. Mixed-label groups are supported, while exact clones/compiler variants with contradictory filename labels still fail. The manifest hash is bound to the split output. See [reviewed lineage manifest schema](LINEAGE_GROUP_MANIFEST_SCHEMA.md) and [template](LINEAGE_MANIFEST_TEMPLATE.json). A candidate-only inventory can be generated using the command in the audit note; the 0.8-only subset is the preferred initial parser smoke-test. Do not commit third-party source files to this repository before licence review.

## M7-E2: Source-line localization (exploratory weak supervision)

SmartBugs Curated lists 143 vulnerable Solidity contracts with source-line annotations. The local importer maps annotated lines to the narrowest/deepest Tree-sitter statement/declaration node it can find. Non-annotated nodes are weak negatives only; they are not audited secure examples. This collection is not a balanced secure/vulnerable contract dataset and cannot estimate contract-level false-positive rates. Contract source files retain their original licenses.

This task may be used for exploratory node localization and parser-alignment analysis, not as the primary binary classification benchmark.

The SmartBugs importer now captures, for each included source, its exact SHA-256, byte size, SPDX license expression(s), declaration count, and a declaration status (`not_declared`, `single_expression`, or `multiple_expressions_review_required`). The sidecar `.manifest.json` reports declaration counts and paths requiring attention. Every entry remains `license_review_status=UNREVIEWED` with `license_verified=false`, including files that declare a single SPDX expression. An SPDX header is source metadata, not proof of ownership or permission to redistribute; a human must still review the original source and any upstream attribution/compatibility obligations.

The node-level JSONL loader also fails closed on malformed metadata: `group_id`, `dataset_id`, and `split` must be non-empty strings; one file must contain exactly one `dataset_id`; labels must be actual integer 0/1 values (booleans are rejected); each graph must be an object with at least one syntax node; and every labeled node ID must resolve to a syntax node in that graph. Group-disjoint split validation remains mandatory. These checks protect the dataset contract but do not upgrade weak negatives into verified secure labels.

## M7-E3: Encrypted traffic and temporal drift

**Synthetic mechanism harness merged. A bounded DataZoo reader is implemented but intentionally blocked pending source-rights review and a pre-existing cache. No public traffic result has been produced.**

The existing payload-free feature extractor produces `mean_packet_bytes`, `p95_iat_ms`, `source_destination_byte_ratio`, and `packets_per_second`. `EncryptedFlowDriftMonitor` runs a River KSWIN detector per feature with Bonferroni family-wise alpha correction and warm-up gating. A drift signal is evidence of a distribution change only; it does not classify a flow as malicious and does not adapt the downstream model.

### Synthetic validation

`eval.run_traffic_drift_experiment` generates a seeded synthetic baseline followed by a known abrupt shift. It records the stream SHA-256, change point, per-feature first detection, false alarms before change, detection delay, and alpha settings. It contains no attack labels and uses no payload bytes. CI runs this mechanism test and uploads the JSON artifact. Synthetic values are not real-network FPR/FNR estimates.

### Bounded CESNET-QUIC22 adapter

`eval.run_cesnet_quic22_drift` provides a no-download reader for an already-staged CESNET DataZoo `XS` cache. DataZoo defines the `XS` size as a 10-million-flow subset. The adapter samples at most 5,000 flows from each of the four week periods by seeded sampling, then asks DataZoo for sequential ordering and verifies monotonically increasing `TIME_FIRST` timestamps. The selected sample is bounded; it is not a census of the dataset or a randomised split across weeks.

The adapter derives four features with explicit scopes:
- `mean_packet_bytes`: whole-flow `BYTES + BYTES_REV` divided by `PACKETS + PACKETS_REV`;
- `p95_iat_ms`: positive inter-packet times available in the first-30-packet PPI only;
- `source_destination_byte_ratio`: whole-flow client-to-server `BYTES` divided by server-to-client `BYTES_REV`;
- `packets_per_second`: whole-flow packet count divided by `DURATION`.

The DataZoo `APP` field is an application/service/background class, not maliciousness ground truth. The adapter includes the available APP classes for descriptive counts only. It does not produce attack labels, recall, precision, false-positive rate, or malicious-activity detection delay. A distribution shift is not proof of C2, exfiltration, or compromise.

DataZoo's constructor downloads automatically when cache files are missing. To prevent accidental acquisition, the Chain2Wire adapter first requires both `XS/CESNET-QUIC22-XS.h5` and `XS/servicemap.csv` to exist. It will not install DataZoo, fetch files, or download the full archive. It reads only `TIME_FIRST` from the auxiliary metadata and discards the rest of the batch metadata before feature processing; IP addresses, ports, SNI, user agents and flow IDs are not written to the report. Each weekly PyTables reader is explicitly closed after use.

**Rights status:** CESNET DataZoo's current metadata points CESNET-QUIC22 to Zenodo record 7963302 and article DOI 10.1016/j.dib.2023.108888. The retrieved Zenodo page displays a Rights/License heading but no populated value; the article's open-access status and DataZoo software's BSD-3-Clause licence do not establish the dataset licence. Consequently the adapter records `dataset_license=null` and refuses to process a cache unless `--confirm-dataset-rights-review` is provided after independent rights review. This flag is an explicit operator acknowledgement, not a licence grant. The adapter is not run in CI because no licensed cache is staged.

### SOC evidence integration

A KSWIN signal can be converted into a versioned `FlowDriftObservation` with `services.wire_ml.soc_adapter.to_soc_drift_observation`. This record type is intentionally distinct from `EncryptedFlowAlert`: it contains the window ID, sample count, feature names, per-feature p-values, Bonferroni thresholds, dataset ID and explicit false-valued safety flags for payload use, attack labels and online model adaptation.

The typed record is accepted by the ingestion event contract and is published to the `wire.drift` topic. It can also be stored through the SOC API at `POST /api/v1/records` with `record_type=flow_drift_observation`. The SOC persists it as a context record and exposes its ID in `CorrelatedIncident.drift_observation_ids`. A drift observation alone cannot create an incident: correlation still requires at least one code or encrypted-flow alert.

Drift-to-alert edges are created only when an explicit provenance key or exact evidence reference matches. Scenario identity or timestamp proximity alone is not a causal link. Drift records never enter `linked_alert_ids` or the sandbox-verdict inventory. The Investigator/Challenger workflow displays a warning that distribution drift is not a maliciousness or benignness verdict; the Judge's escalation and dismissal predicates do not use drift fields. SARIF exports these records only as `note` results under `C2W.FLOW.DISTRIBUTION_DRIFT_CONTEXT`, with `contextOnly=true` and `maliciousnessVerdict=false`.

Example conversion (only pass provenance fields when the association is explicitly established):

```python
from services.wire_ml.soc_adapter import to_soc_drift_observation

record = to_soc_drift_observation(
    signal,
    scenario_id="scenario-bound-to-this-capture",
    dataset_id="your-reviewed-flow-source",
    evidence_refs=["artifact://capture/window-001"],
    commit_sha="verified-commit-sha",  # omit when not verified
)
payload = record.model_dump(mode="json")
# POST {"record_type": "flow_drift_observation", "payload": payload}
# to the SOC /api/v1/records endpoint.
```

A public QUIC22 observation must not be assigned a repository/build provenance key merely to force a correlation. Since the public dataset is not tied to a Chain2Wire build, it remains observational unless an independently verified association exists.

The full CESNET-QUIC22 archive is 21 GB compressed and approximately 89 GB expanded; do not download it to the laptop. The public record describes four weeks (31 October–27 November 2022), 153 million flows, 30-packet sequences and whole-flow statistics. See the [CESNET-QUIC22 record](https://zenodo.org/records/7963302), [DataZoo metadata](https://cesnet.github.io/cesnet-datazoo/dataset_metadata/), and [DataZoo dataset-size options](https://cesnet.github.io/cesnet-datazoo/).

Run only in an already-provisioned free research environment after rights review and cache availability:

```bash
python -m eval.run_cesnet_quic22_drift \
  --data-root /path/to/preexisting/cesnet-datazoo-cache \
  --confirm-dataset-rights-review \
  --max-flows-per-week 5000 \
  --seed 42
```

Without the explicit rights acknowledgement or either pre-existing cache file, the command fails closed before importing/constructing the DataZoo dataset object. No dataset cache has been acquired, and no laptop installation or network download has been started.

## Controlled synthetic AIT-LDS v2.1 testbed adapter

The repository includes eval/ait_lds.py, a standard-library-only, bounded streaming adapter for a locally acquired AIT Log Data Set v2.1 testbed ZIP. The dataset is documented in research/datasets/AIT_LDS_V21_CANDIDATE_AUDIT_2026-12-18.md and registered as synthetic-only in docs/research/DATASET_MANIFEST.md.

This is a controlled synthetic integration track, not real telemetry. The dataset is distributed under CC BY-NC-SA 4.0; do not use or redistribute it commercially without separate permission. No source archive has been acquired by the repository and no AIT-derived model or metric is reported.

The adapter pairs only a labels/<host>/logs/... member with its exact gather/<host>/logs/... counterpart, maps one-based source line numbers to attack-step labels and rule identifiers, and emits unannotated lines as normal only inside those paired log files. Unpaired logs are excluded. It refuses an archive containing labelled data from more than the requested testbed so that one engagement cannot be misrepresented as another group.

The archive is streamed without extraction. Configurable limits cover compressed archive size, ZIP central-directory members, each expanded member, total expanded paired data, line bytes, label rows per file and total events. The exporter rejects traversal, symlink members, duplicate ZIP paths and JSON keys, encrypted members, malformed and duplicate line labels, out-of-range line references and output overwrite. It records source-archive, paired log, label and derived-output SHA-256 hashes. Exact source bytes for each event are retained as base64 alongside a display-decoded text field.

Example use after the rights-holder's terms have been reviewed and the archive has been obtained through an authorised channel:

    python -m eval.ait_lds --archive /path/to/shaw_no-pcaps.zip --testbed shaw --output-dir ./derived/ait-shaw

Every exported row has dataset_kind=synthetic_testbed and group_id equal to the testbed identifier. Multi-testbed work must split by complete testbed/engagement before training or threshold selection. Do not split random log lines, hosts or correlated telemetry records across train/validation/test. With eight synthetic testbeds the group count remains small; report the exact number of independent testbeds per split and do not overstate generalisation.

The adapter's miniature ZIP tests validate mapping and resource guards only. They do not validate the full public archive, licensing, event counts, live pipeline throughput, detection accuracy or real-world recall. The AIT labels are publisher scenario/rule annotations, not independent analyst adjudication and not ground truth for live attacks.

## Experiment reporting requirements

For every run record:
- exact Chain2Wire commit SHA;
- pinned dataset release/commit and dataset JSONL SHA-256;
- source and split manifest hashes;
- model/checkpoint hash and model version;
- training configuration hash, seed, runtime/library versions, CPU/GPU details;
- number of samples and independent groups in every split;
- class distribution, exclusions, parser errors, duplicates/conflicts;
- validation threshold-selection procedure;
- test metrics and group-bootstrap interval;
- raw prediction hash, failure modes, and deviations.

Synthetic M6 mechanism experiments remain separate from public-dataset model results. Never report fixture pass rates as detection accuracy, and never insert estimates or illustrative values in the results registry.

## Held-out calibration and attack-family reporting (benchmark v0.3.0)

The evaluator reports Brier score and fixed-width 10-bin expected calibration error (ECE) in addition to thresholded confusion metrics, PR-AUC and ROC-AUC. These are probability-quality diagnostics: the input score must be a model probability in [0,1], not an arbitrary ranking score. ECE depends on the chosen binning scheme, so the report records the bin count and must not be compared across studies with different calibration protocols without qualification.

The held-out test report also includes descriptive slices by the dataset-provided `family` field. Every slice reports its sample count, unique group count and independent group support for each class. Metrics are withheld unless both classes have at least two independent groups in that family. The global decision threshold is selected only on validation and is reused unchanged for every test family. Missing family annotations are reported as `unassigned`; they are never inferred from ports, filenames or model predictions.

These slices do **not** constitute an unseen-family generalisation test. That requires a separate split protocol that holds out entire attack families before model selection, records the family assignment manifest, and does not expose those labels during training or threshold selection. Family slices are descriptive diagnostics and cannot be used to retune the global threshold after inspecting test results.

Calibration and family metrics are only computed for manifest-approved datasets and prediction files bound to exact dataset and source hashes. Synthetic fixtures validate evaluator mechanics only; they are not empirical detection evidence.
