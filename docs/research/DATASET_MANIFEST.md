# Dataset Manifest

**Manifest version:** 0.2.0  
**Status:** no public dataset has been acquired or approved for model training. Source metadata and importer tooling have been inspected; archive checksums, per-file license decisions, label audit and split manifests remain outstanding.

| Dataset | Intended role | Version / release | License | SHA-256 | Labels verified? | Split manifest | Status / limitations |
|---|---|---|---|---|---|---|---|
| Datadog malicious packages | npm/PyPI malicious examples | TBD | TBD | TBD | No | TBD | Candidate only; verify source and terms. |
| Backstabber's Knife Collection | Malicious package examples | TBD | TBD | TBD | No | TBD | Candidate only; safe static handling first. |
| Benign npm/PyPI package sample | Benign comparison | Acquisition snapshot TBD | TBD | TBD | No | TBD | Define sampling frame and time to avoid selection bias. |
| SmartBugs Curated | Weakly supervised Solidity source-line localization | upstream commit 230e649123477eff332742a59a1c7cc6dc286cab (2024-06-16) | Apache-2.0 for repository metadata/scripts; contract files retain original per-file licenses | Not acquired | Upstream vulnerability-line annotations inspected; local mapping not yet validated on full corpus | Planned contract-source-hash group split | Not balanced secure/vulnerable classification data; non-annotated nodes are weak negatives only. |
| SmartBugs Wild | Solidity corpus | TBD | TBD | TBD | No | TBD | Do not assume all entries are malicious or labelled. |
| DAppSCAN / Code4rena | Solidity benchmark | TBD | TBD | TBD | No | TBD | Verify redistribution and use permissions. |
| CIRA-CIC-DoHBrw-2020 | DoH traffic | 2020 release | TBD | TBD | No | TBD | Preserve original labels and capture semantics. |
| CESNET-QUIC22 | QUIC background and temporal drift | Zenodo v2 (2023); four weeks / 153M flows | TBD; verify source terms | Not acquired | Original labels/classes documented by DataZoo | Chronological, session-grouped | Full corpus is about 89 GB uncompressed; one archive listed for download is 21 GB. Not malicious exfiltration ground truth. |
| Chain2Wire-Bench | Controlled cross-layer scenarios | Internal version TBD | Project-defined | Per-artifact | Generated labels | Scenario-grouped | Synthetic fixtures; publish generator and scenario manifest. |

## M7 source review notes

- **SmartBugs Curated:** upstream README documents annotated vulnerable source lines and states contract files retain their original licenses. The SmartBugs catalogue lists 143 SB Curated contracts. It is admitted only as a weakly supervised source-line localization candidate; audit individual contract licenses and labels before redistribution or publication.
- **CESNET-QUIC22:** CESNET DataZoo describes 153 million QUIC flow samples over four weeks, 102 application classes and three background classes. Its size is incompatible with laptop storage and should not be downloaded wholesale for the zero-purchase plan. Preserve source classes; do not interpret background traffic or QUIC itself as attack labels.
- **M7 importer:** `eval/import_smartbugs_curated.py` reads a local upstream clone, hashes each source, maps annotated lines to narrow Tree-sitter nodes and keeps exact-source-hash groups in one split. It does not perform an independent license review or upload source code.

## Acquisition record template

For each acquired artifact record: dataset name, exact source URL, access date/time, release or commit, license text/reference, filename, byte size, SHA-256, archive extraction procedure, original labels, class counts, preprocessing version, duplicate report, split manifest hash, and limitations.

## Split rules

- Never split packet windows from the same session across train and test.
- Group package versions/forks and contract duplicates.
- Use chronological holdouts for drift experiments.
- Keep scenario IDs disjoint across final train/validation/test partitions where testing generalization.
- Do not tune thresholds on the final test set.


## M2 code dataset admission (no acquisitions yet)

The following roles must be documented separately before any training data is admitted:

| Dataset / source family | Intended use | Required additional record | Current status |
|---|---|---|---|
| SmartBugs Curated | Solidity syntax/sink labels | Exact release/archive hash, license, compiler version, detector label mapping, duplicate contract groups, source-line alignment | Candidate only; not acquired |
| SmartBugs Wild | Additional Solidity code only where source labels are independently verified | Per-contract provenance and label audit; unlabeled files cannot be treated as malicious positives | Candidate only; not acquired |
| npm/PyPI advisory-linked packages | Package source, install-hook, and sink labels | Advisory identifier, affected version range, source commit, first-seen date, package identity group, benign sampling frame, license | Candidate only; not acquired |
| Synthetic code fixtures | Parser and integration tests | Generator version, scenario ID, exact expected nodes/edges, and fixture hash | Small unit fixtures are generated in tests only; not a model dataset |

## M2 graph-label record requirements

- Save the full serialized `CodeGraph` and SHA-256 of the exact source file.
- Labels apply only to syntax node IDs and must cite a verified vulnerable sink or reviewed negative evidence.
- A static rule match is not a positive label by itself.
- Record the human/automated label source, evidence reference, labeler, date, adjudication, and uncertainty.
- Group related package versions, repository forks, contracts, and duplicate source files before splitting.
- Require disjoint group IDs across train, validation, and test. Keep the final test split locked.
- Retain source licenses and redistribution restrictions; do not put restricted source code in the public repository.


## M3 encrypted-flow dataset requirements (no data acquired)

Candidate data roles and restrictions:
- **CESNET-QUIC22:** candidate for original-label benign/background QUIC and temporal drift experiments only. It is not a malicious exfiltration dataset. Its source license, release hash, split semantics, time span, and capture/session grouping must be verified before use.
- **DoH traffic datasets:** candidates for DoH/app classification and browser-vs-normal-DNS characterization. Preserve original labels and avoid remapping all encrypted DNS into malicious.
- **Controlled synthetic PCAPs:** parser/feature and end-to-end integration tests only. The tiny M1 DNS PCAP is benign and not a model training dataset.

Each admitted source must record:
- exact release/source URL and access date;
- license/terms and allowed transformations/redistribution;
- original archive and extracted data SHA-256;
- capture/session/host grouping and duplicate policy;
- original label names and documented binary mapping (if any);
- packet parser version, transport/app annotation provenance, feature version, window size/stride;
- chronological and unseen-family split identity;
- limitations, class distribution, missing metadata, and exclusions.

Never label QUIC or DoH as malicious merely because of protocol, destination port, encryption, or drift.
