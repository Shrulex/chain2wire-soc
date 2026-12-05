# Dataset Manifest

**Manifest version:** 0.1.0  
**Status:** candidates only — no data acquired, checksummed, or approved for training.

| Dataset | Intended role | Version / release | License | SHA-256 | Labels verified? | Split manifest | Status / limitations |
|---|---|---|---|---|---|---|---|
| Datadog malicious packages | npm/PyPI malicious examples | TBD | TBD | TBD | No | TBD | Candidate only; verify source and terms. |
| Backstabber's Knife Collection | Malicious package examples | TBD | TBD | TBD | No | TBD | Candidate only; safe static handling first. |
| Benign npm/PyPI package sample | Benign comparison | Acquisition snapshot TBD | TBD | TBD | No | TBD | Define sampling frame and time to avoid selection bias. |
| SmartBugs Curated | Labelled Solidity vulnerability corpus | TBD | TBD | TBD | No | TBD | Audit label definitions and duplicate contracts. |
| SmartBugs Wild | Solidity corpus | TBD | TBD | TBD | No | TBD | Do not assume all entries are malicious or labelled. |
| DAppSCAN / Code4rena | Solidity benchmark | TBD | TBD | TBD | No | TBD | Verify redistribution and use permissions. |
| CIRA-CIC-DoHBrw-2020 | DoH traffic | 2020 release | TBD | TBD | No | TBD | Preserve original labels and capture semantics. |
| CESNET-QUIC22 | QUIC background and temporal drift | Zenodo record/version TBD | TBD | TBD | No | Chronological, session-grouped | Treat as benign/background only where source supports it; not malicious exfiltration ground truth. |
| Chain2Wire-Bench | Controlled cross-layer scenarios | Internal version TBD | Project-defined | Per-artifact | Generated labels | Scenario-grouped | Synthetic fixtures; publish generator and scenario manifest. |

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
