# CAM-LDS v2 acquisition and experiment-readiness gate

**Status:** acquisition, bounded profiling, AttackMate normalization and same-host temporal-candidate generation passed on 23 December 2026. This is a controlled attack-testbed dataset, not naturally collected enterprise telemetry. The current result is a parser/association pilot, not a validated detection benchmark.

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

## Verified profiling and temporal-candidate result

- Acquisition preflight: [run #51280154751](https://github.com/Shrulex/chain2wire-soc/actions/runs/51280154751); pinned MD5, SHA-256, ZIP CRC and archive-safety checks passed.
- Bounded sample profile: [run #51282771619](https://github.com/Shrulex/chain2wire-soc/actions/runs/51282771619); 48 bounded samples per archive were inspected. The source includes Linux authentication/audit/kernel logs, Suricata EVE JSON, Wazuh alerts and AttackMate JSONL.
- AttackMate normalization and temporal candidates: [run #51282771489](https://github.com/Shrulex/chain2wire-soc/actions/runs/51282771489); 43/43 and 55/55 command-start records normalized with zero invalid records.
- Scenario 2: 78,930 host events; 5/43 AttackMate records had candidate links, 15 links total, all ambiguous; 0 unique.
- Scenario 3: 180,249 host events; 2/55 AttackMate records had candidate links, 4 links total, all ambiguous; 0 unique.
- Candidate links are restricted to the attacker path group. The offset hypothesis is based on 697/707 attacker-log timestamps with a consistent +00:00 offset, but the AttackMate process timezone is not independently verified. No victim/environment cross-host comparison was performed.
- No causal edge, ground-truth match, host malicious/benign label, MITRE technique label, FPR, specificity, recall, accuracy or detection-effectiveness result is claimed. See [detailed results](CAM_LDS_TEMPORAL_ASSOCIATION_RESULTS.md).

## Acquisition preflight implementation

- Tool: `python -m eval.cam_lds`
- Unit tests: `python tests/test_cam_lds.py -v`
- Workflow: [CAM-LDS v2 acquisition preflight](../../.github/workflows/cam-lds-acquisition-preflight.yml)
- The workflow downloads only the two pinned scenario archives, verifies publisher-listed MD5 and computes SHA-256, inventories ZIP contents without extracting files, checks CRC, rejects traversal/symlinks/duplicate paths/encrypted entries/oversized members and suspicious compression ratios, verifies one parseable attackmate file per run, and emits metadata-only evidence.
- The raw archives are removed from the runner after the metadata artifact is produced. The archive contents are not committed or retained as workflow artifacts.
- The tool records archive hashes, run-group identity, file extensions, log candidate counts, scenario/technique identifiers in paths and attackmate metadata hash/shape. It does not claim that every log line is correctly mapped to a technique.

## Required next experiment steps

1. Independently verify the AttackMate process timezone or capture environment configuration before treating the same-host offset hypothesis as a calibrated clock conversion.
2. Manually adjudicate the current 19 candidate links against the raw source records in a controlled review environment; preserve ambiguous/unmatched cases and record reviewer, rationale and source hashes.
3. Add explicit time-window sensitivity runs (for example 1, 5, 30 and 60 seconds) without promoting wider windows into confirmed links.
4. Do not attempt victim/environment cross-host time joins until host identity mapping and clock-synchronization evidence are established for the participating systems.
5. Expand acquisition beyond the two pilot archives to additional independent scenario runs; preserve run-level groups and avoid row-random splits.
6. Obtain a separately licensed, independently labelled benign dataset before any FPR, specificity or benign-accuracy claim.
7. Keep command-start context, host telemetry, deterministic provenance, network observations and contextual time associations as distinct typed relations.
8. Record source archive SHA-256, manifest hash, code commit, parser/normalizer version, timezone assumption, split manifest, feature version, model hash, seed, environment, prediction hash, metrics and limitations.

## Acceptance boundary

The current pilot passing means the pinned archives were acquired and verified, bounded samples profiled, 98 AttackMate command-start records normalized, and a conservative same-attacker-path candidate report generated. It does not mean the offset hypothesis is independently verified, candidate links are ground truth, victim-host events are correlated, labels are adjudicated, a model is trained, or detection performance is established.

CAM-LDS is public synthetic attack-testbed data. The term “real-data experiment” in the project must be qualified as a real public dataset experiment, not live production telemetry or independently collected enterprise traffic.
