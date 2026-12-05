# Dataset Protocol

**Status:** Draft — no datasets acquired or labels verified yet.

## 1. Dataset admission requirements

No dataset enters model training or evaluation until the following are recorded in `docs/research/DATASET_MANIFEST.md`:
- canonical source URL and acquisition date;
- version, release, commit, or archive identifier;
- license and permitted use;
- SHA-256 for every downloaded archive/file;
- original label definitions and class counts;
- preprocessing and feature-extraction version;
- duplicate and near-duplicate handling;
- train/validation/test assignment;
- known collection biases and limitations.

Preserve original source labels. Never relabel an item as malicious merely because it is unusual or appears in an unlabeled corpus.

## 2. Planned dataset families

| Family | Candidate sources from charter | Protocol note |
|---|---|---|
| npm/PyPI supply-chain | Datadog malicious packages; Backstabber's Knife Collection; benign package sample | Verify exact provenance, license, label semantics, and safe handling before use. |
| Solidity | SmartBugs Curated; SmartBugs Wild; DAppSCAN / Code4rena benchmarks | SmartBugs Curated labels require source validation. SmartBugs Wild is not automatically malicious ground truth. |
| DoH | CIRA-CIC-DoHBrw-2020 | Preserve the published labels and original split metadata. |
| QUIC | CESNET-QUIC22 | Use as benign/background traffic and for temporal drift analysis unless independently verified labels support another use. |
| Controlled scenarios | Chain2Wire-Bench | Generate and label reproducible synthetic benign and attack scenarios in an isolated lab. |

## 3. Split and leakage policy

- Split by package identity, repository, contract identity, host/session, and scenario as appropriate; never randomly split highly related windows from the same session across train and test.
- For traffic, preserve session-level grouping and chronological holdouts. Week-based train/test comparisons must not mix packet windows from one session across partitions.
- For package and contract analysis, group forks, versions, duplicates, and near-duplicates to prevent source leakage.
- Keep a final test set untouched until model and threshold selection are complete.
- Record split manifests and hashes.

## 4. Encrypted traffic feature policy

Keep transport and application protocol labels separate. Extract packet lengths and inter-arrival times from PCAPs with a versioned packet extractor. Record capture point, timestamp resolution, truncation, direction inference, flow timeout, and missing-packet handling. Zeek conn.log is useful for flow metadata but is not a substitute for packet-level sequence features.

## 5. Class imbalance and evaluation

Report class counts and prevalence for each split. Use PR-AUC, macro-F1, class-wise precision/recall, false-positive rate at a predeclared recall operating point, and confidence intervals where sample size permits. Compare against majority and simple statistical baselines.

## 6. Safety and licensing

Do not execute downloaded packages or contracts during curation. Static extraction comes first. Dynamic analysis is allowed only in the hardened lab after sandbox security tests pass. Respect licenses, attribution, rate limits, and dataset terms. Do not commit large datasets, secrets, or restricted artifacts to Git.


## Encrypted-flow and TTA label/split rules

- Preserve each dataset's original label and record any binary mapping separately with its source, version, and rationale.
- Do not infer protocol or maliciousness from ports alone. A UDP/443 flow remains UDP/unknown without explicit QUIC/HTTP3 annotation; TCP/443 remains TCP/unknown without an explicit application-layer annotation.
- Split by capture/session/flow group before windowing. All overlapping windows from the same group must remain in exactly one of train, validation, or test.
- Retain chronological holdout and unseen-family splits as separate evaluation protocols.
- Drift is not proof of attack. TTA must require a low independent anomaly score and trusted-benign feedback; unknown or suspicious windows cannot update model state.
- Retain payload-free feature artifacts, original labels, flow metadata, feature version, capture hash, and extraction config.
