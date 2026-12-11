# M7 Research Evaluation Log

Append dated entries. Preserve failures, exclusions, and incomplete work. Do not rewrite planned or synthetic results as public benchmark outcomes.

## 2026-12-09 — Initial M7 evaluation tooling merged

- Main repository includes the generic manifest-gated evaluator, group-disjoint split checks, validation-only threshold selection, held-out test metrics, group-bootstrap confidence intervals, and local SmartBugs Curated importer.
- PR #11 merged after the first CI attempt exposed an incorrect test expectation. The validation threshold was 0.8; one held-out positive scored 0.7. The correct behavior is a false negative at the frozen validation threshold. The test was fixed to assert the held-out result rather than retune on test.
- CI passed on the post-merge main branch; confirm the exact run link from GitHub Actions before a paper claim.
- The evaluator now binds prediction rows to the SHA-256 of the exact graph/feature JSONL. License and label flags are mandatory admission gates.
- SmartBugs Curated is used only for exploratory weakly supervised source-line localization. It contains vulnerable contracts with source-line annotations, not an audited benign negative corpus; source contracts retain their original licenses.

## 2026-12-09 — CGT eThor/SWC-107 task and graph-level model head

- Upstream source: https://github.com/gsalzer/cgt, pinned commit `f8cd72cf7fbbfebc809c454667eee271706a4b2b`. Main metadata file: `consolidated.csv`; source code paths follow `source/<fp_sol>.sol`.
- CSV inventory filtered to `dataset=eThor`, `property=reentrancy`, `swc=107`: 702 assessment rows.
- Grouped by upstream `fp_sol2` source fingerprint: 596 normalized groups, 172 positive and 424 negative; no conflicting labels or multiple exact source variants were observed in this subset. These are counts from source metadata only; the importer may exclude missing source files or parser errors.
- Other consolidated datasets are not mixed because CGT states property names can have different meanings across source datasets.
- Implemented local-only importer `eval/import_cgt_ethor_reentrancy.py`, graph-level `ContractTrainingSample` loader, mean-pooled graph classification head on the heterogeneous GNN, and trainer `services/graph_ml/train_contract_gnn.py`.
- The trainer selects the checkpoint using validation average precision, emits train/validation/test prediction rows bound to the exact dataset SHA-256, and does not compute test metrics.
- The benchmark evaluator's manifest field was changed from archive_sha256 to dataset_sha256 so a materialized graph JSONL can be bound exactly.
- CGT states the MIT license applies to Python/SQL code while source contracts retain original licenses. Importer sidecar intentionally sets `license_verified=false` and `labels_verified=false`; no benchmark is admissible until both reviews are completed.
- **No source repository was cloned into the laptop, no graph dataset imported, no checkpoint trained, and no public model metric calculated.**
- Pending: run CI for the CGT importer, dataset loader and classifier-head changes; compare full imported counts with the source inventory; audit label semantics and every source license; run training only on a free cloud environment after admission.

## Research boundary

M6 synthetic mechanism ablations are recorded in `docs/research/results/M6_SYNTHETIC_ABLATIONS_SEED42.md`. They are not public dataset results. M7 public benchmark remains pending until a reviewed dataset manifest and real predictions exist.

## 2026-12-09 — CGT eThor label-quality gate failed

- A review of the CGT paper found that it reports 166 problematic/incorrect classifications in the eThor reentrancy/SWC-107 subset. The initially counted 702 assessment rows / 596 fp_sol2 source groups (172 positive, 424 negative) are only source metadata counts and must not be treated as verified labels.
- Decision: eThor reentrancy/SWC-107 is quarantined for label-noise analysis. Do not train, select a model, or report test performance on these raw labels.
- The eThor-specific importer and tests were removed from the proposed change. The graph-level loader, pooled model head, and trainer were generalized to accept any future reviewed binary graph dataset.
- ReentrancyStudy-Data is a candidate for review, not approved: confirm what its true_positive field means, how negatives are established, how source files map to labels, per-contract license terms, and a feasible bounded sample strategy.
- CVE Smart Contracts is also exploratory: it exposes vulnerability claims and function locations, but its maintainers state claims are not independently verified.
- Updated CGT_EVALUATION_PROTOCOL.md and M7_EVALUATION_PROTOCOL.md to record this rejection and preserve the source inventory as an audit trail.
- **No training ran and no public result was generated.** This was a pre-training dataset admission failure, not a model result.


## 2026-12-09 — Graph trainer admission and CI regression hardening

- A post-merge PR #12 validation run found one stale test call after the benchmark prediction loader began requiring the exact dataset SHA-256. Updated both call sites; the failure was a test API mismatch, not a model failure.
- Tightened the graph-level trainer so it now requires a separate reviewed manifest before importing PyTorch or starting training. The manifest must have explicit license and label approval, the same dataset ID, and the SHA-256 of the exact graph JSONL. Its own SHA-256 is recorded in checkpoint/training metadata.
- Added CPU-only tests for valid manifest admission, unverified-label rejection, and dataset-hash mismatch. No public dataset is approved, so no training was run and no public result is claimed.


## 2026-12-09 — Read-only smart-contract dataset candidate audit

- Reviewed public metadata and pinned repository states for the 2026 DSN reentrancy benchmark, the Ca' Foscari handcrafted scenario repository, ReentrancyStudy-Data, and SCRUBD v6.
- Found unresolved licensing constraints: no LICENSE file in the DSN companion repo; per-file GPL-3.0 headers inside the handcrafted dataset despite a root MIT license; and no SPDX header in the sampled ReentrancyStudy contract even though its repository root is Apache-2.0.
- Corrected the earlier README-count interpretation after checking the final IEEE DSN 2026 publication: it reports 432 real-world contracts and 143 RSD examples, matching the pinned source-tree counts. The README's older 436/154/150 figures are stale documentation, not evidence of missing source files.
- No source corpus was downloaded or imported; no license/label manifest was marked approved, and no training run or performance claim follows from this audit.


## 2026-12-10 — Handcrafted Solidity corpus: full 0.8 source-header audit

- Read all 125 `dataset/0_8/**/*.sol` files from pinned upstream commit `9225b59c7c11b9a6c9b7743a3e921048bb2eb129`; the upstream tree response was complete (not truncated).
- All 125 files carried exactly one SPDX declaration: **15 MIT, 110 GPL-3.0**. No Solidity import statement was found in this 0.8 subset. Git blob IDs and the exact 15 MIT paths are recorded in `HANDCRAFTED_REENTRANCY_CORPUS_AUDIT.md`.
- Filename suffixes identify 58 `_reeN` and 67 `_safeN` files, but these remain unverified labels. The MIT-only subset contains 8/7 by filename and is too small/curated to support a primary benchmark or credible generalisation claim.
- Decision: retain as a controlled-mechanism/parser candidate only; keep GPL source out of the Chain2Wire repository. The root MIT licence is not a blanket grant for dataset contracts.
- No source files were copied or executed, no archive was downloaded, no laptop storage used, no training or metric run occurred.


## 2026-12-12 — OpenSSF malicious-package metadata admission and SOC SBOM integration

- Admitted a reproducible metadata-only snapshot of the OpenSSF Malicious Packages repository at pinned commit `b7738a9544e02a354cbd39309daf27e27903f38c`, whose pinned `LICENSE` identifies Apache License 2.0.
- Admission examined 243,043 source reports; 36,452 active reports were admitted across 36,451 distinct package identities and 77,857 explicit package-version observations. 206,591 reports were excluded, including 362 reports in the withdrawn source tree. The curated JSONL SHA-256 is `192ce6509f18611a34c5c8b9b7453ed91cc22f181be559a64e9847bbd2088916`.
- The real-source verifier checked the expected upstream identities for `npm:pecko@1.0.1` (MAL-2024-88), `npm:ycs` versions 3.9.9 / 4.1.0 / 4.1.1 (MAL-2024-1063), and `npm:yazxz` versions 3.0.0 / 5.0.0 (MAL-2026-19041), and confirmed withdrawn MAL-2024-2904 remained excluded.
- Exact ecosystem/name/version matching was exercised through the SOC SBOM API. The real `npm:pecko@1.0.1` case returned one candidate match, retained `unknown_not_proven_by_sbom` registry provenance, remained context-only and created no incident.
- Implementation and live-source verification: PR #83; admission workflow run [#48850864855](https://github.com/Shrulex/chain2wire-soc/actions/runs/48850864855) passed on the PR head, including import through the local SOC SBOM API. The main-branch admission workflow [#48851432421](https://github.com/Shrulex/chain2wire-soc/actions/runs/48851432421) also passed after merge.
- This is a positive-only, upstream-reported malicious-package reference corpus, not independently re-adjudicated ground truth. It contains no validated benign controls; no classifier training, calibration, precision/recall/F1/FPR/AUC estimate, malware execution or package-source acquisition was performed. The corpus is approved only for local analyst context and exact-version matching.
