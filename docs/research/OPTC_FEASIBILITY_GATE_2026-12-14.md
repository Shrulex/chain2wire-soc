# OpTC feasibility gate for Chain2Wire-SOC

**Audit date:** 14 December 2026  
**Application baseline:** `4cb6b3fcc254bd1adbe3474c351145d9e10d4e34`  
**Decision:** candidate for a bounded cross-layer feasibility pilot; **not yet an admitted empirical dataset**.

## 1. Official release facts inspected

Primary source: [FiveDirections/OpTC-data](https://github.com/FiveDirections/OpTC-data), especially its [release README](https://github.com/FiveDirections/OpTC-data/blob/master/README.md), [eCAR data model](https://github.com/FiveDirections/OpTC-data/blob/master/ecar.md) and [errata](https://github.com/FiveDirections/OpTC-data/blob/master/errata.md).

The official README describes approximately 1 TB of compressed JSON-compatible telemetry collected over two weeks in an instrumented environment. The planned scale was 1,000 hosts, but the data release contains records from 500 hosts because of collection-space constraints. The experiment began with benign record generation, followed by red-team malware injection while benign traffic continued. This is useful for temporal and background-activity evaluation, but it does not mean every record during the red-team period is malicious.

The public release repository itself contains only the ground-truth PDF, README, eCAR notes and errata. The large telemetry collection is hosted separately on Google Drive. The data are stated to be public domain / Distribution A, but the release is explicitly supplied as-is with no accuracy warranty. No telemetry archive was downloaded or copied into this repository during this audit.

## 2. File groups and cross-source join structure

The release describes three data folders:

| Folder | Meaning | Intended use / caveat |
|---|---|---|
| `ecar` | Endpoint eCAR events | Host/process/object/action evidence. Has `short`, `evaluation`, and `benign` subsets. |
| `bro` | Network sensor records, arranged by date | Network flow/session evidence. Its date/file manifest must be pinned for any pilot. |
| `ecar-bro` | eCAR FLOW-START events annotated with a `bro-id` | Explicit bridge between endpoint-side event records and the corresponding network-flow record. Prefer this join over inferred joins from IP/time alone. |

The `short` folders are explicitly described as containing incomplete/missing data; exclude them from a primary labelled pilot unless testing missing-data robustness as a separate experiment. Keep the `evaluation` and `benign` subsets distinct and preserve their original file names and provenance.

This structure is important: `ecar-bro` supplies a candidate cross-layer identifier, not a guarantee that every endpoint action has a corresponding network flow or that every `bro-id` is complete and unique. Verify its cardinality, null rate, duplicate rate and one-to-many behavior against the actual selected files before using it as a join key.

## 3. eCAR identity semantics

The eCAR notes describe fields including event UUID `id`, `hostname`, `objectID`, `object`, `action`, `actorID`, process/thread IDs, `principal` and a `properties` map. Timestamp representation must be normalized carefully: the schema notes describe `timestamp_ms`, while the example object uses `timestamp`. Do not silently assume a single unit or key; profile the selected files.

The release notes state that missing process detail can be represented by PID/TID/PPID `-1`, PID `0`, or an all-zero process UUID. Treat these as explicit missing-value sentinels, never as valid shared process identities. Preserve the original value and add a normalized nullable representation.

## 4. Release errata that affect provenance and labels

The official errata list four known defects that must become explicit data-quality checks:

1. **Duplicate process objects:** multiple process sources are not fully deconflicted; only one is used as the correlated process object. Detect duplicate object/process identities and avoid counting them as independent evidence.
2. **Missing executable hashes on module loads:** hashes available on process executions are absent from module-load records. Hash-based process-to-module joins will be incomplete; do not infer a clean or unrelated state from missing hashes.
3. **Invalid FLOW-OPEN acuity:** `acuity_level` is `0` on FLOW-OPEN events although the stated expected categories are 1–5. Treat this as a known invalid/unknown field, not as a benign value.
4. **Inconsistent file path representation:** paths can use drive-letter notation or device paths such as `/device/HardDisk0/`. Add a reversible path-normalization layer and retain the source path; do not join solely on unnormalized path strings.

These defects directly affect event identity, evidence completeness and false-join rates. Report their prevalence in every pilot split and stratify results where appropriate.

## 5. Ground-truth status

The official repository lists `OpTCRedTeamGroundTruth.pdf` as the red-team ground truth. This metadata audit confirmed the file exists and inspected the README/eCAR/errata descriptions, but did **not** transcribe the PDF's event timeline or map its red-team actions to concrete telemetry records. Therefore, OpTC is not yet label-admitted for incident-level evaluation.

Before any training or detection claim, a separate ground-truth audit must record for each selected red-team activity:
- the original page/table/paragraph reference in the PDF;
- attack/action description and the ground-truth time interval, with timezone/unit;
- host(s), identity/account, process or executable identifiers where actually provided;
- which eCAR event IDs and BRO/flow IDs are explicitly or defensibly linked;
- ambiguous, missing, out-of-window and contradictory cases;
- the rule used to assign positive, negative, background or unknown labels.

Do not label every event in an evaluation-period folder as malicious. Benign activity continues during red-team activity, and non-mentioned events are not automatically verified benign.

## 6. Bounded pilot design

A feasible first pilot should use a **small, complete, pinned subset**, not the full terabyte release and not a laptop-scale archive download.

1. Select a small number of complete `evaluation` and `benign` files covering one ground-truth activity and its matched benign background. Exclude `short` records from the primary experiment.
2. Record release commit, Google Drive file IDs/paths if exposed, exact file names, compressed/uncompressed byte sizes, SHA-256 and retrieval timestamp in a split manifest.
3. Transcribe the relevant ground-truth PDF material before examining model scores. Freeze the mapping rules and unknown/negative semantics.
4. Profile eCAR event IDs, host coverage, timestamp field/unit, PID sentinel frequency, duplicate process objects, path forms and missing module-load hashes.
5. Profile `ecar-bro` `bro-id` nulls/duplicates/cardinality, then verify exact links into the selected `bro` records. A join through `bro-id` is primary; tuple/time matches are a separately labelled weaker baseline only.
6. Create a versioned normalized table that preserves raw IDs and fields, original timestamps and source file hashes. Do not overwrite source values.
7. Compare three correlation methods: (A) exact bridge IDs and explicit process/evidence references; (B) endpoint/process tuple plus bounded time window; (C) time/IP-only naive baseline. The weaker methods are comparators, not the ground truth.
8. Report edge precision/recall, false-link rate, orphan/coverage rate, attack-step path coverage, missing-ID sensitivity, duplicate-induced inflation, clock-skew sensitivity and benign false-link rate.
9. Split by host and campaign/time block; never place records from the same attack step or duplicated process object in both train and test. Retain a separate chronological holdout and publish the actual host/time histogram.
10. Archive code commit, selected file SHA-256 values, label table, split manifest, exclusions, raw prediction rows and a reproducible run summary.

## 7. Admission gates

OpTC can enter the primary H1 evaluation only after all of the following are satisfied:

- rights and public-domain release conditions are recorded with the exact release provenance;
- the selected endpoint/network files are complete, pinned and independently checksummed;
- at least one red-team activity is mapped from ground truth to eCAR endpoint records and through `ecar-bro.bro-id` to BRO flow records with inspectable evidence;
- a matched benign interval is separately supported and reviewed; unknown is not recoded as benign;
- errata-specific quality flags and missingness are represented in the manifest and sensitivity analysis;
- leakage-safe host/time splits and all comparison algorithms are frozen before model/threshold tuning;
- a second reviewer can reproduce the ground-truth/event join from the stored manifest.

If the ground-truth PDF does not provide enough identifiers or timing to support this join, record that as a **negative feasibility result** and keep H1 as synthetic-only or use a different independently labelled source. Do not fabricate cross-source labels or join unrelated datasets.

## 8. Current conclusion

The release is structurally promising for Chain2Wire-SOC because it contains endpoint eCAR, network BRO and an explicit eCAR-BRO bridge. Its size, imperfect identity records and known errata make an unbounded download or naive join inappropriate. The present work has completed a metadata/errata screen only. **Ground-truth event mapping, file hashes, subset selection, dataset admission, model training and empirical evaluation remain uncompleted.**

## Source register

- [Official OpTC data release README](https://github.com/FiveDirections/OpTC-data/blob/master/README.md)
- [Official eCAR schema/semantics](https://github.com/FiveDirections/OpTC-data/blob/master/ecar.md)
- [Official OpTC errata](https://github.com/FiveDirections/OpTC-data/blob/master/errata.md)
- [Official red-team ground-truth PDF](https://github.com/FiveDirections/OpTC-data/blob/master/OpTCRedTeamGroundTruth.pdf)
