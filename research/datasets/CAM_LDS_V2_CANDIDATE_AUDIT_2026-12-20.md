# CAM-LDS v2 — candidate audit and Chain2Wire experiment fit

**Audit date:** 20 December 2026  
**Status:** strong candidate for a bounded attack-manifestation / alert-interpretation evaluation; not yet admitted for model training or detection-performance claims.

## Source and acquisition metadata

- Dataset: Cyber Attack Manifestations – Log Data Set (CAM-LDS), Zenodo record 18861762, version v2, published 4 March 2026.
- DOI: https://doi.org/10.5281/zenodo.18861762
- Publisher record: https://zenodo.org/records/18861762
- Creators: Max Landauer, Wolfgang Hotwagner, Thorina Boenke, Florian Skopik and Markus Wurzenberger (AIT).
- Record licence: Creative Commons Attribution 4.0 International (CC BY 4.0).
- Latest record lists 7.4 GB total data. A particularly practical artifact is `manifestations_filtered.zip` (213.8 MB); `manifestations_raw.zip` is 535.9 MB. Individual scenario archives range roughly 160–447 MB. Zenodo lists MD5 values; Chain2Wire must compute SHA-256 after acquisition. The raw archive and selected scenario archive are not the same data product as the filtered manifestations archive.
- No archive has been downloaded into Chain2Wire storage in this audit. No SHA-256, local file inventory, extracted row count or import result is claimed.

## Why it is a stronger immediate candidate than AIT-LDS v2.1

CAM-LDS provides seven scripted attack scenarios covering 81 MITRE ATT&CK techniques across 13 tactics and 18 host/network data sources. It contains system logs, Wazuh and Suricata alerts, netflows, configuration context and attacker execution logs. This aligns more directly with Chain2Wire's multi-source normalization, alert correlation, provenance graph and analyst-triage goals than a narrow single-source benchmark.

The filtered manifestations archive is small enough for an initial bounded acquisition on a hosted ephemeral runner or a local machine with sufficient free disk. It groups extracted logs by steps, sequences and techniques. It should be treated as an interpretation/manifestation dataset, not a conventional benign-vs-malicious IDS benchmark.

## Critical label and sampling caveats

- The publisher explicitly says no normal/benign user-behaviour simulation was active during collection. Logs during attack intervals can include idle system activity; filtered manifestations attempt to retain direct attack consequences. Therefore this dataset cannot supply a representative benign population or estimate false-positive rate.
- Scenario archives include `attacker/logs/attackmate.json` with time-based attack execution / technique ground truth. Labels are tied to attack steps and time intervals; delayed or overlapping events can be misattributed. The paper explicitly acknowledges residual noise and filtering trade-offs.
- The filtered manifestations archive is a derived selection, not an independent label oracle. Keep raw, filtered, and scenario-run lineages separate. Do not count duplicated manifestations across steps/sequences/techniques as independent samples.
- The paper's LLM case study reports top-ranked technique performance, but its evaluation is illustrative and has limitations (including random event sampling and permissive top-k matching). Do not reuse its score as a Chain2Wire baseline.
- Linux-only collection limits generalization to Windows and other platforms.
- CAM-LDS contains no source/build provenance corresponding to a real software PR/build/container chain. It cannot by itself validate the full Chain2Wire cross-layer provenance hypothesis.

## Recommended bounded experiment

1. Acquire `manifestations_filtered.zip` first for adapter and technique-label mapping smoke tests; compute SHA-256 and preserve the Zenodo record metadata and licence.
2. Acquire at least two distinct scenario archives (rather than splitting one scenario's rows) if resources permit. Select scenario IDs and variants before examining model outcomes.
3. Parse attacker execution records and map logs/alerts to technique-step identifiers. Preserve the original label and timestamp evidence; represent ambiguous, overlapping and unpaired records as unknown, not negative.
4. Build an event-to-step/technique mapping with source format, host, event timestamp, source archive hash, member path, and original record/line reference. Keep the raw source event immutable.
5. Split by whole scenario/variant run (and host lineage where relevant); never random-split events or manifestations. Deduplicate by source event identity before computing sample counts.
6. Evaluate technique ranking / alert-context correlation and deterministic evidence-link quality. Report coverage, mapping precision from a manually reviewed sample, top-k technique metrics only where label semantics support them, and abstention/unknown rates.
7. Do not report FPR, specificity, balanced accuracy, benign detection rate, or production IDS accuracy from CAM-LDS alone. Use a separate independently sourced benign corpus and explicitly state that it is not paired ground truth.

## Rights and citation

The Zenodo v2 record declares CC BY 4.0. Preserve attribution and licence notice for any redistributed or adapted data. Confirm that the specific archive and its embedded third-party artifacts are within the stated rights before redistributing them; this audit is not a legal opinion.

Required paper citation:
M. Landauer, W. Hotwagner, T. Boenke, F. Skopik and M. Wurzenberger, “CAM-LDS: Cyber Attack Manifestations for Automatic Interpretation of System Logs and Security Alerts,” *International Journal of Information Security*, 25(5), 2026. https://doi.org/10.1007/s10207-026-01318-x

Primary sources:
- Zenodo dataset record: https://zenodo.org/records/18861762
- Paper and limitations: https://link.springer.com/article/10.1007/s10207-026-01318-x
- Author preprint: https://arxiv.org/abs/2603.04186

## Decision

Prioritize CAM-LDS filtered manifestations as the first bounded acquisition and parser/technique-mapping experiment. Keep it in the controlled synthetic attack-manifestation track. It improves attack diversity and analyst-context testing but does not resolve the project's missing independently audited benign telemetry, source/build/runtime provenance labels, or production detection-performance benchmark.
