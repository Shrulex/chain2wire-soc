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
