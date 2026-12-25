# R1 — Graph/GNN effectiveness evaluation: admission and execution gate

**Review date:** 24 December 2026  
**Baseline:** `5eff3c304ede293fbb9ee1dc00f9442e1ba0237a`

## Current implementation

The repository already contains a real heterogeneous graph model, not a placeholder:
- `services/graph_ml/model.py`: relation-aware R-GCN message passing followed by per-relation GATv2 attention; node and graph heads.
- `services/graph_ml/dataset.py`: graph-level binary dataset loader with strict IDs, one dataset identity, group-disjoint train/validation/test splits and at least two independent groups per class per split.
- `services/graph_ml/train_contract_gnn.py`: CPU/GPU training, train-only optimization, validation average-precision checkpoint selection, dataset/manifest/config hashes, prediction export and no held-out test tuning.
- `eval/benchmark.py`: validation-only threshold selection, held-out test metrics and group-level bootstrap intervals.
- `.github/workflows/gnn-optional-model-tests.yml`: pinned CPU PyTorch/PyG environment and optional model tests.

This establishes implementation readiness, not trained effectiveness.

## Candidate audit outcome

### DIVE (Zenodo 18519253)

The record is described as CC BY 4.0 and the existing workflow checks the record's license, publisher MD5s, archive bounds and schema. The paper's aggregate labels are produced through a six-tool voting and post-hoc filtering process; they are not independent manual ground truth. The published duplicate opcode-skeleton rate is 15.47%, requiring connected-component grouping before splitting. Third-party source-code rights are not automatically settled by the dataset record's metadata licence. The repository's existing DIVE audit therefore correctly keeps DIVE unadmitted for predictive-performance claims.

### SmartBugs Curated

The existing audit found 143 contracts and 212 annotated positive syntax nodes, but no SPDX declaration on the contract files, only filename-derived labels, and unannotated nodes cannot be treated as verified negatives. Exact-source grouping also does not rule out clone/family leakage. It is not an approved binary GNN benchmark.

### THEIA E3 / REAPr

The available label protocol provides a small process-node target set under a specific audited T3 interpretation. The existing GNN is a Solidity code graph model; converting THEIA process/flow records into its syntax/symbol/call/hook graph would be a task mismatch. A host-provenance GNN would require a distinct graph schema and model, and unlabelled events must not be recast as benign.

### CAM-LDS

CAM-LDS labels attack manifestations/techniques, not syntax-node or contract-level vulnerabilities. Its current victim-host log text benchmark does not directly supply the labels/graph schema expected by the contract GNN trainer.

## Decision

**Do not train or publish a real-data GNN effectiveness number from the currently admitted evidence.** The strict manifest requires source-use approval and independent label provenance; weakening it, fabricating reviewer attestations, treating unknowns as negatives, or repurposing a code model for process telemetry would invalidate the evaluation.

The first open item therefore remains open pending an admissible public dataset/label source. The repository can still validate the training pipeline on explicitly synthetic fixtures, but that result must be named a training-path smoke test, never effectiveness evidence. The external gate is not a paid resource: it is a defensible public-data rights and label-admission requirement. If a dataset with adequate source rights and independently audited labels cannot be identified, record the GNN effectiveness claim as not established rather than manufacture a benchmark.

## Required next actions

1. Find and audit candidate public datasets with a relevant graph task, explicit source reuse rights, independently supported binary labels and enough independent groups per class.
2. Freeze a source/label audit and exact SHA-256 manifest before graph extraction.
3. Generate source graphs and leakage connected components; freeze group and temporal split before model selection.
4. Run at least three seeds for the R-GCN/GATv2 model and fair non-graph baselines on identical samples/splits.
5. Use validation only for checkpoint/threshold selection; score test once and compute group-bootstrap intervals.
6. Upload checkpoint, prediction files, training config, dataset/split manifests, environment and metrics as reproducible CI artifacts.
7. Mark R1 complete only if the dataset admission gate passes and results are reproducible.

## Evidence

- [M7 evaluation protocol](M7_EVALUATION_PROTOCOL.md)
- [Dataset manifest](DATASET_MANIFEST.md)
- [DIVE audit](DIVE_DATASET_AUDIT.md)
- [THEIA readiness](THEIA_E3_RESEARCH_READINESS.md)
- [CPU GNN model workflow](https://github.com/Shrulex/chain2wire-soc/actions/workflows/gnn-optional-model-tests.yml)


## 2026-12-24 addendum — scoped TQH-C2 experiment

The earlier no-go was superseded for a narrow flow-edge task by TQH-C2 v1.2.5 (CC BY 4.0, DOI 10.5281/zenodo.23905375). Three GraphSAGE seeds were trained on Testbeds A/B/C and evaluated once on 12 held-out Testbed D captures with chronological 20% warmup context. The edge logistic baseline used identical flow-summary features and validation-only threshold selection. Full results, split details, hashes and adverse independent-benign transfer are in [TQH-C2 GraphSAGE results](TQH_C2_GRAPHSAGE_RESULTS_2026-12-24.md). Workflow run: https://github.com/Shrulex/chain2wire-soc/actions/runs/51504835457; artifact SHA-256: `2d82046156d0c915e5a3a4449246c9006467067ddd87fe860823eba93a4d6c12`.

**Revised decision:** R1 is complete only as a scoped flow-edge GNN experiment. The model's independent CESNET-QUIC22 known-service benign FPR was 78.90% (80,013 flows; day-cluster bootstrap 95% 77.59–79.90%), versus 8.01% for the edge logistic baseline. The external result demonstrates poor transfer and blocks production detector promotion. Testbed D shares the Merlin C2 family with training Testbed B, so the held-out test is cross-profile rather than adversary-family independent. The central cross-layer provenance and deterministic-verification thesis remains unproven.


## Exact-current-main reproduction — 25 December 2026

The scoped flow-edge experiment was rerun on exact main `197128b2e9f9bff670a29caa44ae54d32d87f34d`: [workflow #51644718020](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718020), artifact ID `17792566431`, ZIP SHA-256 `7d7718cd89d882107c93964ca4b14fa4a37c22ce03966c96c365c7d9f3eb59a6`. TQH-C2 v1.2.5 archives were verified against SHA-256 `c68ab96cd429bf2b999be9d1b6467cf9860b7292e9fc3ead5e79680215723617` and `5f1c6c26329f2d68079514b3cfc926931f4fcfe34284862b2681bf213d11a412`. Independent CESNET known-service benign FPR remains 78.8984% for frozen GraphSAGE versus 8.0074% for edge logistic; validation-only temporal calibration gives untouched W47 FPR 4.8193% and 4.8143%, respectively. The CESNET cohort has no attack labels. This does not constitute the requested cross-layer provenance-versus-tabular attack/benign ablation. R1 remains partially complete.


## PR #296 candidate rerun — scoped graph and benign-transfer result

**Candidate run:** [#51657365633](https://github.com/Shrulex/chain2wire-soc/actions/runs/51657365633), code head `f3b91c1951ee2ff070b9d46f16c5316b90d08a7a`.  
**Artifact:** `tqh-c2-graphsage-and-cesnet-benign-results`, artifact ID `17798738530`, ZIP SHA-256 `afb97680cca9843dc445a10cffe12bb16cc4d1baa711fc6295b967583f1bd826`.

The rerun reproduces the three-seed TQH-C2 Testbed-D GraphSAGE holdout (AP 0.9559–1.0000; F1 0.9640–0.9934) and the independent CESNET known-service benign cohort. The uncalibrated GraphSAGE benign FPR remains 78.90%, compared with 8.0074% for edge-only logistic. Validation-only W44–W46 threshold calibration followed by untouched W47 gives 4.8193% GraphSAGE and 4.8143% logistic benign FPR. CESNET has no attack labels. The task is a flow-interaction graph; it is not the requested PR/build/container cross-layer provenance graph, so this does not close the provenance-versus-tabular ablation or support an attack-recall claim.
