# AIT Log Data Set v2.1 — candidate audit

**Status (18 December 2026): candidate for controlled synthetic testbed validation only. Not admitted as real telemetry and not approved as a primary real-world detection benchmark.**

## Provenance and licence

- Dataset: AIT Log Data Set v2.1, Zenodo record 19483937, version v2_1, published 9 April 2026: https://zenodo.org/records/19483937
- Creators: Max Landauer, Florian Skopik, Maximilian Frank, Wolfgang Hotwagner, Markus Wurzenberger and Andreas Rauber.
- Zenodo declares Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0). This is not a commercial-use dataset. Any redistribution or adaptation must preserve attribution and share-alike obligations. The project has not downloaded the archive or made a legal determination about downstream commercial distribution.
- Dataset class: synthetic enterprise testbed telemetry. Eight small-enterprise testbeds are used; this is not live production telemetry.
- Each testbed simulates normal user activity across four to six days, then executes a controlled attack sequence. Collected data includes Apache access/error logs, authentication, DNS, VPN, audit, Suricata, packet captures, mail services, syslog and system-monitoring logs from all hosts.
- Documented attack families include network scans, webshell upload, password cracking, privilege escalation, remote command execution and DNS-based data exfiltration.
- Compressed no-pcaps ZIP variants are listed between approximately 767.7 MB and 1.3 GB; the corresponding unpacked testbeds are approximately 26–39 GB. The adapter therefore streams ZIP members and does not extract the archive to the researcher's laptop.

## Ground-truth semantics and limits

The labels tree mirrors the gather tree. For each labelled log file, one JSON object per line contains:
- line: one-based line number in the corresponding original log file;
- labels: attack-step labels assigned to that event;
- rules: publisher rule identifiers supporting those labels.

The dataset documentation states that log files with a mirrored ground-truth file are trimmed to the simulation window. It also states that an event line without an annotation in those explicitly paired log files is normal. Other gathered logs may include pre/post-simulation activity and are not covered by that inference. The adapter implements this boundary strictly: only labels/<host>/logs/... files with an exact gather/<host>/logs/... counterpart are emitted. Unpaired logs are omitted, not assigned normal labels.

These are rule-generated scenario annotations tied to a simulated attack plan. They provide event-line association to a simulated attack step, but they are not independent analyst adjudication and do not establish real-world maliciousness. The rules field is retained as label provenance, not as a predictor feature. Events are emitted with dataset_kind=synthetic_testbed; they are not eligible for eval.real_telemetry and cannot support real-production accuracy claims.

Only the labelled log files should be used to derive normal-vs-attack examples. The attacks.log timeline and per-testbed simulation time from dataset.yml should be used to validate event-time boundaries; unrelated host setup logs must not be treated as negatives.

## Adapter implemented

The standard-library-only streaming adapter is eval/ait_lds.py. Example command:

    python -m eval.ait_lds --archive /path/to/shaw_no-pcaps.zip --testbed shaw --output-dir ./derived/ait-shaw

It:
- reads paired gather/labels members directly from ZIP without extraction;
- enforces compressed archive, member, total expanded-byte, line-size, label-row and total-event limits;
- rejects path traversal, duplicate ZIP members, symlinks, encrypted ZIP members, duplicate JSON keys, malformed line numbers, duplicate labels for the same line and out-of-range annotations;
- hashes the source archive and every paired log/label member;
- produces deterministic events.jsonl.gz plus a machine-readable manifest.json;
- groups every row by testbed, not host or random line, so host and cross-source records from one simulated engagement cannot leak between splits;
- records attack-step labels/rules and the exact source log path and line number;
- refuses to overwrite an existing output directory.

A single testbed is not a train/validation/test benchmark by itself. For a later multi-testbed experiment, collect and hash several eligible testbeds, preserve each testbed as a held-out group, and pre-register a split across testbeds. Do not split rows randomly or split different hosts from the same engagement across folds.

## Current acquisition and experiment state

- No AIT archive was downloaded or copied to local storage.
- No source archive SHA-256, selected-file hash, derived dataset hash, label distribution, benchmark run, model checkpoint or detection metric exists yet.
- Tests use tiny ZIP fixtures to validate line mapping, paired-file boundaries, malformed labels, path safety, size limits and deterministic output. They are adapter contract tests, not AIT dataset results.
- CC BY-NC-SA restriction must remain visible in any paper, demo or derived-data distribution. Do not use the dataset in a commercial offering unless the rights holder's terms separately permit it.

## Sources and citation

- Zenodo AIT Log Data Set v2.1: https://zenodo.org/records/19483937 — description, archive variants, line-based label format, simulation windows, label semantics and rights.
- Landauer, M., Skopik, F., Frank, M., Hotwagner, W., Wurzenberger, M. and Rauber, A. “Maintainable Log Datasets for Evaluation of Intrusion Detection Systems.” IEEE Transactions on Dependable and Secure Computing, 20(4), 3466–3482. DOI: https://doi.org/10.1109/TDSC.2022.3201582.
- Landauer, M., Skopik, F., Wurzenberger, M. and Rauber, A. “Have it Your Way: Generating Customized Log Datasets With a Model-Driven Simulation Testbed.” IEEE Transactions on Reliability, 70(1), 402–415. DOI: https://doi.org/10.1109/TR.2020.3031317.

**Decision:** useful, reproducible, line-labelled controlled testbed for validating Chain2Wire ingestion and cross-source correlation mechanics; not a substitute for independently reviewed real-world telemetry or source/build/runtime provenance ground truth.
