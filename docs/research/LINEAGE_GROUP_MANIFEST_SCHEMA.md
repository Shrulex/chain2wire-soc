# Reviewed Solidity Lineage Manifest

**Purpose:** provide explicit, auditable leakage groups when separate Solidity samples share a meaningful source lineage or a local dependency that would make train/test separation misleading.

The inventory utility already groups:
- compiler-version variants with the same version-independent scenario path;
- exact source clones with the same SHA-256.

Use this optional manifest for relationships that cannot be derived safely from file paths or exact hashes, such as:
- two separately named samples copied from the same upstream contract family;
- labelled contracts that import the same local helper/library and therefore expose shared implementation details;
- hand-curated variants derived from one common original file.

## Format

The top-level object must contain:
- `schema_version`: exactly `"1.0"`;
- `dataset_id`: exactly the identifier passed to the inventory command;
- `lineage_groups`: an array of reviewed groups.

Each group requires:
- `lineage_id`: stable, unique identifier;
- `reason`: concise explanation of the evidence and why the samples must not cross splits;
- `source_files`: at least two exact labelled-sample paths relative to the dataset root.

See `LINEAGE_MANIFEST_TEMPLATE.json`.

## Safety rules

1. Only paths that occur in the labelled sample inventory are accepted. An auxiliary/helper Solidity file is not a labelled sample and must not be added as if it were one.
2. To group consumers of a shared helper, list the consuming labelled sample files together under one reviewed lineage group. The imported helper is already tracked separately with its own SHA-256 and SPDX declaration.
3. Groups are transitive: if one sample appears in more than one reviewed lineage group, all connected samples become one leakage group.
4. A lineage group may intentionally contain both reentrant and safe-under-policy labels. The splitter keeps the whole mixed-label group in one split and balances group/sample coverage for both classes.
5. A duplicate source or compiler-version group with contradictory filename labels is still a hard error. A lineage map cannot override that conflict.
6. Unknown paths, duplicate group identifiers, duplicate paths within one group, missing reasons, and a mismatched dataset ID are rejected.
7. The exact manifest bytes are SHA-256 hashed and recorded in both `audit_summary.json` and `group_split_manifest.json`. Change the manifest and rerun the split; never edit assignments after looking at held-out test results.
8. The map is a reviewer assertion, not automatic proof of common ancestry. Keep the source URLs, commit IDs, import evidence, and rationale in the research notes.

## Command

```bash
python -m eval.audit_solidity_corpus \
  --dataset-root /path/to/dataset \
  --dataset-id example-solidity-corpus-v1 \
  --lineage-manifest docs/research/my-reviewed-lineage.json \
  --output-dir artifacts/dataset-audit/example
```

Omitting `--lineage-manifest` retains the deterministic path/hash-only grouping. Licence and label admission flags remain false regardless of whether a lineage file is supplied.
