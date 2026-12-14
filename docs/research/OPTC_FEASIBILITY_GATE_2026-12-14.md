# OpTC feasibility gate for Chain2Wire-SOC

**Audit date:** 14 December 2026  
**Application baseline:** `445c648ba431e4f79d902e235640ab7c7c8282b9`  
**Decision:** corrected OpTC Version 1.0 is the preferred candidate; **not admitted for empirical detection claims**. The original DARPA release remains the upstream reference, not the preferred source for a new pilot.

## 1. Official release evidence

Primary source: [FiveDirections/OpTC-data](https://github.com/FiveDirections/OpTC-data), including the [release README](https://github.com/FiveDirections/OpTC-data/blob/master/README.md), [eCAR data notes](https://github.com/FiveDirections/OpTC-data/blob/master/ecar.md), and [errata](https://github.com/FiveDirections/OpTC-data/blob/master/errata.md).

The official README describes approximately 1 TB of JSON telemetry collected over a two-week experiment. The intended environment had 1,000 hosts, but the released data contains 500 hosts because of collection-space constraints. Benign records were generated before red-team activity, and benign activity continued during red-team execution. Consequently, an event that falls inside a red-team time window is not automatically malicious.

The repository says the release is public domain / Distribution A, but is supplied as-is without an accuracy warranty. The large telemetry archive is hosted separately from the metadata repository. This audit inspected the README, eCAR notes and errata, but did not download the archive or transcribe the separate ground-truth PDF. No OpTC file or derived label table is being committed here.

## 2. Data groups and candidate bridge

| Folder | Contents | Use and limits |
|---|---|---|
| `ecar` | Endpoint eCAR events | Host, process, object and action evidence; contains `short`, `evaluation` and `benign` sets. |
| `bro` | Network sensor records arranged by date | Network flow/session evidence; selected date/file inventory must be pinned. |
| `ecar-bro` | eCAR FLOW-START records annotated with `bro-id` | Candidate endpoint-to-network bridge; test its null rate, uniqueness and cardinality before trusting it. |

The release describes the `short` data as incomplete/missing; exclude it from the primary labeled pilot and use it only for a separately declared missing-data robustness test. Do not collapse `evaluation` and `benign` into a single label: benign activity continued during red-team execution.

The `ecar-bro.bro-id` relationship is the best candidate for an explicit cross-source join. It must be checked against the actual BRO field used by the selected release, including nulls, duplicates, one-to-many matches and unmatched IDs. Endpoint/IP/time proximity is only a weaker baseline; it is not ground truth.

## 3. Identity, timestamps and missing-value semantics

The eCAR notes describe fields such as event `id`, `hostname`, `objectID`, `object`, `action`, `actorID`, process/thread IDs, `principal` and a `properties` map. Timestamp handling needs a schema audit: notes describe `timestamp_ms`, while the example uses `timestamp`. Preserve original values, infer units only from verified records, and record normalization decisions.

The release notes identify missing process identifiers such as PID/TID/PPID `-1`, PID `0`, and all-zero process UUIDs. These are missing-value sentinels, never reusable process identities. Keep the source value and normalize the semantic value to null with a reason code.

## 4. Official errata that affect correlation

The release errata document four defects that must be explicit quality flags:

1. **Duplicate process objects:** records from multiple sources are not fully de-duplicated and a single correlated process object may be used. Count deduplicated identities, retain source provenance, and do not treat duplicates as independent evidence.
2. **Missing module-load hashes:** hashes may be present on process-execution records but absent on module-load records. Mark the join as unavailable; do not infer unrelatedness or benignity.
3. **FLOW-OPEN acuity value:** `acuity_level=0` appears where the stated valid range is 1–5. Treat it as invalid/unknown.
4. **Inconsistent path formats:** a file path may use drive-letter syntax or a device path such as `/device/HardDisk0/`. Preserve raw paths and normalize reversibly; never join on normalized path alone without other identity support.

Report the prevalence of each issue by split and include sensitivity checks so the defects do not silently inflate graph edges or labels.

## 5. Ground-truth admission remains open

The repository lists `OpTCRedTeamGroundTruth.pdf`, but this metadata pass did not transcribe its attack timeline or map activities to concrete telemetry. OpTC is therefore **not label-admitted** for incident-level detection.

Before a model or detection metric is reported, create a ground-truth table for each selected activity with: exact PDF page/table reference; activity description; start/end time and unit/timezone; host/account/process identifiers when provided; eCAR event IDs; BRO IDs; the `ecar-bro` bridge path; ambiguous/missing/out-of-window events; and the rule that marks positive, benign-background or unknown.

Do not label every event in an evaluation-period file as malicious, and do not label every event omitted from the PDF as benign. Unknown must remain unknown.

## 6. Bounded pilot plan

Do not stage the approximately 1 TB release on the laptop. A pilot is permitted only after a small, complete subset is identified and can be processed on available ephemeral/free infrastructure without a paid service.

1. Select complete `evaluation` and `benign` files covering one documented red-team activity and matched background; exclude `short` from the primary study.
2. Record the OpTC repository commit, file names/IDs, sizes, SHA-256, retrieval date and original release location.
3. Transcribe the ground-truth activity first and freeze mapping/unknown-label rules before model inspection.
4. Profile timestamp keys/units, host coverage, process sentinels, duplicate process objects, path formats, missing module hashes, and `bro-id` null/duplicate/cardinality.
5. Confirm the `ecar-bro.bro-id` join against the BRO records selected. Preserve raw fields and source hashes in a versioned normalized table.
6. Compare exact bridge/provenance joins against endpoint/process tuple plus bounded time and naive time/IP joins. Weaker joins are baselines only.
7. Report edge precision/recall, false-link rate, orphan/coverage rate, attack-step path coverage, benign false-link rate, ID missingness, clock-skew sensitivity and duplicate-induced inflation.
8. Split by host and campaign/time block. Keep the same red-team activity, duplicated process lineage and derivative records out of both train and test. Retain a chronological holdout.
9. Archive label rows, split manifest, input hashes, code/config SHA, exclusions and raw held-out predictions.

## 7. Admission decision checklist

H1 evaluation can start only when all conditions hold:
- exact release and rights provenance are recorded;
- selected endpoint/network files are complete and checksummed;
- at least one red-team action is reproducibly linked from the ground-truth PDF to eCAR and via `bro-id` to BRO;
- a matched benign interval is independently supported and reviewed;
- errata/missingness flags appear in the data manifest and sensitivity analysis;
- group/time splits and comparison algorithms are frozen before tuning;
- a second reviewer can reproduce the event-to-ground-truth mapping.

If the ground-truth PDF does not give enough identifiers/timing, record a negative feasibility result. Do not manufacture a join or substitute unrelated package, traffic and contract corpora for a cross-layer benchmark.

## 8. Current conclusion

OpTC has the right broad modalities and an explicit endpoint/network bridge, which makes it a strong candidate for testing provenance correlation. Its scale, incomplete subsets, sentinel identifiers and documented errata create substantial audit work. The present work is a metadata/errata screen only: no telemetry archive, ground-truth transcription, dataset admission, model training or OpTC metric is claimed.

## Sources

- [Official OpTC release README](https://github.com/FiveDirections/OpTC-data/blob/master/README.md)
- [Official eCAR notes](https://github.com/FiveDirections/OpTC-data/blob/master/ecar.md)
- [Official errata](https://github.com/FiveDirections/OpTC-data/blob/master/errata.md)
- [Official red-team ground-truth PDF](https://github.com/FiveDirections/OpTC-data/blob/master/OpTCRedTeamGroundTruth.pdf)


## 9. Local bounded profiler

The repository now includes a standard-library-only profiler for a user-supplied bounded subset:

```bash
python -m eval.optc_profiler \
  --ecar path/to/eCAR-events.jsonl.gz \
  --ecar-bro path/to/eCAR-BRO-flow-start.jsonl.gz \
  --bro path/to/BRO-flows.jsonl.gz \
  --max-records-per-file 100000 \
  --max-file-bytes 536870912 \
  --output artifacts/optc-profile.json
```

Repeat `--ecar`, `--ecar-bro` or `--bro` once per file. The profiler records raw-file SHA-256, byte size, field/timestamp distributions, duplicate event IDs and process-object identifiers, process-ID sentinels, missing module hashes, invalid/missing FLOW-OPEN acuity, path styles and exact-string overlap across candidate BRO identifier fields (`uid`, `id`, `flowid`, `broid`). Its default maximum is 250,000 records per file, 512 MiB per input file and 1 MiB per record line; set smaller limits for a smaller pilot.

**Input format:** one JSON object per line (JSONL/NDJSON); gzip is inferred from a `.gz` suffix. JSON arrays and pretty-printed multi-line JSON are rejected explicitly. If the selected release files use another container format, export a bounded JSONL subset while preserving the original input archive hash and conversion provenance.

The output calls identifier overlap a *candidate* only and sets `semantic_join_validated=false`; it does not map attack labels, validate the meaning of `uid`/other fields, decide a positive/negative label, or admit the dataset. Inspect the official schema and ground-truth PDF manually before accepting any join. The synthetic unit tests cover the profiler logic and known errata signals; they are not OpTC dataset measurements.



## 10. Script and report safety boundaries

The profiler is a structural audit aid. It is not an OpTC-specific parser validated on the released telemetry, because no archive file has yet been retrieved. Validate its JSONL assumptions on one small authorised file before profiling a broader subset. Preserve the original archive file hashes alongside any converted JSONL output; a converted file's hash does not replace the source archive hash. The current tool reports key overlap only and intentionally never treats `uid`, `id` or other candidate fields as semantically verified joins.


## 11. Corrected OpTC Version 1.0 — preferred but not admitted

The [corrected OpTC dataset](https://doi.org/10.57745/UXCWOC), released by INRIA/DGA/AMIAD on 28 January 2026, is now the preferred candidate over the original Five Directions archive. The authors report correcting identifier mismatches and providing host- and network-level labels. The associated ACSAC Workshops 2025 paper is [DOI 10.1109/ACSACW69556.2025.00064](https://doi.org/10.1109/ACSACW69556.2025.00064); the [project page](https://correctedoptc.inria.fr/) links the dataset and correction scripts.

The new release is only **partially corrected**, not guaranteed error-free. The authors' presentation reports three correction passes, with erroneous events decreasing from 4.22% to 1.60%; 28.24% of processes still had errors after the third pass. Its network labels are derived from C2/compromised-client context, Zeek filtering and manual review, while host labels use malware-agent PIDs and process-tree propagation. Some network-only clients are labelled by similar C2 behaviour despite missing eCAR; this is a documented uncertainty, not a cross-layer join. The presentation explicitly lists future work to merge label sources and distinguish malicious, related-to-malicious and benign events. Keep all source-native label provenance and unknowns; do not treat these labels as independently adjudicated ground truth.

The Data Gouv deposit is Version 1.0 (28 January 2026), with ten daily TAR archives plus a small README. The smallest listed TAR is 12.5 GB; other listed days include 63.1 GB, 64.9 GB, 87.2 GB and 104.3 GB. Its rights field is **Custom Dataset Terms**. No data has been downloaded and no terms have been accepted. See [the detailed corrected-release gate](CORRECTED_OPTC_DATASET_GATE_2026-12-14.md).

The current profiler accepts extracted bounded JSONL/NDJSON, not TAR archives. No corrected-release file has been profiled. The new release changes the preferred research target, but not the admission state: no OpTC labels, model metrics or H1 result are claimed.