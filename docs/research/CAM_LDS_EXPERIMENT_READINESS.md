# CAM-LDS v2 acquisition and experiment-readiness gate

**Status:** acquisition preflight passed on 23 December 2026 (GitHub Actions run [#51163191480](https://github.com/Shrulex/chain2wire-soc/actions/runs/51163191480)). Bounded sample profiling and AttackMate normalization are the next active gates. This is a controlled attack-testbed dataset, not naturally collected enterprise telemetry.

## Pinned source

- Zenodo record: https://zenodo.org/records/18861762
- DOI: https://doi.org/10.5281/zenodo.18861762
- Release: version v2, published 4 March 2026
- Licence declared by the record: Creative Commons Attribution 4.0 International (CC BY 4.0). Preserve attribution and the licence notice in derived reports.
- Selected independent run archives:
  - `scenario_2_rootkit.zip`, publisher-listed MD5 `322b249ab429a1718e97f0086a321645`
  - `scenario_3_ssh_apt.zip`, publisher-listed MD5 `0837edd952382f1d917d5491775cd0af`
- Source paper: M. Landauer, W. Hotwagner, T. Boenke, F. Skopik and M. Wurzenberger, “CAM-LDS: Cyber Attack Manifestations for Automatic Interpretation of System Logs and Security Alerts,” *International Journal of Information Security*, 25(5), 2026. https://doi.org/10.1007/s10207-026-01318-x

The publisher describes seven attack scenarios and multiple host, network, Wazuh and Suricata sources, with `attacker/logs/attackmate.json` providing attack execution/technique context. It explicitly states that normal/benign user behaviour was not simulated. This dataset therefore supports controlled attack-manifestation, technique-context and parser/correlation studies; it does not support estimating benign false-positive rate, specificity or normal enterprise behaviour.

## Verified acquisition result

The successful preflight artifact `cam-lds-v2-acquisition-preflight` contains metadata-only evidence for both pinned archives:

| Scenario archive | ZIP members | Candidate log files | AttackMate JSONL records | Archive SHA-256 |
|---|---:|---:|---:|---|
| `scenario_2_rootkit.zip` | 9,024 | 114 | 43 | `1ba8950cdbc7912e0c10094792e3e5affc90f55cf56d2ad4786883c58a190936` |
| `scenario_3_ssh_apt.zip` | 12,545 | 136 | 55 | `7fbb7379964987c0894ce95d2fa6e5fc635b57b68cf4e687c047aaa489a7e482` |

Both publisher-listed MD5 values matched, and the archive CRC/member-safety checks passed. The workflow retained only metadata evidence and removed the raw ZIPs from the runner. AttackMate records are JSONL, not a single JSON document. The observed fields are `start-datetime`, `type`, `cmd`, and `parameters`; see [AttackMate ground-truth semantics](CAM_LDS_ATTACKMATE_SCHEMA.md).

## Acquisition preflight implementation

- Tool: `python -m eval.cam_lds`
- Unit tests: `python tests/test_cam_lds.py -v`
- Workflow: [CAM-LDS v2 acquisition preflight](../../.github/workflows/cam-lds-acquisition-preflight.yml)
- The workflow downloads only the two pinned scenario archives, verifies publisher-listed MD5 and computes SHA-256, inventories ZIP contents without extracting files, checks CRC, rejects traversal/symlinks/duplicate paths/encrypted entries/oversized members and suspicious compression ratios, verifies one parseable attackmate file per run, and emits metadata-only evidence.
- The raw archives are removed from the runner after the metadata artifact is produced. The archive contents are not committed or retained as workflow artifacts.
- The tool records archive hashes, run-group identity, file extensions, log candidate counts, scenario/technique identifiers in paths and attackmate metadata hash/shape. It does not claim that every log line is correctly mapped to a technique.

## Required next experiment steps

1. Confirm the acquisition workflow passes and inspect the metadata-only artifact.
2. Review the actual `attackmate.json` schema and representative log formats from the downloaded archive in an ephemeral runner. Record parser coverage and unsupported formats.
3. Implement bounded streaming parsers for selected JSON/JSONL, CSV/TSV, XML and plain-text logs, preserving raw source references, host, scenario-run group, timestamps, and original record identity.
4. Parse attackmate execution intervals into a versioned technique/step label table. Treat overlapping, delayed, ambiguous and unpaired events as unknown; never assign benign labels by absence.
5. Deduplicate manifestations by source archive/run and immutable record identity. Do not count duplicated step/sequence/technique manifestations as independent samples.
6. Build scenario/run-disjoint splits. Do not randomly split event rows from the same run across train/validation/test.
7. Evaluate attack-step/technique context mapping, coverage, manually audited association precision, top-k ranking where justified, abstention and unknown rates. Report independent run-group support and group-bootstrap uncertainty.
8. Keep this experiment separate from binary benign/malicious IDS evaluation. A separate independently reviewed benign dataset is required before FPR, specificity or benign detection-rate claims.
9. Record exact source archive SHA-256, manifest hash, code commit, parser version, split manifest, feature version, model hash, seed, environment, prediction hash, metrics and limitations.

## Acceptance boundary

The acquisition preflight passing means the pinned public archives are downloadable, their publisher-listed MD5 values match, their ZIP structure passes safety/CRC checks and the expected ground-truth metadata file is present. It does not mean the dataset has been fully parsed, labels independently validated, a model trained, or detection performance established.

CAM-LDS is public synthetic attack-testbed data. The term “real-data experiment” in the project must be qualified as a real public dataset experiment, not live production telemetry or independently collected enterprise traffic.
