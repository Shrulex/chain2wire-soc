# SynthChain public v4 / latest publisher release audit — 26 December 2026

## Decision

**Latest publisher archive and appendix integrity verified; dataset remains NOT_ADMITTED pending label and provenance audit.**

The latest-version link from Zenodo record 22133645 resolves to record 23884315, DOI [10.5281/zenodo.23884315](https://doi.org/10.5281/zenodo.23884315), published 2 November 2026, under concept DOI 10.5281/zenodo.18481571. The two-page Artifact Appendix identifies the included archive as the public SynthChain v4 artifact and points to the v4 record 22133892. The latest record contains the same archive checksum as the v3 record plus the appendix PDF.

## Publisher checksums

| File | Bytes | Publisher MD5 | SHA-256 |
|---|---:|---|---|
| `SynthChain-CCS26-AE.zip` | 37,510,303 | `7a88fc85a1996327776d67aca8a46679` (matched) | `b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893` |
| `Artifact Appendix.pdf` | 429,660 | `c6b045aab571c815c7dd63fe8fb0b2f6` (matched) | `c902ee217740b22fe269880f4a82540b52da8e3a4383777905eadcaa85daf526` |

The ZIP inventory contains 200 entries and 457,970,837 uncompressed bytes. The PDF contains two pages. The raw archive was not extracted to a working tree or executed. Only a bounded machine-readable audit manifest was uploaded: [artifact #17919197527](https://github.com/Shrulex/chain2wire-soc/actions/runs/51967225678/artifacts/17919197527).

## Publisher-described scope

The appendix and the archive's `artifact/DATA.md` describe:
- Seven supply-chain attack scenarios (SC1–SC7).
- 593,729 normalized runtime telemetry records.
- Eleven telemetry source types.
- 2,919 unique records with manually verified IOC labels across 22 log files.

The publisher's per-scenario table reports: SC1 23,534 records / 656 IOC-labelled; SC2 53,978 / 78; SC3 88,674 / 289; SC4 188,270 / 51; SC5 7,453 / 833; SC6 9,774 / 377; SC7 222,046 / 635. The seven IOC-labelled counts sum to 2,919. The corrected JSON audit independently verified metadata `total_unique_ioc_records=2919`, `total_scenarios=7`, `total_files=22`, `total_files_with_iocs=22` and `total_files_without_iocs=0`. It counted 3,223 raw IOC line references that deduplicate to 2,919 unique file-line records (deduplication is within each file; cross-file deduplication is not applied). Per-scenario unique file-line counts match the DATA.md table: SC1 656, SC2 78, SC3 289, SC4 51, SC5 833, SC6 377, SC7 635. These are positive IOC matches, not a complete attack/benign label for every telemetry row. The line-number contract is one-indexed; CSV line 1 is the header and NDJSON line 1 is the first record.
- Sanitized host, system and network telemetry; IOC ground truth; analysis code; precomputed analysis data; and artifact reproduction scripts.

The appendix explicitly frames the benchmark around single-source observability limits, complementary telemetry fusion, chain-reconstruction failures and sampling sensitivity. It is **not a conventional classifier-training benchmark**. The paper's claims and expected values should be treated as publisher claims to reproduce, not as Chain2Wire's independent results.

The archive includes:
- `iocs/ioc_ground_truth.json`
- `ana/case_evidence/` scenario evidence and event-step exports
- `artifact/CLAIMS.md`, `DATA.md`, `SECURITY.md` and `README.md`
- `ana/labeling/`, `ana/recons/` and analysis scripts including benign false-positive evaluation
- `sanidata/` telemetry for the seven scenarios.

The record declares CC BY 4.0; the archive includes its own `LICENSE` and usage/security documentation. Those files must be reviewed before redistributing derived data or code. The appendix says executable malicious payloads and end-to-end attack orchestration are not part of the public release, but still recommends isolated analysis and review of the shipped security/data guidance. Chain2Wire has not executed any archive member.

## Label and provenance audit

The first bounded pass verified the archive and extracted the appendix but did not summarize v4's annotation files because the script expected the v1 root prefix `SynthChain/` while v4 uses `SynthChain-CCS26-AE/`. That first pass's zero case-evidence summary is invalid and must not be interpreted as absence of labels.

A corrected pass matched the v4 archive root and found 15 case-evidence files. The publisher event-step exports cover only SC1, SC2 and SC4:

| Scenario | Step rows | Step coverage |
|---|---:|---|
| SC1 | 8 | INSTALL 4; AUTH 4 |
| SC2 | 5,186 | INSTALL 96; DOWNLOAD 1; EXFIL 4; AUTH 5,085 |
| SC4 | 76,900 | INSTALL 21; DOWNLOAD 3; OUTBOUND_CONN 76,876 (74,257 Suricata; 2,619 Zeek) |

All rows in these exports have non-empty timestamp, step, source and source-file fields. A follow-up audit of the actual `source_file` values found publisher-workstation absolute paths (for example `/Users/.../sanidata/sc4/eve.json`), not portable record IDs or source-line numbers. A deterministic suffix-resolution audit mapped all 82,094 step-event rows to exactly one archive member path (82,094 mapped; zero ambiguous; zero missing). SC4 OUTBOUND_CONN step evidence references eve.json (74,257 rows), zeek_dns.csv (1,798), zeek_files.csv (424), and zeek_http.csv (397). SC2/SC1 likewise reference Azure/syslog files. Thus file-level source lineage is complete, but the step-event CSVs contain no source-line identifier and direct step-row-to-raw-line/IOC-line mapping remains unproven. See [source-file lineage audit artifact #17923547430](https://github.com/Shrulex/chain2wire-soc/actions/runs/51978329996/artifacts/17923547430). This event-step subset is distinct from the 2,919 unique IOC-positive records across all seven scenarios.

### Publisher code audit findings

- `ana/candidate_reduction/README.md` explicitly calls the 74-to-21 reduction a **candidate-volume analysis, not detector accuracy**.
- `ana/analysis/candidate_reduction.py` labels a candidate `attack` if its timestamp falls inside a scenario attack interval and `benign` otherwise. These are scenario-time proxy labels, not independently adjudicated benign events.
- Its “chain context” uses a 15-minute downstream window and best-effort join reasons: process GUID, flow UID, PID+process, host, user and finally `time_only`. Host/user/time-only matches are contextual and must not be represented as causal provenance.
- `ana/analysis/benign_fp_eval.py` can calculate FPs on an input DataFrame whose caller asserts is “pure benign”; it does not supply or authenticate that benign cohort.
- The publisher event graph adds previous-event time edges, same-process/user edges, flow-ID edges and IP-pair edges. The chain builder also permits weak temporal bridges. This is a useful multi-source telemetry correlation baseline, but it is not equivalent to explicit PR/build/container provenance.
- The publisher's missing-anchor audit includes 14 human-reviewed decisions (10 rule misses and 4 semantic ambiguities). The public archive does not establish reviewer identity or independence.

The corrected script now summarizes the IOC JSON per scenario, counts unique file-line records after within-file deduplication, streams candidate-window counts, and captures the publisher's label/reconstruction and reproduction source for review without executing it. Regression tests cover Zenodo file-metadata response shapes, IOC redaction and per-scenario deduplication. The enhanced exact-head acquisition artifact is being generated.


## R1 claim boundary

The dataset may support a bounded cross-source observability and chain-reconstruction study, but not automatically an attack classifier. Before the R1 graph-versus-tabular ablation:
1. Verify IOC records, scenario/source attribution, file references and how IOC matches become event labels.
2. Inspect `ana/labeling/rules.py` and `tagger.py`; separate direct IOC matches from inferred or contextual matches.
3. Inspect `ana/analysis/benign_fp_eval.py` and the publisher's documented benign set. Do not call unmatched events benign without independent support.
4. Resolve event identifiers and exact source-file joins. Treat timestamps/endpoints as contextual unless the relation is explicit.
5. Freeze scenario-group splits and use identical evidence/features for graph and tabular arms.
6. Report per-scenario reconstruction/step coverage and uncertainty at the scenario level. Seven scenarios are too few for broad enterprise generalization.
7. Preserve unknown/ambiguous labels and do not use publisher-derived `total_scenarios.csv` or `paper_claims.json` as independent ground truth.

Until those checks pass, **R1 remains partial and no Chain2Wire graph-versus-tabular effectiveness claim is made**.