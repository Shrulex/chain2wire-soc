# Ca' Foscari Handcrafted Reentrancy Corpus Audit

**Status: controlled-mechanism candidate only — not admitted for primary model training or performance evaluation.**

Audit date: 2026-12-09

## 1. Source identity and pinned repository state

- Repository: https://github.com/ca-foscari-reentrancy-research-group/handcrafted-dataset
- Inspected `main` commit: `9225b59c7c11b9a6c9b7743a3e921048bb2eb129`.
- Corresponding tree SHA: `d4a60e5df246cffcf1da02b1e56c1ca00d475939`.
- Repository root contains an MIT `LICENSE`.
- The README says the material accompanies *The Blind Spots of Reentrancy Detection*, submitted to the NDSS 2027 Fall cycle on 2026-08-19. The submission status is not treated as peer-reviewed publication or independent confirmation of labels.

The repository contains a fine-grained scenario taxonomy and a Hardhat test environment. The dataset is small enough to inventory without a bulk archive download.

## 2. Exact source inventory

A recursive inventory of `dataset/{0_4,0_5,0_8}` at the pinned tree found 365 Solidity source files, totalling 375,489 bytes:

| Compiler folder | Solidity files | Filename label: reentrant | Filename label: safe |
|---|---:|---:|---:|
| `0_4` | 119 | 54 | 65 |
| `0_5` | 121 | 55 | 66 |
| `0_8` | 125 | 58 | 67 |
| **Total** | **365** | **167** | **198** |

Labels above are parsed from the filename suffix only: `_reeN.sol` means reentrant (1), and `_safeN.sol` means safe under the dataset's reentrancy policy (0). This is an inventory convention, not an independent label verification.

The scenario folders describe mechanism families such as `single-function`, `cross-function`, `cross-contract`, and `safe-by-design`. The category folder is not the binary label: the 0.8 tree includes two `_reeN.sol` files under `safe-by-design`. The inventory tool therefore reads the filename suffix and preserves the category separately.

The version-independent relative paths form 127 scenario-path families. 121 families appear in more than one compiler folder. The inspected Git tree contained no repeated exact Git blob IDs among the 365 dataset sources. Exact duplicates and path-matched compiler variants must nonetheless be kept within one split.

## 3. Compiler-version caveat

The 0.4 and 0.5 trees are not independent real-world samples. The repository includes `downgrade_0_4.py` and `downgrade_0_5.py`; both scripts read from `0_8` and apply regular-expression source rewrites to create older-syntax variants. These transformations do not establish that the resulting source is semantically equivalent or representative of historical compiler ecosystems.

For an initial controlled parser/model smoke-test, use only `dataset/0_8` (125 sources, 58 reentrant and 67 safe by filename). If multiple compiler folders are inventoried, group every matching relative scenario path across versions and never split those variants across train, validation, or test. Do not count the three versions as independent observations.

## 4. License review

The repository root declares MIT, but the Solidity sources can carry their own SPDX declarations. An inspected 0.8 example, `dataset/0_8/cross-contract/access-control/human/Human_ree1.sol`, declares `SPDX-License-Identifier: GPL-3.0`; the paired `Human_safe1.sol` also declares GPL-3.0.

The root MIT file must not be treated as overriding a source file's own SPDX declaration. The complete source tree has not yet been scanned for all declarations, conflicting headers, missing notices, or third-party imports. The inventory tool records each source file's SHA-256 and SPDX declaration, but it does not grant legal approval.

Do not copy these source contracts into Chain2Wire-SOC until the full per-file licence inventory and any GPL distribution obligations have been reviewed. The first inventory run should operate on a separate free research workspace, not the user's laptop.

## 5. Label and execution evidence

The filenames provide a binary label convention, and the taxonomy supplies controlled examples. The repository also contains a Hardhat v3 environment and scripts for single-function, cross-function, and cross-contract scenarios.

However, the test-environment README contains inconsistent statements: it says the curated test contracts retain only reentrant examples and remove safe contracts, but elsewhere describes execution of both vulnerable and safe variants. The current audit has inspected the README and orchestrator entry point, not executed the complete suite or reconciled every source to a passing/failing runtime trace.

Consequently:
- `labels_verified=false` remains mandatory.
- The filename label is not proof of exploitability or safety.
- A safe label means safe under the authors' stated scenario/reentrancy assumptions, not absence of all smart-contract vulnerabilities.
- Do not use static-analyser CSV results as ground truth; they contain tool findings and parser warnings.
- A later dynamic-validation pass must associate each source file with an explicit expected result and a reproducible test trace, including safe controls.

The test environment requests Node.js 24 or later and npm. No local or paid installation has been started. Any future execution must use an already-available free environment and must not require billing activation.

## 6. Intended role and admission decision

This corpus is a **controlled mechanism/stress-test candidate** for checking whether graph extraction and evidence localisation distinguish single-function, cross-function, and cross-contract reentrancy patterns from selected safe controls.

It is not suitable by itself as the primary real-world detection benchmark:
- only 125 sources are in the 0.8 folder;
- the examples are handcrafted/minimal rather than a representative real-world sample;
- version-downgraded variants inflate file counts and are not independent samples;
- labels have not yet been fully checked against executable evidence;
- the source files include GPL-3.0 declarations despite the repository root MIT licence.

Admission to a controlled evaluation requires:
1. a complete per-file SPDX/import inventory and licence decision;
2. a pinned source tree and SHA-256 inventory;
3. a reconciled expected-label ledger;
4. execution of the supplied tests for every supported scenario and explicit safe-control coverage;
5. a frozen scenario-group split, with compiler variants and exact clones held together;
6. a decision to keep GPL-licensed sources outside the Chain2Wire repository unless distribution obligations are accepted.

Until then, keep the candidate unapproved, do not mark any manifest licence/label fields true, and do not report model accuracy or research-performance improvement from it.

## 7. Reproducible inventory command

The new standard-library-only inventory tool can run after the repository is cloned in an already-available free workspace:

```bash
python -m eval.audit_solidity_corpus \
  --dataset-root /path/to/handcrafted-dataset/dataset \
  --dataset-id cafoscari-handcrafted-reentrancy-2026 \
  --compiler-version 0_8 \
  --seed 42 \
  --output-dir artifacts/dataset-audit/handcrafted-reentrancy-0_8
```

It writes `source_inventory.jsonl`, `auxiliary_source_inventory.jsonl`, `group_split_manifest.json`, and `audit_summary.json`. Local relative imports are resolved only within the selected compiler-version tree and their target hashes, sizes, and SPDX declarations are captured; external/base-path imports are recorded but never fetched. Unlabelled Solidity files are retained in the auxiliary inventory without inferred labels. The manifest remains `CANDIDATE_ONLY` with `license_verified=false` and `labels_verified=false`; the utility does not download code, convert source into graph JSONL, or start training. The scanner is lexical rather than compiler/AST-based. Shared imported dependencies still require manual lineage review; use `--lineage-manifest` to group all labelled consumers that must not cross splits. The manifest is schema-checked, restricted to known labelled sample paths, and hashed into the split output. Mixed-label lineage groups are supported; contradictory labels within exact clones or compiler-version variants remain a hard error. See `LINEAGE_GROUP_MANIFEST_SCHEMA.md` and `LINEAGE_MANIFEST_TEMPLATE.json`.

## References

1. Repository and pinned source tree: https://github.com/ca-foscari-reentrancy-research-group/handcrafted-dataset
2. Repository root MIT license: https://github.com/ca-foscari-reentrancy-research-group/handcrafted-dataset/blob/main/LICENSE
3. Dataset test environment instructions: https://github.com/ca-foscari-reentrancy-research-group/handcrafted-dataset/blob/main/test_environment/README.md
