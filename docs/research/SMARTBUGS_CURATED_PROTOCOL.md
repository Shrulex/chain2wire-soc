# SmartBugs Curated source and label protocol

**Status:** engineering/parser-coverage source only; not an admitted detection-performance dataset.

## Source and acquisition boundary

The upstream SmartBugs Curated release describes 143 vulnerable Solidity contracts with DASP-category and vulnerable source-line annotations. The importer is [`eval/import_smartbugs_curated.py`](../../eval/import_smartbugs_curated.py); the bounded acquisition/preflight workflow is [`.github/workflows/smartbugs-curated-preflight.yml`](../../.github/workflows/smartbugs-curated-preflight.yml). The authoritative source, licence and label caveats are maintained in the [dataset manifest](DATASET_MANIFEST.md#smartbugs-curated-status--weak-source-line-labels-only).

The repository's Apache-2.0 licence does not automatically relicense the Solidity contracts. The upstream repository states that individual contract files retain their original licences. The importer records exact source hashes and SPDX declarations but deliberately sets `license_verified=false` when rights are not verified. The previous preflight found all 143 files lacked SPDX declarations; do not redistribute those source files on the assumption that the repository licence applies.

## Prior bounded preflight evidence

The ephemeral preflight run [#49000179509](https://github.com/Shrulex/chain2wire-soc/actions/runs/49000179509) imported 143/143 contracts (zero skipped), emitted 72,028 syntax nodes and 212 weak positive node labels. The source/graph JSONL was deleted after the run; aggregate metadata only was retained. No model was trained and no detection metric was computed.

The prior split was 100/21/22 contracts and grouped by exact source SHA only. Clone/template/repository lineage leakage remains possible. A positive node label means the upstream vulnerable-line annotation applies; an unannotated node is not a verified-safe negative. These labels do not establish exploitability, runtime behavior, or independently confirmed vulnerability status.

## Permitted use

- Parser, AST, syntax-node and importer regression coverage.
- Weakly supervised source-line localization experiments with explicit lineage/leakage caveats.
- Source metadata and licence-audit workflow testing.

## Prohibited claims from this source alone

- Binary safe-versus-vulnerable contract classification.
- False-positive-rate or benign-specificity estimates.
- Exploit-confirmed vulnerability recall.
- Cross-layer repository/build/container/runtime provenance effectiveness.
- General SOC incident-detection performance.

A future performance experiment requires verified per-file rights, lineage-aware grouping, independently reviewed labels and an explicit distinction between vulnerable-line annotations and safe negatives.
