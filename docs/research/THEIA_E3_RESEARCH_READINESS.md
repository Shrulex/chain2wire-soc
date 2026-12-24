# DARPA TC E3 THEIA / REAPr benchmark readiness

**Status:** pinned acquisition/schema preflight and canonical T3 executable/path allowlist baseline passed on the pinned mirror revision. The baseline is deterministic and reproducible; it is not a GNN result or proof of the Chain2Wire research hypothesis.

## Source, licence and attribution

- Dataset mirror: https://huggingface.co/datasets/alafage/darpa_tc_e3_theia
- Pinned mirror revision: `690e8889c36429db1f62da22ec7ac06254d76e6a`
- Dataset card licence: CC0-1.0.
- Original DARPA TC E3 release: https://github.com/darpa-i2o/Transparent-Computing/blob/master/README-E3.md
- DARPA describes the original E3 files as public domain and explicitly warns that the research-prototype data is released as-is and may be imperfect.
- The mirror contains the THEIA provenance event table, process/file/netflow node tables, and REAPr edge/node label tables. It is approximately 601 MB and the event table has 45,964,570 rows.
- REAPr labels must be explicitly identified as REAPr and cited:
  - J. Liu, M. A. Inam, A. Goyal, A. Riddle, K. Westfall and A. Bates, “What We Talk About When We Talk About Logs: Understanding the Effects of Dataset Quality on Endpoint Threat Detection Research,” IEEE Symposium on Security and Privacy, 2025, DOI: https://doi.org/10.1109/SP61157.2025.00112
  - REAPr ground-truth repository: https://bitbucket.org/sts-lab/reapr-ground-truth/
  - The mirror README identifies the REAPr node-label commit `c33e624caf6ef47d4cdda180fc26b8c3d09a65b0` and edge-label commit `9c3a48ea0b8b49c13935dbc7c1d2fbccc9e759f8`.

## Pinned files and SHA-256

| File | Approximate size | SHA-256 |
|---|---:|---|
| `event_table.parquet` | 536 MB | `08c006812b25b56c0e1f1e3fbceac144027fcee43f1adc81cd92491497f570e1` |
| `file_node_table.parquet` | 45.9 MB | `d387e79c1b0094535fbe0d9e7b1c040d6a779e8cb699a5e90e30650927bad198` |
| `netflow_node_table.parquet` | 7.74 MB | `173377c0e476a1f69e5896a460dabdf3dd5e38a32ff9e636f1406d4817f581e9` |
| `process_node_table.parquet` | 10.6 MB | `69a057f2fce1da35d4f8c22e4ee8b73ce2fd5c14a02689bc123c67d29a08543b` |
| `reapr_edge_labels.parquet` | 494,650 bytes | `c77aa8a99386043aac42524c12527c9653c508d8d628a6474c380ad5862d80d8` |
| `reapr_node_labels.parquet` | 2,914 bytes | `4ec8b53b9507f47dc6afb1917ef4fd13ed1dca7007744dcbd97686ed8e54f860` |

The acquisition workflow pins the full repository revision, verifies all six SHA-256 values, inspects Parquet schemas and row counts with DuckDB, emits metadata-only evidence, and deletes the downloaded data from the runner. It does not commit or retain the Parquet files.

## Implementation

- Inspector: `python -m eval.theia_e3_preflight`
- Unit tests: `python -m pytest -q tests/test_theia_e3_preflight.py`
- Workflow: [THEIA E3 REAPr research preflight](../../.github/workflows/theia-e3-research-preflight.yml)
- The preflight records schemas, row counts, event UUID uniqueness/null counts, timestamp bounds, operation counts, and REAPr label-value distributions.
- The preflight is metadata-only. It does not train a model, create new labels, or calculate detection metrics.

## First pinned preflight findings

The first completed full-file scan is available in [workflow run #51288560589](https://github.com/Shrulex/chain2wire-soc/actions/runs/51288560589). All six SHA-256 checks passed and all six Parquet tables were readable.

| Table | Observed rows |
|---|---:|
| Event table | 44,408,090 |
| File nodes | 1,021,955 |
| Netflow nodes | 186,100 |
| Process nodes | 279,369 |
| REAPr edge labels | 68,929 |
| REAPr node labels | 127 |

Event UUIDs were unique across the pinned event file and there were no null event UUIDs or timestamps. The most common operations were EVENT_RECVFROM (14,219,453), EVENT_READ (8,369,451), and EVENT_OPEN (6,613,272).

**A source-count discrepancy was found:** the Hugging Face dataset viewer advertises 45,964,570 rows, while DuckDB counts 44,408,090 rows in the pinned `event_table.parquet`. The difference is 1,556,480 rows (about 3.4% of the viewer count). The file SHA-256 matches the pinned mirror revision, so this is not a partial-download error; it needs investigation against the mirror's viewer conversion and upstream DARPA release before publication. The pinned Parquet file is the reproducible input for now, but the discrepancy remains an open data-quality blocker.

**Label coverage is sparse and attack/contaminated-only in the raw label tables:** the edge-label table contains 68,925 `attack` and 4 `contaminated` records; the node-label table contains 125 `attack` and 2 `contaminated` records. There are no explicit benign label rows. The audited Theseus protocol nevertheless defines a process-node scoring universe: attack-labelled process nodes are positive, contaminated process nodes are excluded, and other process nodes are treated as benign only after T3 selection and documented artifact filtering. This permits process-level false-positive measurement under that protocol, but does not make unlabelled events or file/netflow nodes benign. Chain2Wire must reproduce and document those exclusions before reporting process-level FPR/specificity.

**Join audit results** from the follow-up full scan:
- 68,032 of 68,929 edge-label rows (98.70%) join to an event by `edge_uuid = event_uuid`; 897 rows (1.30%) do not join.
- Those joins cover 68,027 distinct event UUIDs from 68,924 distinct edge UUIDs, indicating five duplicate edge UUID entries among the matched labels.
- All 68,929 edge-label rows' `vertex_uuid` values resolve to a node UUID across the process/file/netflow node tables; there are 126 distinct vertex UUIDs.
- All 127 node-label rows resolve to process-node UUIDs; there are 126 distinct node-label UUIDs, so one UUID is repeated.
- No benign label values were observed in either REAPr table.

These are data-integrity observations, not detection metrics. The unmatched 897 edge labels and the five duplicate edge UUIDs must be preserved and investigated rather than silently dropped or deduplicated.

## Fit to Chain2Wire-SOC research

THEIA E3 is a stronger provenance-graph benchmark than CAM-LDS for testing graph-based detection. Its event table represents source/destination entities and operations, while the process/file/netflow tables define node types. The separate REAPr node and edge labels provide a path to evaluate node- and edge-level detection.

This benchmark can test:
1. typed provenance graph construction and entity resolution;
2. graph model and non-graph baseline comparisons;
3. whether provenance-aware aggregation adds value over isolated event features;
4. temporal drift and robustness under imperfect provenance records;
5. alert calibration, abstention and analyst-facing evidence recovery.

It does **not** by itself test Chain2Wire's supply-chain build provenance, Forge verification or real enterprise network telemetry. Keep those claims separate. THEIA netflow nodes are part of this provenance dataset; they are not a substitute for an independent network-sensor benchmark.

## Canonical evaluation protocol to reproduce

The Chain2Wire THEIA experiment will use the published Theseus evaluation protocol as the comparability baseline, while adding a stricter deployment-like split as a sensitivity experiment.

- Reference implementation: https://github.com/lorenzo9uerra/theseus
- Reference paper: Guerra et al., “How Benchmarks and Evaluation Protocols Shape Conclusions in Provenance-Based Intrusion Detection,” NDSS 2027 accepted preprint, https://doi.org/10.14722/ndss.2027.230448 (arXiv:2608.01454).
- The official Theseus config selects THEIA E3 time slice **T3**, the final stable slice, in **US/Eastern** time: 10–14 April 2018.
- Published comparability split: training day 11 April; validation day 10 April; test days 12–13 April. All development data precede the test days, but validation precedes the training day; this is an offline benchmark protocol, not a strict streaming train-then-validate simulation.
- A second Chain2Wire sensitivity run will use a stricter chronological protocol: earlier benign training period, later benign validation period, then untouched 12–13 April test. Attack-labelled process nodes must be excluded from benign training where appropriate. The two protocols must be reported separately, never blended.

**Scoring scope and labels**
- Score process nodes only. Attack-labelled process nodes are positive.
- Exclude contaminated process nodes from scoring; do not silently convert them to benign.
- File and netflow nodes remain graph context/message-passing nodes and are not scored as endpoint alerts.
- Under the audited REAPr E3 protocol, unlabelled process nodes can serve as benign process examples only after T3 selection and documented artifact filtering. This does not make unlabelled file/netflow nodes or arbitrary unlabelled events benign.
- Keep REAPr edge labels separate from process-node labels. The 897 unmatched edge labels and duplicate edge UUIDs must remain visible in data-quality reporting.

**Required baselines and operating-point discipline**
- Include an executable/path allowlist novelty baseline (unseen process path/command relative to training). The reference study found this simple baseline can match or exceed learned models on several provenance datasets; a GNN result is not meaningful without it.
- Select model checkpoints using validation AP only. Calibrate the alert threshold using the maximum benign validation anomaly score; never tune on test labels.
- Run the five published seeds (65129, 923457, 56604, 9382, 58371) where practical, and report mean and standard deviation.
- Report AP, AUROC, F1, precision, recall, MCC and false-positive rate at the declared process-level operating point. Also report ADP (attack detection precision) separately from node-level ranking metrics, and report alert volume / analyst investigation utility separately.
- Preserve attack-chain grouping and report per-chain metrics. Six attack chains are not six thousand independent experiments; do not inflate sample size by treating events as independent.
- Use 15-minute graph snapshots for the first comparable graph experiment, and retain a separate deterministic allowlist/rule baseline.

The reference protocol is important because it warns that apparent GNN gains can disappear under stronger allowlist baselines, label-quality controls and different evaluation metrics. Chain2Wire must test the incremental value of provenance-aware correlation rather than assume it.

## Required experiment protocol

1. Complete the pinned preflight and inspect the exact label schemas/distributions before implementing joins.
2. Verify that event/node identifiers and REAPr labels join as intended; report unmatched and duplicate labels.
3. Preserve REAPr labels and their original semantics. Do not silently convert missing labels into benign.
4. Use chronological and attack-group-aware splits. With only a small number of attack engagements, report the limited independent group count and avoid random event-row splitting.
5. Compare at least: isolated rule/feature baseline, provenance-aware non-GNN baseline, GNN/provenance model, and Chain2Wire correlation/triage. Keep deterministic evidence verification separate from learned scores.
6. Report event-, edge- and node-level precision/recall/F1 and PR-AUC where the label schema supports them; report benign-window false positives and alert volume only where the benign labels are defensible.
7. Include confidence intervals or group-level variability; report per-attack results rather than only a pooled score.
8. Record dataset revision, six file hashes, label source/commit, code commit, split manifest, parser/schema version, model hash, random seed, environment and prediction artifact hashes.
9. Treat the DARPA release as imperfect research data. Perform label-quality checks and document known missing, malformed or ambiguous records.

## Acceptance boundary

A passing preflight proves only that the pinned public files were downloaded intact, their schemas can be read, required tables are present, and metadata/label distributions were inventoried. It does not prove the labels are complete, that the graph detector works, that the research hypothesis is supported, or that the production SOC is ready.


## 23 December 2026 — canonical T3 allowlist baseline result

The pinned THEIA E3 workflow now runs a deterministic executable/path novelty diagnostic aligned to the official Theseus evaluation protocol. It uses active T3 process nodes only, the US/Eastern chronological split (validation 10 April, train 11 April, test 12–13 April 2018), REAPr attack labels as positives, and excludes contaminated process nodes. Validation is not used for model training or threshold tuning.

| Baseline | TP | FP | FN | TN | Precision | Recall | F1 | FPR | MCC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Executable novelty | 40 | 186 | 27 | 77,306 | 17.70% | 59.70% | 27.31% | 0.24% | 0.324 |
| Full-command novelty | 42 | 7,126 | 25 | 70,366 | 0.59% | 62.69% | 1.16% | 9.19% | 0.054 |

The test scoring universe contains 77,559 active process nodes: 67 REAPr attack-labelled and 77,492 unlabelled process nodes treated as benign under this audited T3 protocol; one contaminated process node is excluded. Training has 55,958 active process nodes. Validation has 29,799 active process nodes, including 49 attack-labelled nodes, and is not used for threshold tuning.

Full-command novelty adds only modest recall while greatly increasing false positives. Executable novelty is more selective. This is a deterministic allowlist diagnostic; it is not a graph neural detector, does not score unlabelled event/file/netflow nodes as benign, and does not test Chain2Wire provenance correlation or deterministic verification.

**Evidence:** pinned THEIA baseline workflow [run #51406180171](https://github.com/Shrulex/chain2wire-soc/actions/runs/51406180171); evaluator and synthetic tests merged in [PR #254](https://github.com/Shrulex/chain2wire-soc/pull/254). Dataset revision: 690e8889c36429db1f62da22ec7ac06254d76e6a.


## 24 December 2026 — strict chronological sensitivity result

A second, explicitly separate protocol now runs in the same pinned-data workflow. It trains on 10 April 2018, validates on 11 April, and tests on 12–13 April (US/Eastern). Attack- and contaminated-labelled process nodes from the training window are excluded from benign vocabulary construction. Validation is not used for training or threshold tuning. This corrects the canonical benchmark's validation-before-training ordering for a streaming-style sensitivity check; it does not replace the canonical result.

| Strict chronological baseline | TP | FP | FN | TN | Precision | Recall | F1 | FPR | MCC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Executable novelty | 61 | 104 | 6 | 77,388 | 36.97% | 91.04% | 52.59% | 0.134% | 0.580 |
| Full-command novelty | 63 | 7,412 | 4 | 70,080 | 0.843% | 94.03% | 1.67% | 9.565% | 0.084 |

The strict test scoring universe remains 77,559 process nodes with 67 attack-labelled positives and 77,492 protocol-negative unlabelled processes; contaminated processes are excluded. The executable result is numerically stronger than the canonical result on this one slice, but the training window and learned vocabulary differ, so this is a sensitivity observation rather than a causal comparison. Only 67 positives are available; no multi-seed or confidence interval is claimed. Full-command novelty again produces thousands of additional false positives for a small recall increase.

Evidence: [strict chronological THEIA run #51443043375](https://github.com/Shrulex/chain2wire-soc/actions/runs/51443043375), [CI #51443043381](https://github.com/Shrulex/chain2wire-soc/actions/runs/51443043381), [dependency audit #51443043281](https://github.com/Shrulex/chain2wire-soc/actions/runs/51443043281), merged implementation [PR #260](https://github.com/Shrulex/chain2wire-soc/pull/260). The result is still an allowlist novelty baseline, not a GNN/provenance detector and not a test of the central research hypothesis.
