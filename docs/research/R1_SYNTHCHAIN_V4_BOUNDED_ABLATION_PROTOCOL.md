# R1 bounded SynthChain v4 ablation protocol

**Status:** protocol and deterministic scenario-group allocation frozen on 27 December 2026. Dataset remains NOT_ADMITTED for supervised detection; the graph-versus-tabular experiment has not run. This bounded runtime-telemetry study does not replace the full PR/build/container provenance hypothesis.

## 1. What this dataset can test

SynthChain public v4 contains 593,729 normalized runtime telemetry records across seven controlled software-supply-chain scenarios and 11 telemetry source types. Its publisher-verified IOC ground truth contains 2,919 unique positive file-line records across 22 files. The separate step-event excerpts contain 82,094 rows but only for SC1, SC2 and SC4.

**Latest source-lineage audit:** all 82,094 step-event rows map by source_file suffix to exactly one member in the pinned archive. The UTC-normalized raw-record audit found 28,910 unique candidates, 5,144 ambiguous rows and 48,040 unresolved/insufficient/unsupported rows; see the exact-field audit below. Candidate links are not independent validation and do not admit the dataset; blinded review and publisher/custodian confirmation remain mandatory.

This supports a bounded question:

> On identical sanitized multi-source runtime telemetry, does an explicit event-relationship graph improve reconstruction/coverage of publisher-labelled IOC events and manually documented attack-step evidence compared with a tabular event representation?

It does **not** directly test whether Chain2Wire's PR/build/container provenance edges improve enterprise SOC attack detection. The public artifact does not establish a complete PR/build/container provenance corpus.

## 2. Ground-truth contract

- Parse `iocs/ioc_ground_truth.json` using the publisher's line-index contract: all line numbers are one-indexed; CSV line 1 is the header; NDJSON line 1 is the first record.
- Deduplicate repeated IOC references within each file by unique line number, not across files. The publisher metadata reports 2,919 unique file-line records from 3,223 raw IOC line references.
- Keep the 2,919 IOC-labelled file-line records as positive evidence only.
- A record not listed in the IOC ground truth is **unknown**, not benign.
- The publisher's 74-to-21 candidate-window result is a candidate-volume proxy. Its attack/benign labels derive from scenario attack intervals, not independent per-event adjudication.
- Use the case-evidence step labels only for their documented scenarios (SC1, SC2, SC4). Do not impute missing steps in SC3/SC5/SC6/SC7 as negatives.
- Preserve source-file and line-number references as provenance; do not treat timestamps, host/user equality or endpoint similarity as causal proof.

## Exact-field feasibility audit — 30 December 2026

The latest UTC-normalized, lineage-only workflow [#52771915241](https://github.com/Shrulex/chain2wire-soc/actions/runs/52771915241) verified the pinned v4 archive (SHA-256 `b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893`) and processed all 82,094 publisher step-event rows. Artifact [#18249911341](https://github.com/Shrulex/chain2wire-soc/actions/runs/52771915241/artifacts/18249911341) ZIP SHA-256: `d5f9a6897f10f148e90507a01b07e44c81a2df7ba5ca1f144d48b872010d288f`. Step-lineage JSON SHA-256: `3df5e9a91d7cb58c8752ec7436d47b72a4d52799546565d91e60171be7d9a9c4`.

The audit normalizes timezone-naive ISO timestamps as UTC, consistent with the publisher's `ana/analysis/candidate_reduction.py` UTC parsing and UTC-designated Azure columns. For OUTBOUND_CONN rows with differing serialized precision, it truncates only to common precision (never rounds) and requires all five network tuple fields to match exactly. It preserves fractional precision, reports per-source timestamp ranges and match modes, and checks reverse uniqueness. No timestamp-only joins are permitted.

| Outcome | Rows | Share |
|---|---:|---:|
| Unique one-to-one candidate links, no reverse collision | 28,910 | 35.2157% |
| Ambiguous multiple raw-record candidates | 5,144 | 6.2660% |
| No timestamp/field candidate | 45,722 | 55.6947% |
| Insufficient shared identifiers | 2,312 | 2.8163% |
| Unsupported raw source format/schema | 6 | 0.0073% |
| Reverse collisions | 0 | 0% |

The 28,910 unique candidates comprise 26,287 SC4 Suricata `eve.json` OUTBOUND_CONN rows (25,463 exact-timestamp and 824 shared-precision), 2,619 SC4 Zeek OUTBOUND_CONN rows (1,798 DNS, 424 file, 397 HTTP), and four SC1 Azure process rows. The 5,144 ambiguous rows are all in `eve.json` (5,037 exact-timestamp and 107 shared-precision). The shared-precision fallback added 824 unique links but also surfaced 107 ambiguous rows. Of 74,257 `eve.json`-referencing rows, 42,826 had no matching timestamp bucket at any permitted precision.

**Admission remains NOT_ADMITTED.** These are exact-field candidates, not independently verified source-line mappings or labels. Ambiguous, unmatched, insufficient-identifier and unsupported rows remain unknown. The reviewer-separated packet implementation is merged in [PR #361](https://github.com/Shrulex/chain2wire-soc/pull/361). The earlier artifact [#18249278245](https://github.com/Shrulex/chain2wire-soc/actions/runs/52772629560/artifacts/18249278245) is retained as an audit snapshot only and **must not be distributed**: it predates the final submission schema and lacks the verified-line evidence fields now required by the validator.

The current Track B closeout branch upgrades the packet to schema 1.1.0. Each reviewer file includes `verified_source_archive_member`, `verified_raw_line_number_1_indexed` and `verified_raw_line_sha256`. The manifest records sample composition and task-specific verdicts. The validator binds submissions to the exact packet manifest and pinned archive, checks immutable row identities and reviewer separation, verifies every claimed physical-line SHA-256 against the archive, and reports inter-rater agreement and disagreements for adjudication.

See [R1 reviewer instructions and submission validation](R1_REVIEWER_INSTRUCTIONS.md) for allowed verdicts and the command. The upgraded reviewer files must be regenerated from the latest exact-head workflow after this branch is rebased and merged. Until that artifact exists, the R1 handoff is prepared but not distributable. When available, send each reviewer only their own CSV; never send the combined custodian-only file. No reviewer decisions or custodian attestation are available.

No paired graph/tabular detector experiment is admitted. No benign labels, FPR, specificity, precision over all telemetry, graph lift or detection improvement may be inferred from these publisher-annotated positive-only records.

## 3. Paired comparison

Use the same raw records, normalized fields, IOC positives, scenario groups and train/validation/test allocation in both arms.

| Arm | Representation | Permitted relationships |
|---|---|---|
| T — tabular baseline | Per-event feature rows | Same timestamp, process, flow, source, file and network fields available to G |
| G — graph | Event nodes plus typed relationships | Explicit process/parent, stable flow/UID, file/hash and source-reference relationships only; temporal/IP/user-only edges remain contextual features and must not be described as causal |

The tabular arm must receive the same evidence fields as the graph arm. Do not give the graph arm extra labels, extra sources or a larger time window.

## 4. Grouping and leakage controls

- Group by scenario (SC1–SC7); never split individual events randomly across train and test.
- Freeze the split manifest before feature/model selection.
- Report all seven per-scenario outcomes. A seven-group benchmark is too small for broad enterprise generalization claims.
- Do not bootstrap 593,729 event rows as if they were independent.
- Do not train against `ana/total_scenarios.csv`, `paper_claims.json`, precomputed chain outputs or publisher reconstruction metrics as if they were independent labels.
- If using publisher tagger/graph code as a baseline, pin its archive SHA-256 and report its exact version/configuration. Do not silently reuse its outputs as labels.


## Frozen scenario-group allocation — 27 December 2026

A deterministic, whole-scenario split design is now frozen in [SYNTHCHAIN_V4_SCENARIO_SPLIT_MANIFEST.json](SYNTHCHAIN_V4_SCENARIO_SPLIT_MANIFEST.json). It pins the latest public archive SHA-256 and defines seven outer folds: each SC1–SC7 scenario is held out exactly once for test and exactly once for validation; the remaining five scenarios form training data. The validation scenario is the next numeric scenario with wraparound. This avoids event-level leakage and prevents the split from being chosen after model inspection.

**Scope boundary:** this freezes the allocation design only. It does not admit the dataset, resolve the 78 Parquet offsets/four blank references/685 literal nonmatches, establish row-to-source-line mappings, or create benign labels. The primary metric remains positive-only recall/coverage over independently resolvable IOC-positive file-line references. Unmatched events remain unknown; FPR, specificity and false-positive reduction are prohibited. The actual graph-versus-tabular experiment has not run.

## 5. Metrics that are defensible

Primary, positive-label metrics:
- IOC-positive recall/coverage at the file-line level.
- Scenario-level recall and source coverage.
- Reconstruction of documented attack-step evidence, but only for SC1/SC2/SC4 and only against the published step-event subset.
- Per-scenario graph connectivity and evidence-path completeness, with explicit edge-type breakdown.

Do not report FPR, specificity, precision over all events, or false-positive reduction unless a genuinely labelled benign cohort is identified and independently reviewed. Unmatched events remain unknown. Candidate-volume reduction may be reported only as the publisher-defined time-window proxy, not detector accuracy.

## 6. Required preflight before running

1. Complete the latest v4 audit and verify the IOC metadata/per-scenario dedup counts.
2. Review `artifact/CLAIMS.md`, `DATA.md`, `SECURITY.md`, root `LICENSE`, `ana/labeling/rules.py`, `tagger.py`, `ana/recons/event_graph.py`, `chain_builder.py`, `candidate_reduction.py` and `benign_fp_eval.py`.
3. Reproduce publisher fast tables with `make smoke`, `make reproduce-report`, `make verify` in a no-secrets, non-privileged, offline-after-install CI job; upload only logs and derived summary outputs.
4. Resolve all IOC source-file references to exact normalized event records and verify line offsets.
5. Freeze the scenario-group split and comparison protocol.
6. Run the paired graph/tabular study and preserve per-scenario outputs and exclusions.

## 7. Full-thesis limitation

Even a successful v4 graph-versus-tabular result would establish only a bounded multi-source runtime-telemetry reconstruction result. It would not prove the complete Chain2Wire thesis about PR/build/container provenance or deterministic verification. That requires a separate labelled cohort with explicit source/build/container evidence and independent adjudication.

## Exact IOC source-line audit — PR #317

The latest pinned v4 acquisition workflow [#51991645834](https://github.com/Shrulex/chain2wire-soc/actions/runs/51991645834), artifact [#17929121158](https://github.com/Shrulex/chain2wire-soc/actions/runs/51991645834/artifacts/17929121158), now verifies IOC references against archive bytes without extracting or executing publisher files.

- The publisher count remains 2,919 unique file-line references across 22 files, and the audit independently reproduces that count.
- 2,841 references point to text members with unique archive paths and in-range one-indexed physical lines: zero missing/ambiguous files and zero out-of-range/invalid text offsets.
- 78 references point to `SC2/azure_events.parquet`. Parquet is a binary columnar format, not a line-indexed text file. These 78 offsets are explicitly unsupported and are not mapped to byte offsets or silently transferred to the CSV twin. A publisher-defined row-index contract or independently verified CSV/Parquet row-order equivalence is required.
- Four SC1 `azure_process.csv` references (lines 65, 75, 78 and 86) point to physically blank lines. The adjacent lines do not contain the literal IOC value. No offset correction is inferred. These remain unresolved positive labels.
- Therefore 2,837 non-empty text-line locations are presently verifiable; 2,152 contain the literal IOC value as a substring and 685 do not. Literal substring matching is diagnostic only; a non-match is not a benign label and may reflect encoding/normalization or annotation semantics.
- The 82,094 case-evidence step rows map to unique archive members. A subsequent strict exact-field audit found 2,619 candidate raw-record links (all SC4 Zeek DNS/file/HTTP) but did not resolve the remaining 79,475 rows. The 2,619 candidates remain pending independent reviewer decisions; no exact step-row-to-IOC-positive-line equivalence or benign labels are inferred.

**Admission decision remains NOT_ADMITTED for supervised detection.** The archive and IOC line audit is reproducible, but the 78 Parquet offsets, four blank references, 685 literal nonmatches, missing independently adjudicated benign cohort, and absent direct graph-versus-tabular experiment prevent a stronger claim. Do not report FPR, specificity, precision over all telemetry, or attack-detection lift from these labels.
