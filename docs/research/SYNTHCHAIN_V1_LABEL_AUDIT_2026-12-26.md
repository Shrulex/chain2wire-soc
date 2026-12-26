# SynthChain v1 label and provenance audit — 26 December 2026

## Decision

**Acquired and integrity-verified; NOT ADMITTED as a full seven-scenario supervised benchmark.**

The pinned publisher archive is available from [Zenodo record 18481572](https://zenodo.org/records/18481572). GitHub Actions run [#51966175690](https://github.com/Shrulex/chain2wire-soc/actions/runs/51966175690) successfully acquired the archive, verified the publisher MD5 and calculated the SHA-256. The archive itself was not committed to the repository, extracted to a working tree, or executed.

| Check | Result |
|---|---|
| Archive | `SynthChain.zip`, 48,701,282 bytes |
| Publisher MD5 | `9a5c32306d6ef596d4d08511ed79fcf8` — matched |
| SHA-256 | `da6e6acaf0ef41f03ed7f5312660474ada35774de6dc1fb9d5a6624989c5c9e2` |
| ZIP inventory | 1,918 entries; 1,641 files; 277 directories |
| Declared uncompressed size | 546,561,043 bytes |
| Member checks | Safe relative paths, duplicate names, encrypted members, expansion limits, suspicious compression ratios and per-member digests checked |
| Machine-readable audit | [Artifact #17919376241](https://github.com/Shrulex/chain2wire-soc/actions/runs/51966175690/artifacts/17919376241) |

## Annotation structure actually present

The inventory found three different kinds of annotation/analysis material. They must not be conflated.

1. `ana/scenario_ttps_full.csv`: 504 rows with `Scenario`, `Technique`, `Tactics` and `SourceFiles`. This is scenario-level ATT&CK technique mapping, not event-level benign/malicious ground truth.
2. `ana/total_scenarios.csv`: 43 rows with scenario, run mode, source set, expected/observed steps and reconstruction metrics. This is a derived source/mode evaluation table, not 43 independent execution groups and not a valid event-label table. It must not be used as the independent target for a Chain2Wire model.
3. `ana/case_evidence/*_step_events/*.csv`: publisher-provided event-to-step evidence. This is the only event-level labelled material identified in the archive inventory. It covers SC1, SC2 and SC4, not all seven scenarios.

The bounded streaming audit counted **82,094 event-step annotation rows** across those files:

| Scenario | Step | Rows | Source distribution |
|---|---|---:|---|
| SC1 | INSTALL | 4 | azure_process: 4 |
| SC1 | AUTH | 4 | azure_events: 4 |
| SC2 | INSTALL | 96 | azure_events: 89; syslog: 7 |
| SC2 | DOWNLOAD | 1 | azure_events: 1 |
| SC2 | EXFIL | 4 | syslog: 4 |
| SC2 | AUTH | 5,085 | azure_events: 2,216; syslog: 2,869 |
| SC4 | INSTALL | 21 | auth: 6; syslog: 15 |
| SC4 | DOWNLOAD | 3 | syslog: 3 |
| SC4 | OUTBOUND_CONN | 76,876 | Suricata: 74,257; Zeek: 2,619 |

All 82,094 rows in these files have non-empty `ts`, `step`, `source` and `source_file` fields. The exact timestamp ranges and per-file missingness are preserved in the machine-readable artifact. The largest concentration is SC4 OUTBOUND_CONN (76,876 rows), so row-level random splitting would create severe within-scenario dependence and would over-weight one scenario/step/source family.

### Coverage limitations

- Event-step exports were found for only 3 of the 7 scenario groups (SC1, SC2, SC4).
- The event-step files are positive step annotations. The archive audit did not find a corresponding independently adjudicated benign event table or a defensible negative-label definition for the remaining telemetry.
- The three case timelines are incomplete relative to the scenario-level expected chains. For example, SC1 timeline lists INSTALL only; SC2 lists INSTALL, DOWNLOAD and EXFIL; SC4 lists OUTBOUND_CONN, INSTALL and DOWNLOAD. This is not evidence that omitted steps did not occur.
- The `source_file` values point to publisher workstation paths. They are provenance references, not stable event IDs. Their resolution against the archived telemetry must be tested; a path match alone is not a causal edge.
- Process identifiers, network tuples and timestamps can support candidate joins, but they do not independently prove causal provenance. Chain2Wire must preserve the distinction between explicit process/parent/file identifiers and contextual time/endpoint similarity.
- No per-event label source, label lineage or reviewer blinding can be independently authenticated by this archive-only audit. The publisher's paper describes ground-truth construction from Mythic task exports and an LLM-assisted, manually verified payload-action pipeline; this is publisher methodology, not an independent Chain2Wire adjudication.

## Research consequence

A seven-group graph-versus-tabular supervised comparison is **not currently defensible** on v1. There are only three scenario groups with event-step evidence and no established negative cohort. In particular:

- Do not report false-positive rate, specificity or benign detection performance from this event-step subset.
- Do not split rows randomly or bootstrap 82,094 rows as independent samples.
- Do not treat the 43 rows in `total_scenarios.csv` as independent execution groups.
- Do not train on or evaluate against the publisher's derived reconstruction metrics as if they were ground truth.
- Do not claim the dataset proves enterprise SOC generalization.

A bounded, explicitly exploratory reconstruction/coverage analysis on SC1, SC2 and SC4 may still be useful after source-file resolution and annotation lineage checks. It must be reported as three scenario case studies, not as an independent generalization experiment. The primary R1 claim still requires a suitable independent labelled cohort with a defensible negative/unknown policy and group-level split.

## Safety and rights

The Zenodo record declares CC BY 4.0. That record-level declaration does not resolve every embedded package's original source licence or third-party rights. The archive includes package source trees, bytecode/cache entries, an embedded Git directory and macOS metadata. The paper's ethical discussion distinguishes sanitized telemetry/ground-truth artifacts from executable payload/orchestration materials. Chain2Wire did not execute any archive member, and must not publish or redistribute the raw archive or payload/source material until per-file rights and sanitization scope are reviewed.

## Related later release discovered

A separate related Zenodo record exists: [record 22133645, “An Empirical Study of Observability Limits in Advanced Software Supply Chain Attacks”](https://zenodo.org/records/22133645), published 27 August 2026 as version v3. It lists `SynthChain-CCS26-AE.zip` (37.5 MB) and CC BY 4.0. It is a separate record/archive and was **not** substituted for the pinned v1 archive or acquired in this audit. Before freezing R1's dataset choice, inspect this later release's exact version metadata, schema, annotation coverage, archive digest and relationship to v1. Do not assume it is byte-compatible or automatically a drop-in replacement.

## References

- Tan et al., [SynthChain: A Synthetic Benchmark and Forensic Analysis of Advanced and Stealthy Software Supply Chain Attacks](https://arxiv.org/abs/2603.16694), arXiv:2603.16694.
- [SynthChain v1 Zenodo record](https://zenodo.org/records/18481572), DOI 10.5281/zenodo.18481572.
- [Related v3 Zenodo record](https://zenodo.org/records/22133645), DOI 10.5281/zenodo.22133645.
