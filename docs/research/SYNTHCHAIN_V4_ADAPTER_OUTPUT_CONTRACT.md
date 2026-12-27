# SynthChain v4 positive-only reference adapter contract

The executable adapter is `eval/adapt_synthchain_v4.py`. It consumes the byte-level report emitted by `.github/workflows/synthchain-acquisition.yml` and the frozen seven-scenario split manifest. The workflow reacquires the pinned Zenodo record, checks the publisher MD5 and archive SHA-256, builds the source-line audit, runs the adapter, and uploads only derived audit/reference manifests (never the raw archive).

## Exact label mapping

| Publisher reference class | Adapter label | Count |
|---|---|---:|
| Literal IOC value found on exact audited text line | `IOC_POSITIVE` | 2,152 |
| Non-literal text reference | `UNKNOWN` | 685 |
| Blank text line | `UNKNOWN` | 4 |
| Parquet/binary offset without verified row-index contract | `UNKNOWN` (file-level count summary; no fabricated line/offset identifiers) | 78 |
| **Total** | **Positive + unknown only** | **2,919** |

The adapter fails closed unless the pinned archive hash, source-reference totals, line counts, seven-scenario split partition and one-time test/validation holdouts reconcile exactly. It emits archive-member path, one-indexed line number, source-line SHA-256 and IOC types for text references. Raw IOC values and source-line contents are not copied into the adapter artifact.

## Split semantics

The adapter preserves the frozen seven-fold leave-one-scenario-out design. Each scenario is test exactly once, validation exactly once, and training in the other five scenario roles. No event-level randomization or cross-scenario fold leakage is permitted.

## Explicit limits

This is a **positive-only source-line reference adapter**, not a normalized telemetry-event adapter or a detector evaluation. It does not create negative/benign labels. The 82,094 publisher step-event rows still have no source-line locator, so they cannot yet be joined to the audited source-line references. The 78 Parquet offsets remain unresolved because the publisher's line-index contract does not define Parquet row semantics. The 685 non-literal and four blank references remain unknown.

Consequently, the paired graph-versus-tabular experiment is **not run by this adapter**. A defensible comparison still needs an independently validated mapping from step-event rows to raw event records and a predeclared graph/tabular representation that consumes identical evidence without treating unknowns as negatives. Do not report FPR, specificity, precision over all telemetry, false-positive reduction, or detection lift from this adapter output.

## Exact-head adapter execution — 27 December 2026

The updated acquisition-plus-adapter workflow [#52146687533](https://github.com/Shrulex/chain2wire-soc/actions/runs/52146687533) completed successfully on PR head `dce3ce316add24c30cd3c04a199f6f369996391c`. Its derived-only artifact is [#17989774507](https://github.com/Shrulex/chain2wire-soc/actions/runs/52146687533/artifacts/17989774507).

| Artifact | SHA-256 |
|---|---|
| Complete derived evidence ZIP | `13eb00b76d3596c709e71f502d87fa222c5e602f9a1d14983ce5ff624c16038a` |
| `synthchain-v4-adapted-references.json` | `ea2b90b1b9cdd5e0de73b20926c7637524a2094e7bf47e9cd8b908cc1e06b1e4` |
| `synthchain-latest-release-audit.json` | `e60ecd17523845e8363849867ef16f88779225702973c96cf224592858aa7048` |
| `synthchain-acquisition-manifest.json` | `29c9b5f714998ce3a8489564e5b781c5ae559eaab496080ea3fd889efba17001` |
| `synthchain-related-record-metadata.json` | `6e4855fb240391191383d26ba89f88437afe8d7f37630f3d63b1a68dc8a4d881` |

The adapter artifact contains 2,841 exact text source-line references (2,152 IOC-positive; 689 unknown) and a separate 78-count Parquet unknown summary. It does not invent row IDs for Parquet offsets.

| Scenario | IOC-positive | Unknown text | Unknown binary offsets | Unknown total |
|---|---:|---:|---:|---:|
| SC1 | 612 | 44 | 0 | 44 |
| SC2 | 0 | 0 | 78 | 78 |
| SC3 | 288 | 1 | 0 | 1 |
| SC4 | 22 | 29 | 0 | 29 |
| SC5 | 334 | 499 | 0 | 499 |
| SC6 | 346 | 31 | 0 | 31 |
| SC7 | 550 | 85 | 0 | 85 |
| **Total** | **2,152** | **689** | **78** | **767** |

All seven whole-scenario folds were materialized and validated. This is adapter execution evidence only; it is not a paired graph-versus-tabular experiment and yields no detector metrics.

## External dependency before the paired graph/tabular experiment

The publisher's 82,094 step-event rows currently resolve to exactly one archive member each, but the CSV rows contain no source-record ID, raw-line number or byte offset. File-level resolution is not row-level identity. Timestamp-only, host/user, endpoint or nearest-neighbour joins would be ambiguous/contextual and are not accepted as ground truth.

The publisher or an independent data custodian must provide a versioned crosswalk for the step-event subset with at least:

```csv
scenario,step_event_row_sha256,source_archive_member,source_record_id,line_number_1_indexed,record_locator_kind,source_schema_version
```

For text sources, `line_number_1_indexed` must identify the exact physical source line and be independently verified against the pinned archive. For Parquet, provide a documented row-group/row-index contract and file SHA-256; do not reinterpret a byte offset as a row number. Every crosswalk row must be uniquely resolvable; duplicate, missing or ambiguous mappings remain UNKNOWN and are reported separately.

Until this crosswalk exists, the paired graph/tabular experiment is **BLOCKED_EXTERNAL**. The repository adapter and real-data audit are complete, but the crosswalk is not present in the public release. No event-level model, path-completeness metric or graph-versus-tabular lift is reported.
