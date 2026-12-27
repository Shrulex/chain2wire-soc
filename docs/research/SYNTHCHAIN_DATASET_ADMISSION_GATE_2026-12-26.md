# SynthChain dataset admission audit — 26 December 2026

**Decision:** candidate for a bounded, controlled R1 cross-source correlation study; **not admitted yet**. It does not close R1, supply enterprise telemetry, establish independent reviewer adjudication, or close R2.

## Why this candidate matters

SynthChain is unusually close to the project question: it is a software-supply-chain-specific, multi-stage benchmark with synchronized host, service, network and container telemetry plus chain-level annotations. The paper describes seven scenarios across PyPI, npm and native C/C++ supply chains, around 0.59 million raw events, 11 telemetry types, ATT&CK annotations and 2,919 manually verified IOC annotations across 22 log files. The reported ground-truth construction combines Mythic tasking records with payload-originated actions extracted through an LLM-assisted process and manually verified.

Primary references:

- Dataset v1: https://doi.org/10.5281/zenodo.18481572
- Dataset paper/preprint: https://arxiv.org/abs/2603.16694
- Later artifact/evaluation release: https://doi.org/10.5281/zenodo.22133645

## Exact version and rights boundary

The Zenodo v1 landing page identifies:

- Version: v1, published 4 February 2026.
- Archive: `SynthChain.zip`, 48.7 MB.
- Publisher checksum: MD5 `9a5c32306d6ef596d4d08511ed79fcf8`.
- Record-level licence: Creative Commons Attribution 4.0 International (CC BY 4.0).

The newer CCS evaluation artifact (Zenodo record 22133645, v3) is a distinct record and archive (`SynthChain-CCS26-AE.zip`, 37.5 MB, publisher MD5 `7a88fc85a1996327776d67aca8a46679`). Its exact file-level licence and contents were not verified in this audit. Do not silently substitute v3 for v1 or infer v3 rights from the v1 record.

**Acquisition state:** the archive bytes were not acquired or inspected in this audit. The published MD5 is not a SHA-256. No archive SHA-256, member inventory, schema inventory, parser output, or label-file hash is claimed. The dataset is therefore recorded as a candidate only.

## Label and independence assessment

Strengths:
- The publication describes chain-level ground truth rather than only package-level labels.
- Ground truth uses adversary tasking records and payload-originated actions, with manual verification described by the authors.
- The dataset includes synchronized multi-source telemetry and background/normal behaviour in the controlled scenarios.
- The benchmark is explicitly about software-supply-chain attack chains, not an unrelated generic flow-only task.

Limitations that must remain visible:
- The seven scenarios are controlled/synthetic testbed scenarios, not independently observed enterprise incidents.
- The tasking-derived labels are ATT&CK-mapped by construction; payload-originated labels include an LLM-assisted extraction step followed by manual verification. The precise reviewer count, blinding, disagreement process and per-record adjudication metadata must be checked in the archive/paper artifacts before treating labels as independently adjudicated.
- Seven scenario groups are a small effective sample. Event-level random splits or treating millions of events as independent observations would be invalid.
- The paper's source-alignment and observability results are the authors' published results, not Chain2Wire results. They must not be copied as our measured improvement.
- The described host/process/network/container telemetry is relevant to cross-source provenance, but this does not automatically provide repository PR, CI build, signed artifact or deployment provenance. A direct PR/build/container provenance claim requires evidence for those layers or must be scoped down.
- Presence of background activity does not automatically establish an independently labelled benign population suitable for enterprise FPR/specificity estimates.

## Proposed bounded R1 experiment after acquisition

The only permitted initial claim is a controlled benchmark result on the exact admitted SynthChain release.

1. Acquire the pinned archive from its DOI landing page; preserve attribution and licence text.
2. Verify the publisher MD5, compute SHA-256, inventory every archive member without extracting untrusted paths, and produce a manifest of member sizes and hashes.
3. Inspect the data dictionary, telemetry source definitions, scenario IDs, event IDs, timestamps, IOC annotations, label provenance and any explicit benign/unknown semantics. Unknown and unlabelled records remain unknown.
4. Establish scenario-level group boundaries and a predeclared split. Do not split events from the same scenario across train/validation/test. With only seven scenarios, report the exact group allocation and treat uncertainty estimates as fragile; do not use event-level bootstrap.
5. Build two explicitly separate representations from the same admitted records:
   - **Tabular baseline:** same observable per-event features, no explicit cross-source provenance edges.
   - **Provenance graph:** typed nodes/edges and only source identifiers/joins supported by the dataset's own lineage and timestamps.
6. Compare identical held-out scenario groups and labels. Include isolated-source, simple score-OR, tabular-fusion and explicit-graph arms. Do not add labels from Chain2Wire's own correlator to the dataset ground truth.
7. Report per-scenario detection/chain reconstruction, precision/recall/F1 where the label unit supports them, coverage, false links, abstention, unknown rate and source availability. Report benign FPR only if the dataset's explicit label semantics and sampled background support it.
8. Freeze source hashes, preprocessing version, split manifest, feature schema, model/checkpoint hashes, seeds and full prediction rows before test scoring.

## R2 boundary

SynthChain may be useful as an external attack-chain reference for correlation, but it is **not automatically an R2 verifier corpus**. The current R2 task requires distinct execution groups suitable for the actual deterministic verifier and labels that are independent of its Foundry/strace/sinkhole evidence. The dataset must first be inspected to determine whether the underlying source cases can be executed through that verifier without task mismatch. Manual IOC verification in a separate dataset does not by itself satisfy the R2 reviewer protocol. Do not relabel its records as Foundry/strace ground truth.

## Admission checklist

- [ ] Acquire exact v1 archive; preserve publisher metadata and CC BY 4.0 attribution.
- [ ] Verify publisher MD5 and calculate archive SHA-256.
- [ ] Produce bounded archive/member inventory and member SHA-256 manifest.
- [ ] Review source files, schemas, licence notices and redistribution restrictions.
- [ ] Map event/IOC/chain label provenance and reviewer process from the actual artifacts.
- [ ] Confirm explicit benign/unknown semantics; otherwise no FPR claim.
- [ ] Freeze scenario-group split and leakage policy.
- [ ] Implement a dataset-specific adapter and tests; no synthetic data substituted for source records.
- [ ] Run provenance-graph versus tabular ablation on the same held-out groups.
- [ ] Publish adverse and null results as well as improvements.

**Current verdict:** promising candidate, not yet acquired, not admitted, no new R1 metric. R1 remains partial; R2 remains open.


## Superseding acquisition and audit update — 27 December 2026

The acquisition-state paragraph and checklist above are historical as-of-26-December statements and are superseded for the latest public release by the subsequent v4 audit. The latest-version link from Zenodo record 22133645 was resolved to record 23884315 / DOI 10.5281/zenodo.23884315. The exact `SynthChain-CCS26-AE.zip` bytes were acquired, publisher MD5 matched, SHA-256 pinned to `b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893`, and a 200-entry bounded inventory plus two-page appendix audit was recorded in [SYNTHCHAIN_V4_ARCHIVE_AUDIT_2026-12-26.md](SYNTHCHAIN_V4_ARCHIVE_AUDIT_2026-12-26.md). PR #317 subsequently added byte-level verification of IOC line references. PR #323 freezes the seven-scenario allocation in [SYNTHCHAIN_V4_SCENARIO_SPLIT_MANIFEST.json](SYNTHCHAIN_V4_SCENARIO_SPLIT_MANIFEST.json).

This resolves **acquisition and integrity only**. It does not admit the dataset or complete R1. The 78 Parquet offsets, four blank-line references, 685 literal nonmatches, absent raw-line IDs in the 82,094 step-event rows, unclear benign semantics, unverified v4 file-level licence scope and missing paired graph-versus-tabular experiment remain blockers. Unknown records remain unknown; no FPR/specificity or detection-lift claim is permitted. The v1 record's CC BY 4.0 statement must not be assumed to cover the distinct v4 artifact without file-level rights review.
