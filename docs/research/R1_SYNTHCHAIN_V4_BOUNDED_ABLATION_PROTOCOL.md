# R1 bounded SynthChain v4 ablation protocol

**Status:** protocol and deterministic scenario-group allocation frozen on 27 December 2026. Dataset remains NOT_ADMITTED for supervised detection; the graph-versus-tabular experiment has not run. This bounded runtime-telemetry study does not replace the full PR/build/container provenance hypothesis.

## 1. What this dataset can test

SynthChain public v4 contains 593,729 normalized runtime telemetry records across seven controlled software-supply-chain scenarios and 11 telemetry source types. Its publisher-verified IOC ground truth contains 2,919 unique positive file-line records across 22 files. The separate step-event excerpts contain 82,094 rows but only for SC1, SC2 and SC4.

**Latest source-lineage audit:** all 82,094 step-event rows map by source_file suffix to exactly one member in the pinned archive (zero ambiguous and zero missing). The latest paired timestamp-policy audit [#52776958182](https://github.com/Shrulex/chain2wire-soc/actions/runs/52776958182), artifact [#18251906308](https://github.com/Shrulex/chain2wire-soc/actions/runs/52776958182/artifacts/18251906308), finds 2,623 unique candidates under the conservative naive-distinct policy (2,619 SC4 Zeek plus four SC1 Azure process rows) and 28,910 under the UTC-normalized policy, with 5,144 ambiguous rows. All 2,623 conservative candidates are shared; UTC adds 26,287 candidates and has zero reverse collisions. The UTC assumption is motivated by the paper's consistent-time-basis description, but the parser implementation is absent from the public archive and the assumption remains independently unverified. These are candidate links pending independent review, not admitted event-level ground truth.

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

## 2A. Deterministic event-row linkage feasibility check

Before treating the missing publisher crosswalk as an absolute blocker, attempt a bounded, reproducible linkage audit using the fields already present in the 82,094 step-event rows. These rows include timestamp, source, step, source-file path and, depending on source, command/executable, user, PID/PPID, network tuple, protocol and excerpt fields. This creates a testable candidate route to exact raw-record linkage; it does **not** establish that linkage exists.

The linkage audit must:

1. Verify the pinned archive SHA-256 and the exact step-event CSV member hashes before parsing.
2. Resolve each publisher `source_file` to exactly one archive member using the existing deterministic suffix rules; preserve the original path and resolved member.
3. Define source-specific canonicalization from the actual raw member schema. Never coerce missing values, round timestamps, drop distinguishing fields, or normalize command text in ways that can merge distinct events. If serialized step/raw timestamps have different precision, a fallback may truncate only the higher-precision value to the common serialized precision (never round); for OUTBOUND_CONN this fallback is permitted only when all five network tuple fields (source/destination IP, source/destination port and protocol) match exactly and the raw-record match is unique. Record the matching mode and common precision.
4. Match on the strongest fields actually shared by the step row and raw record: source identity, timestamp at its documented precision, and available source-specific identifiers/payload fields (for example PID/PPID, executable/command, network tuple, protocol and excerpt). A timestamp-only match is insufficient.
5. Emit candidate cardinality for every step row: zero matches, exactly one match, or multiple matches. Only exact, unique, one-to-one matches may be marked `LINKED_EXACT`; zero matches remain `UNRESOLVED`; multiple matches remain `AMBIGUOUS`.
6. Check reverse uniqueness (one raw record must not be assigned to multiple distinct step rows unless the publisher documents that relationship), report collisions and all excluded rows, and independently inspect a blinded sample of matches and non-matches.
7. Bind the output to archive, CSV, code, schema and configuration hashes. Do not use the resulting linkage to infer benign labels; publisher step annotations remain publisher-provided evidence, not independent adjudication.

The latest CI-generated, hash-only review packet contains a deterministic sample of 100 proposed unique links, 100 ambiguous matches and 100 unresolved rows for each of two separate reviewers (300 tasks per reviewer). Reviewers verify proposed raw-line locators against the pinned archive while blinded to detector/model outputs; ambiguous rows require adjudication across candidate locators; unresolved rows are reviewed for missing schema/crosswalk information. The two reviewer CSVs contain only their own verdict field, row hashes and member/line locators—no raw telemetry values or other reviewer's verdict. The packet itself is not an admission decision.

A complete deterministic audit may establish exact event-to-raw-record lineage without a publisher-supplied line number if the join is unique, reversible and independently verified. If source schemas lack enough distinguishing fields, retain the unresolved rows and request the publisher/custodian crosswalk. The acceptance threshold and adjudication sample must be frozen before examining graph-versus-tabular outcomes.

**Current state:** the exact-head lineage-only workflow [#52771496684](https://github.com/Shrulex/chain2wire-soc/actions/runs/52771496684) completed and emitted artifact [#18248094375](https://github.com/Shrulex/chain2wire-soc/actions/runs/52771496684/artifacts/18248094375). It found 2,619 unique exact-field candidates and zero reverse collisions. All candidates are confined to three SC4 Zeek members: 1,798 DNS, 424 file and 397 HTTP rows. All 74,257 step rows referencing Suricata `eve.json` missed exact timestamp lookup and shared-precision buckets. A further 2,312 rows lacked sufficient shared identifiers and six `auth.log` rows remained unsupported. The two reviewer-specific files contain the same 100 proposed-link and 100 unresolved tasks but expose only their respective verdict field: reviewer 1 SHA-256 `77ea92ad2acf1bf23b15076fb96504675c52a9a8e5b631ce8588bccfea11d60b`; reviewer 2 SHA-256 `dfea19052056f128afcccd1ab51df2d2d0631fd5a8799c1a3a7e4a5cd62473b7`. **Admission remains NOT_ADMITTED** until two independent reviews and publisher/custodian attestation are returned. The paired graph/tabular detector experiment has not run; no event-level FPR, specificity, precision or detection-lift claim is allowed.

### Timestamp-policy sensitivity

The paired policy comparison in workflow [#52776958182](https://github.com/Shrulex/chain2wire-soc/actions/runs/52776958182) runs both naive-distinct and UTC-normalized audits against the same archive. The naive-distinct policy yields 2,623 unique candidates, 77,153 no-candidate rows, 2,312 insufficient-identifier rows and six unsupported rows. The UTC policy yields 28,910 unique candidates, 5,144 ambiguous rows, 45,722 no-candidate rows, 2,312 insufficient-identifier rows and six unsupported rows. All 2,623 conservative candidates are included in the UTC set; the UTC assumption adds 26,287 unique candidates, mostly SC4 Suricata EVE. The UTC result remains sensitivity-only until publisher/custodian confirms timestamp semantics and independent reviewers verify the additional candidates. See [R1 timestamp-policy comparison and review handoff](R1_TIMESTAMP_SEMANTICS_SENSITIVITY_2026-12-30.md). Neither policy admits the dataset.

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
- The 82,094 case-evidence step rows map to unique archive members. A strict exact-field audit found 2,619 candidate raw-record links (all SC4 Zeek DNS/file/HTTP) but did not resolve the remaining 79,475 rows. The candidates remain pending independent reviewer decisions; no exact step-row-to-IOC-positive-line equivalence or benign labels are inferred.

**Admission decision remains NOT_ADMITTED for supervised detection.** The archive and IOC line audit is reproducible, but the 78 Parquet offsets, four blank references, 685 literal nonmatches, missing independently adjudicated benign cohort, and absent direct graph-versus-tabular experiment prevent a stronger claim. Do not report FPR, specificity, precision over all telemetry, or attack-detection lift from these labels.
