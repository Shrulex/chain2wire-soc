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


## First successful labelled-step inventory — 23 December 2026

The pinned filtered-manifestations workflow passed: [GitHub Actions run #51287014674](https://github.com/Shrulex/chain2wire-soc/actions/runs/51287014674). It verified the publisher MD5 and upstream label-file Git blob pins, and built a metadata-only step manifest without extracting the archive.

- Label coverage: **883/883 step keys (100%)**; no unknown step folders.
- Label structure: 34 scenario variants across seven scenarios; 97 subtechnique IDs, 81 top-level techniques and 13 tactics; 198 multi-label step keys.
- Timing: 904 interval rows; 18 step keys have multiple intervals, all preserved.
- Archive inventory: 17,242 file members; 4,442,710,861 uncompressed bytes across the archive. The primary steps tree contains 4,744 files and 599,858,934 bytes; 12,498 non-step files belong to the derived sequence/technique views or other archive content.
- Step-file content: 4,637 unique SHA-256 values and 107 duplicate-content groups. All 107 are duplicates within a single step folder; there are **zero cross-step and zero cross-variant exact-content duplicate groups** in the filtered steps tree.
- Primary step sources: 664 auditd, 204 authentication, 879 JSON, 54 kernel, 2,053 text-log, 224 Wazuh, 142 web-access, 57 web-error and 467 other files. The filtered view contains no Suricata EVE files; the dataset record places EVE/network traffic in the raw manifestations view, which remains a later acquisition step.
- The attacker path group accounts for 2,786 files and is marked in the manifest. Attacker command-side logs must be excluded from primary victim-side classification features to avoid command/label leakage.

Archive SHA-256: ba824f500af6d64925792d6a693e54afb761d1cfb5fe515efb2206035772bade. Labels JSON SHA-256: cc27fee6d78b6de3d5d2172b334269bbcd9747dac80b6882e8982229b2540afe. Attack-times CSV SHA-256: e300f508c5611e11a835d2dea575b152e85c9eed08ac3e945ec7f42cc0433d81.

The 107 within-step duplicate groups should be deduplicated when building a step's feature text. The absence of cross-step exact-file duplicates is useful for leakage control, but scenario-variant grouping is still required. This inventory is not a model benchmark and does not establish detection effectiveness.
