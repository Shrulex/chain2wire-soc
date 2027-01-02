# SynthChain v4 uploaded-archive re-audit — 2 January 2027

## Decision

**Archive integrity verified; source-lineage admission remains NOT_ADMITTED.** The uploaded ZIP is byte-identical to the pinned archive by SHA-256. It supports the existing positive-only reference adapter and frozen seven-scenario split. It does not supply the missing step-event-to-source-record crosswalk or independent benign labels.

## 1. Frozen input and integrity

| Field | Result |
|---|---|
| Input | `SynthChain-CCS26-AE.zip` |
| Size | 37,510,303 bytes |
| SHA-256 | `b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893` |
| ZIP test | PASS |
| Members | 200 |
| Duplicate member names | 0 |
| Internal SHA-256 manifest | 199/199 entries matched |
| Expanded bytes | 457,970,837 |
| Original archive | Preserved unchanged |

The archive was inspected read-only and extracted only to a disposable working copy for the artifact smoke test. The artifact's `make smoke` command passed. The full `make reproduce-report` attempt did not complete within the available execution window; it is not counted as a reproduction pass.

## 2. DOI and version reconciliation

DataCite metadata surfaced through the contributor ORCID record identifies concept DOI `10.5281/zenodo.18481571` and lists version DOIs `10.5281/zenodo.22133645`, `10.5281/zenodo.18545445`, `10.5281/zenodo.18481572`, `10.5281/zenodo.23884315`, and `10.5281/zenodo.22133892`. Thus `18545445` and `23884315` are version DOIs within the same record family, not unrelated dataset identities. [Contributor/DataCite metadata](https://orcid.org/0000-0003-1517-6757).

The uploaded ZIP's MD5 matches the file checksum published for record `22133645` (v3). The prior repository acquisition audit records the same archive checksum on latest-version record `23884315`. The archive's internal README and `CITATION.cff` still cite `18545445`, which is an earlier version DOI. The exact Zenodo API metadata for `23884315` was not retrievable in this audit session, so its version-specific date, complete file list, and direct file-checksum association were not independently re-fetched. The archive payload is nevertheless pinned by SHA-256 and matches the repository's previously pinned v4 bytes.

**Action:** ask the publisher/custodian to confirm the preferred citation (concept DOI vs version DOI), the exact version identifier, and whether the embedded citation file is intentionally left pointing to the earlier version. Do not rewrite original archive metadata.

## 3. Dataset scope and IOC contract

The publisher describes seven controlled scenarios, eleven telemetry source types, 593,729 normalized telemetry records, and 2,919 unique IOC file-line/offset locators across 22 IOC-bearing files. The repository's existing corrected byte audit records 3,223 raw references deduplicated within each file to 2,919 unique file-line records.

The existing adapter's deduplicated classification is:

| Class | Count | Adapter treatment |
|---|---:|---|
| Literal IOC value on exact text line | 2,152 | `IOC_POSITIVE` |
| Non-literal text reference | 685 | `UNKNOWN` |
| Blank text reference | 4 | `UNKNOWN` |
| Parquet/binary offset without row-index contract | 78 | `UNKNOWN` |
| **Total** | **2,919** | 2,152 positive; 767 UNKNOWN |

The adapter does not create benign labels. Unmatched telemetry is unknown. The seven-scenario split is frozen at whole-scenario level; no row-random split is permitted.

Two SC5 annotation objects have `count` values that differ from their explicit line-list lengths: `malicious_binary` 21 vs 15, and `cloud_recon` 71 vs 19. This may reflect different count semantics rather than an error; publisher clarification is required before interpreting the fields as equivalent.

## 4. Source-file and step-event lineage

The existing deterministic audit maps all 82,094 publisher step-event rows to exactly one archive member by source-file suffix (zero missing and zero ambiguous archive-member mappings). This is **file-level** resolution only. The step-event CSVs do not provide a source-native record ID or raw physical line/Parquet row locator, so direct step-row-to-raw-record/IOC-line lineage is not established.

The reproducible timestamp-policy audit reports:
- 2,623 conservative candidate links with timezone-naive timestamps kept distinct (2,619 SC4 Zeek plus four SC1 Azure process candidates);
- 28,910 candidates under the UTC-normalized sensitivity policy;
- 5,144 ambiguous UTC-policy rows;
- 26,287 UTC-only additional candidates.

These are candidates, not confirmed ground truth. The UTC interpretation remains unverified because the publisher parser implementation and per-source timestamp contract are not in the public archive. Timestamp-only, host/user-only, endpoint-only and nearest-neighbour joins are not accepted as exact lineage.

Observed timestamp representations include timezone-naive Azure fields explicitly labelled `[UTC]`, timezone-naive Zeek `ts`, Suricata EVE timestamps with `-0500`, Linux auth timestamps with `-05:00`, and Tracee epoch-nanosecond values. Preserve original strings and source-specific semantics; do not silently interpret naive values as UTC.

## 5. Licensing and redistribution

The archive root `LICENSE` and `CITATION.cff` declare Apache-2.0. The prior repository acquisition record describes a record-level CC BY 4.0 licence. These may apply to different layers (archive/code vs deposited dataset), but the scope is not independently resolved. No blanket redistribution permission is inferred for upstream telemetry, third-party files, or derived material. Request a component-level rights statement from the publisher/custodian.

## 6. Reproduction and claim boundary

- Archive integrity and internal manifest: passed.
- Artifact `make smoke`: passed; it detected the Table 6 `n_SC=5` vs three unique scenarios discrepancy.
- Full `make reproduce-report`: attempted but did not finish within the available execution window; not a pass.
- No original artifact or dataset metadata was modified.
- The artifact's publisher claim values remain claims to reproduce, not Chain2Wire independent results.

## 7. R1 admission decision and precise external dependency

**R1 remains NOT_ADMITTED.** The existing positive-only adapter and whole-scenario split are repository-complete, but the paired graph/tabular experiment is blocked by the missing source-native crosswalk for 82,094 step-event rows, timestamp semantics, and independent lineage review. Publisher/custodian clarification is also required for version/citation identity, component-level licensing, and SC5 count semantics.

The existing request `R1_PUBLISHER_CROSSWALK_REQUEST.md` has been expanded with the exact follow-up questions. It is prepared for external use; **no message has been sent and no publisher response is claimed**.

## 8. Evidence references

- Pinned archive SHA-256: `b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893`.
- Existing adapter: `eval/adapt_synthchain_v4.py`.
- Adapter output contract: `SYNTHCHAIN_V4_ADAPTER_OUTPUT_CONTRACT.md`.
- Timestamp sensitivity: `R1_TIMESTAMP_SEMANTICS_SENSITIVITY_2026-12-30.md`.
- Publisher crosswalk request: `R1_PUBLISHER_CROSSWALK_REQUEST.md`.
- Archive audit baseline: `SYNTHCHAIN_V4_ARCHIVE_AUDIT_2026-12-26.md`.
