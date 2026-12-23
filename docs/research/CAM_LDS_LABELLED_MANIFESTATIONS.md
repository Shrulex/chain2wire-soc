# CAM-LDS v2 labelled manifestation ingestion

## Purpose

This adapter uses the v2 filtered attack-manifestation archive as the primary labelled step-level corpus. It joins each steps/<scenario_variant>-<event_id>/ folder to the upstream label key of the same name. It does not infer technique IDs from command text.

## Pinned sources and licensing

- Dataset record: https://zenodo.org/records/18861762
- Filtered archive: manifestations_filtered.zip, publisher MD5 cfc14140b2e396a60989b8379eafca1f; Zenodo declares CC BY 4.0.
- Label metadata repository: https://github.com/ait-aecid/attack-manifestations-interpretation
- Pinned upstream commit: 42bbd2cf8409f64a1e6c8fc936c91725e8c558b2
- Upstream repository license: GPL-3.0. The workflow fetches labels.json and attack_times.csv ephemerally at that pinned commit; neither source file is committed to Chain2Wire-SOC.
- Git blob SHA-1 pins: labels.json 556d3ffb0b231bfef752991b838fdaeff6861c37; attack_times.csv 070d86ac8aae1a941d366d3dff40a09724dd3221.

## Ground-truth consistency audit

The pinned source files contain:
- 883 unique scenario-variant/event label keys.
- 904 attack-time interval rows; 18 step keys have multiple intervals, so the extra rows must be preserved rather than deduplicated.
- 34 scenario variants across seven scenario families.
- 97 subtechnique IDs, 81 top-level techniques and 13 tactics.
- 198 multi-label step keys; 203 multi-label interval rows.
- The unique key sets in labels.json and attack_times.csv match exactly, and every interval technique set matches the corresponding label metadata.

## Unit of analysis and leakage controls

The evaluation sample is one step folder, not one log line, one file, one sequence copy or one technique-directory copy. The upstream dataset documentation recommends using steps/, because sequences/ and techniques/ contain duplicated logs when one step maps to multiple techniques.

The adapter:
- inventories only the steps/ tree for the primary sample manifest;
- maps the step folder name directly to the label key;
- preserves all time intervals for a step;
- hashes every step file by SHA-256 without extracting it;
- aggregates identical file content across step folders while preserving all step/label memberships;
- reports cross-step and cross-variant duplicate groups for leakage-safe split construction;
- records host path groups and log-source/file-format counts;
- never emits raw log lines, raw command strings, or command alternatives.

The manifest is metadata-only. It is not yet a trained model or a detection-performance result.

## Interpretation boundaries

A step folder carries the dataset's multi-label technique/tactic supervision. This is step-level supervision; it does not prove that every line in every file is a direct consequence of every listed technique. The filtered archive is a selected attack-manifestation view, not a benign baseline. It cannot support false-positive rate, specificity or benign-detection claims.

## Next experiment

Build a multi-label technique-classification benchmark from the step manifest and bounded log features. Use scenario-variant groups and duplicate-content connected components to prevent leakage. Report technique support, unseen-label coverage, top-k accuracy, micro/macro F1 and uncertainty. Keep rare labels and low-support classes visible rather than silently dropping them. Compare text-only, source-structured and combined multi-source features; do not include attacker command logs as input features.
