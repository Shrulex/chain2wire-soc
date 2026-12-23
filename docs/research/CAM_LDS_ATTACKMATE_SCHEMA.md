# CAM-LDS AttackMate ground-truth semantics

## Observed record schema

The pinned CAM-LDS v2 scenario archives contain one \`attacker/logs/attackmate.json\` JSONL member each. The acquisition preflight verified:

| Scenario run | JSONL records | Fields observed |
|---|---:|---|
| \`scenario_2_rootkit\` | 43 | \`start-datetime\`, \`type\`, \`cmd\`, \`parameters\` |
| \`scenario_3_ssh_apt\` | 55 | \`start-datetime\`, \`type\`, \`cmd\`, \`parameters\` |

The schema is corroborated against the public AttackMate implementation:

- [\`BaseExecutor.make_command_serializable\`](https://github.com/ait-testbed/attackmate/blob/main/src/attackmate/executors/baseexecutor.py) writes \`start-datetime\`, command \`type\`, \`cmd\`, and a \`parameters\` object.
- [\`BaseExecutor.exec\`](https://github.com/ait-testbed/attackmate/blob/main/src/attackmate/executors/baseexecutor.py) captures \`datetime.now().isoformat()\` before \`_exec_cmd\`, then writes the JSON record after the execution attempt returns or raises \`ExecException\`.
- For background commands, the record is written before background dispatch.

## Correct interpretation

These records are **AttackMate command-start context**, not independently verified successful attack events:

1. \`start-datetime\` is the command-start timestamp.
2. \`type\`, \`cmd\`, and \`parameters\` describe the AttackMate command object.
3. The JSON record does not contain the command return code or resulting stdout.
4. The record does not itself identify the host that emitted a corresponding system log.
5. \`type\` is an AttackMate command discriminator, not a MITRE ATT&CK technique ID.
6. A timestamp-near host log is a candidate association, not a ground-truth event match.

Consequently, do not label every time-window-near host event as malicious, successful, or technique-confirmed. Keep host-event labels unknown until independently adjudicated. Preserve the distinction between command-start context, observed host telemetry, deterministic provenance, and non-causal time/endpoint association.

## Normalization contract

The AttackMate normalizer emits:
- deterministic event IDs bound to the source archive hash, member path, record index and canonical record hash;
- action type and hashed command fingerprint, not raw command or parameter values;
- parsed timestamp status, preserving naive timestamps as timezone-unspecified rather than silently converting them to UTC;
- parameter key/type metadata only;
- \`mitre_technique_id: null\`, \`host_identity: null\`, \`execution_outcome_included: false\`;
- \`mapping_status: requires_host_log_correlation_and_adjudication\`.

## Experiment boundaries

The CAM-LDS attack-testbed supports parser coverage, command-context-to-host-log association, scenario-specific attack manifestation analysis and manually audited mapping precision. It does not contain a benign user-behaviour baseline according to the publisher's dataset description. Do not report false-positive rate, specificity, benign accuracy, or production detection effectiveness from this dataset.

For the next phase, select host logs from the same scenario run, normalize their timestamps without guessing timezones, and create an auditable candidate-link table. Evaluate association precision on manually reviewed links, report coverage and abstention, and split by scenario run rather than by individual log rows.


## 23 December 2026 — observed temporal-correlation limits

The two pinned archives contain 43 and 55 command-start records. All 98 AttackMate timestamps are timezone-unspecified. In the selected host telemetry, almost all timestamps are timezone-aware and the attacker-path log timestamps show a consistent +00:00 offset (697 and 707 samples respectively). The experiment applies this only as an **unverified same-host offset hypothesis** to generate candidate links against the attacker path group; it does not prove that the AttackMate process inherited the log writer's timezone. The report marks this hypothesis as unverified.

The pilot produced 15 candidate links for five Scenario 2 command records and four links for two Scenario 3 command records. All seven command records are ambiguous; no unique candidate was produced. No victim/environment cross-host comparison was performed because clock synchronization and host identity mapping are not verified. These candidates are not causal edges or ground-truth matches. See [CAM-LDS temporal association results](CAM_LDS_TEMPORAL_ASSOCIATION_RESULTS.md).
