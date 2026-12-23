# CAM-LDS v2 acquisition and experiment-readiness gate

**Status:** acquisition, bounded profiling, AttackMate normalization, temporal-candidate sensitivity and the full filtered step-manifest inventory passed on 23 December 2026. The labelled step corpus covers 883/883 keys across 34 scenario variants. This is a controlled attack-testbed dataset, not naturally collected enterprise telemetry. The multi-label model benchmark is the next phase.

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

## Labelled step-manifest inventory

The filtered manifestations archive passed [run #51287014674](https://github.com/Shrulex/chain2wire-soc/actions/runs/51287014674): 883/883 label keys covered, 904 intervals preserved, 4,744 step files (599,858,934 bytes), 34 variants, 97 subtechnique IDs, 81 top-level techniques and 13 tactics. The 107 duplicate file-content groups are all within one step; no cross-step or cross-variant exact-content duplicates were found. The filtered view has no Suricata EVE network logs; the raw manifestations archive is still required for network-layer experiments. See [labelled manifestations inventory](CAM_LDS_LABELLED_MANIFESTATIONS.md).

## Acquisition preflight implementation

- Tool: `python -m eval.cam_lds`
- Unit tests: `python tests/test_cam_lds.py -v`
- Workflow: [CAM-LDS v2 acquisition preflight](../../.github/workflows/cam-lds-acquisition-preflight.yml)
- The workflow downloads only the two pinned scenario archives, verifies publisher-listed MD5 and computes SHA-256, inventories ZIP contents without extracting files, checks CRC, rejects traversal/symlinks/duplicate paths/encrypted entries/oversized members and suspicious compression ratios, verifies one parseable attackmate file per run, and emits metadata-only evidence.
- The raw archives are removed from the runner after the metadata artifact is produced. The archive contents are not committed or retained as workflow artifacts.
- The tool records archive hashes, run-group identity, file extensions, log candidate counts, scenario/technique identifiers in paths and attackmate metadata hash/shape. It does not claim that every log line is correctly mapped to a technique.

## Required next experiment steps

1. Build the multi-label technique benchmark from one step folder per sample; preserve the 904 time intervals and the 198 multi-label step keys.
2. Use scenario-variant-grouped splits (34 groups) and report per-fold technique support/unseen-label coverage. Deduplicate the 107 within-step duplicate files before feature aggregation; do not split sequence/technique copies as independent samples.
3. Exclude attacker-host command-side logs from primary features. Audit Wazuh/SIEM fields for technique-label leakage and report them as a separate ablation if they contain direct technique tags.
4. Compare text-only host logs, source-specific isolated models, structured source-count features and combined multi-source features. Report subtechnique and top-level results separately.
5. Report micro/macro/sample F1, top-1/top-5/top-10, MRR, per-class support and unseen-label coverage. Keep the 29 low-support technique classes visible; do not silently discard them.
6. Run leave-one-scenario-out stress testing across the seven scenario families, with clear caveats for sparse scenarios and labels.
7. Acquire the separate raw manifestations archive to test Suricata EVE/network context and noisier log evidence; keep raw and filtered views as separate experiments.
8. Add GNN/graph and test-time-adaptation comparisons only after CPU baselines and split manifests are reproducible.
9. Obtain a separately licensed, independently labelled benign dataset before any FPR, specificity or benign-detection claim.

## Acceptance boundary

The current evidence means the two pinned scenario archives and the filtered manifestations archive were acquired and verified, 98 AttackMate command-start records normalized, 883/883 step labels mapped, and a metadata-only file-hash manifest generated. The temporal candidate links remain an unverified same-host offset hypothesis. No model has been trained, no event-level technique adjudication is complete, no victim-host temporal correlation is established, and no detection-performance result exists.

CAM-LDS is public synthetic attack-testbed data. The term “real-data experiment” in the project must be qualified as a real public dataset experiment, not live production telemetry or independently collected enterprise traffic.
