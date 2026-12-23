# CAM-LDS v2 temporal association pilot — 23 December 2026

## Executive result

The two pinned CAM-LDS v2 scenario archives were acquired, checksum-verified, profiled and normalized. A bounded temporal-candidate experiment generated same-attacker-path candidates and a 1/5/30/60-second sensitivity curve. **No unique candidate link was produced at any tested window, no victim/environment cross-host correlation was attempted, and no candidate is ground truth.**

- Acquisition preflight: [GitHub Actions run #51280154751](https://github.com/Shrulex/chain2wire-soc/actions/runs/51280154751)
- Bounded log profiling: [run #51282771619](https://github.com/Shrulex/chain2wire-soc/actions/runs/51282771619)
- AttackMate normalization and temporal candidates: [run #51285043609](https://github.com/Shrulex/chain2wire-soc/actions/runs/51285043609)
- 1/5/30/60-second sensitivity and repeatable full-data run: [run #51286438211](https://github.com/Shrulex/chain2wire-soc/actions/runs/51286438211)
- Core CI: [run #51286438257](https://github.com/Shrulex/chain2wire-soc/actions/runs/51286438257)
- Dependency security audit: [run #51286438248](https://github.com/Shrulex/chain2wire-soc/actions/runs/51286438248)

## Source and provenance

- Zenodo record: https://zenodo.org/records/18861762
- DOI: https://doi.org/10.5281/zenodo.18861762
- Record-declared licence: CC BY 4.0; preserve attribution.
- Selected scenario archives:
  - scenario_2_rootkit.zip — publisher MD5 322b249ab429a1718e97f0086a321645; SHA-256 1ba8950cdbc7912e0c10094792e3e5affc90f55cf56d2ad4786883c58a190936
  - scenario_3_ssh_apt.zip — publisher MD5 0837edd952382f1d917d5491775cd0af; SHA-256 7fbb7379964987c0894ce95d2fa6e5fc635b57b68cf4e687c047aaa489a7e482
- The archive preflight checked ZIP CRC and rejected unsafe paths, symlinks, duplicate paths, encrypted entries and oversized members. Raw ZIPs were deleted from ephemeral runners. No raw log lines or command/parameter values are retained in the metadata artifacts.

## Input coverage

| Measure | Scenario 2: rootkit | Scenario 3: SSH / APT |
|---|---:|---:|
| AttackMate JSONL command-start records | 43 | 55 |
| Candidate text/log members | 105 | 131 |
| Bounded members profiled | 48 | 48 |
| Host events parsed by association tool | 78,930 | 180,249 |
| Auditd records | 68,319 | 167,919 |
| Authentication records | 133 | 237 |
| Kernel records | 582 | 1,058 |
| Suricata EVE records | 7,908 | 9,447 |
| Wazuh alert records | 1,988 | 1,588 |

The actual inputs include Linux authentication/audit/kernel logs, Suricata EVE JSON, Wazuh alert JSON and AttackMate JSONL.

## AttackMate label semantics

The 43 and 55 records were normalized with zero invalid records. The fields are start-datetime, type, cmd and parameters. The upstream AttackMate implementation captures start-datetime before command execution and writes the JSON record after the execution attempt returns or raises; background commands are logged before dispatch. These records therefore describe command-start context, not successful command outcome. They do not include return code, stdout, host identity or a MITRE technique ID. See [AttackMate ground-truth semantics](CAM_LDS_ATTACKMATE_SCHEMA.md).

All 98 start-datetime values are timezone-unspecified.

## Timestamp and association results

The first strict pass refused to compare timezone-unspecified AttackMate timestamps with timezone-aware host events. It produced zero compatible candidates. This is preserved as a valid negative alignment result, not overwritten.

The second pass observed a consistent +00:00 offset in attacker-path log timestamps: 697 samples in Scenario 2 and 707 in Scenario 3. It applied this only as an **unverified same-host offset hypothesis** to generate candidates against the attacker path group.

| Measure | Scenario 2 | Scenario 3 |
|---|---:|---:|
| Attacker-path offset samples | 697 | 707 |
| Observed fixed offset | +00:00 | +00:00 |
| Command records with candidate links | 5 / 43 | 2 / 55 |
| Candidate links | 15 | 4 |
| Unique candidate records | 0 | 0 |
| Ambiguous candidate records | 5 | 2 |
| Unmatched command records | 38 | 53 |
| Victim/environment cross-host comparisons | Not performed | Not performed |

All 19 candidate links are from the attacker path group, principally authentication/sudo log records. They are not victim-host matches. Every link has causal=false, ground_truth_match=false, selected_as_match=false and host_event_label=null.

## Temporal window sensitivity results

The full-data workflow computes all four windows in one archive pass. Counts below are candidates only, not adjudicated matches.

| Window | Scenario 2 candidate links | Scenario 2 candidate-bearing commands | Scenario 3 candidate links | Scenario 3 candidate-bearing commands | Combined candidate links | Combined candidate-bearing commands |
|---|---:|---:|---:|---:|---:|---:|
| 1 second | 13 | 4 | 0 | 0 | 13 | 4 |
| 5 seconds | 15 | 5 | 4 | 2 | 19 | 7 |
| 30 seconds | 64 | 11 | 34 | 12 | 98 | 23 |
| 60 seconds | 132 | 16 | 60 | 20 | 192 | 36 |

Across all four windows:
- **Unique candidates: 0.**
- Every command record with one or more candidates has multiple candidates; all candidate-bearing records remain ambiguous.
- The 30-second window yields 98 candidate links and the 60-second window yields 192, but neither creates a unique match.
- The 1-second window still produces 13 candidates, all ambiguous, in Scenario 2; Scenario 3 produces none.
- No precision, recall, FPR, specificity, or detection-effectiveness metric is calculated.

This is evidence that simple timestamp proximity is weak for this corpus. Widening the window increases candidate volume and ambiguity rather than resolving identity. The next correlation step must use independently supported identity and semantics (e.g. process/session/host references, event IDs, command-to-event evidence), not a wider time window alone.

## Critical interpretation

1. A consistent +00:00 offset in attacker-path logs does **not** independently prove that the AttackMate process used the same timezone. The tool reports the offset as an unverified hypothesis.
2. Candidate counts increase sharply as the time window widens, but there are zero unique candidates at every tested window.
3. No victim/environment cross-host temporal association was attempted because clock synchronization and host identity mapping are not established.
4. Directory-derived path groups are not independently verified host identities.
5. A time-window candidate is not a causal edge, successful attack, host event label, MITRE technique confirmation or ground-truth match.
6. CAM-LDS does not simulate normal/benign user behaviour. This corpus cannot support FPR, specificity, benign accuracy or production detection-effectiveness claims.
7. The experiment is not evidence that Chain2Wire's detector improved over an isolated detector or text-only triage. That hypothesis remains to be tested on independently labelled and properly grouped provenance data.

## Next work

- Verify the AttackMate process timezone from execution-environment configuration before upgrading the offset hypothesis to a calibrated conversion.
- Add source line numbers and a metadata-only human review queue for the 19 five-second candidates; retain decisions as explicit confirmed, rejected, or unresolved with reviewer evidence and no default labels.
- Establish host identity and clock-synchronization evidence before cross-host joins.
- Move to a provenance benchmark with event/node labels and known attack activity (DARPA TC E3 THEIA/REAPr) to test graph-level detection and compare isolated versus provenance-aware approaches. Preserve the dataset's own labels and citation.
- Keep deterministic provenance, command context, host observations, network events and temporal associations as distinct typed relations.

## Acceptance boundary

The acquisition, profiling, normalization and candidate-generation pipeline is reproducible and passed its current CI gates. Event matching, timezone equivalence, cross-host correlation, label adjudication, model training and detection-effectiveness evaluation remain open. This is a controlled public-data research pilot, not a production detection validation.
