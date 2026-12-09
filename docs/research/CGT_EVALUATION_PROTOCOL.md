# CGT eThor Reentrancy Benchmark Protocol

**Status:** importer and graph-level classifier support are implemented on a feature branch. The upstream source metadata has been inspected, but the local graph dataset has not yet been generated, the source licenses have not been audited, and no model has been trained.

## Source and pinned release

- Repository: https://github.com/gsalzer/cgt
- Pinned repository commit: \`f8cd72cf7fbbfebc809c454667eee271706a4b2b\`
- Main metadata file: \`consolidated.csv\`
- Git blob SHA for that file at the pinned repository tree: \`3447d7f4182b54754901c3dd7f42ee0c069abe10\` (Git object SHA, not SHA-256)
- Source contracts: \`source/<fp_sol>.sol\`
- The CSV uses semicolon-separated rows and includes dataset, property, property_holds, source fingerprints, SWC and DASP category fields.

CGT combines previously published smart-contract benchmark sets whose labels were manually classified by their respective authors. Its maintainers describe consolidating the data, resolving inconsistencies and duplicates, and providing a manually verified result for whether a contract exemplifies a specific weakness. This is stronger than treating unannotated code as secure, but it does not make all properties interchangeable: the repository explicitly states that a property name is unique within a dataset and that different datasets may use the same name for diverging properties.

## Locked task: one source dataset and one property

The importer deliberately selects only:

- \`dataset = eThor\`
- \`property = reentrancy\`
- \`swc = 107\` (Reentrancy)
- \`dasp = 1\`
- \`property_holds = t\` → positive; \`f\` → negative

This avoids silently mixing semantics from Zeus, eThor, CodeSmells, Doublade, and other consolidated sources. Source inventory of the pinned CSV found 702 matching assessment rows. After grouping on \`fp_sol2\` (the upstream fingerprint that removes whitespace, comments and Solidity pragma lines), there are 596 normalized source groups: 172 positive and 424 negative, with no conflicting labels inside this selected eThor/property subset. The CSV rows without both source fingerprints are excluded. These are source-inventory counts, not imported graph counts: missing source files or parser errors can reduce the final graph dataset, and the importer records the actual output.

The source group is the leakage-control unit. A group may never appear in multiple splits. The importer uses label-stratified, deterministic 70/15/15 train/validation/test assignment, with seed 42 by default. The exact split manifest and graph JSONL are hashed. \`fp_sol2\` catches variants that differ only by whitespace/comments/pragma, but cannot guarantee detection of every semantic clone or fork; run a near-duplicate review before publication.

## Graph-level model task

This subset provides contract/property-level labels, not source-line locations. The code adds a separate mean-pooling graph head to the heterogeneous R-GCN + relation-specific GATv2 encoder:

- Existing syntax-node head remains for vulnerability localization.
- New graph head mean-pools syntax-node embeddings and predicts whether the selected eThor reentrancy property holds.
- Training uses only the train split, class-weighted binary cross entropy, and validation average precision for checkpoint selection.
- The trainer exports prediction rows for train/validation/test, including dataset hash and group ID.
- It deliberately does not compute test metrics. Run \`eval.benchmark\` afterwards to choose a threshold on validation and evaluate the fixed threshold on test once.

The graph-level task is an additional task head, not evidence that all smart-contract vulnerabilities can be detected by one binary contract label. The result applies to this selected property, upstream dataset, and split protocol.

## License and label controls

The CGT repository states:
- Its MIT license applies to the repository's Python and SQL code.
- Original benchmark sets retain their original licenses.
- Contracts in \`source\` (largely sourced from Etherscan, directly or through original datasets) retain their source licenses.

Therefore no blanket MIT license applies to the Solidity contracts or derived graph JSONL. The importer writes graph snippets only to a local artifact path ignored by Git, and marks \`license_verified=false\`. A per-source license audit is mandatory before redistribution or publication. It also marks \`labels_verified=false\` until the eThor property mapping and the interpretation of \`property_holds\` are reviewed against the original benchmark's documentation.

The benchmark evaluator refuses to run unless a separate manifest explicitly records both \`license_verified=true\` and \`labels_verified=true\`, and binds each prediction to the SHA-256 of the exact graph JSONL. Do not flip these flags merely to make a command pass.

## Commands

Clone the pinned upstream data repository on a free cloud session or other approved environment:

    git clone https://github.com/gsalzer/cgt.git
    cd cgt
    git checkout f8cd72cf7fbbfebc809c454667eee271706a4b2b

Install the graph dependencies and run the importer from the Chain2Wire-SOC repository:

    python -m pip install -e ".[dev,graph]"
    python -m eval.import_cgt_ethor_reentrancy --source-root /path/to/cgt --output artifacts/datasets/cgt-ethor-reentrancy-swc107.jsonl --seed 42

The importer writes a sidecar manifest that records source and dataset hashes, actual imported counts, conflicts, missing sources, parser errors, and split/class counts. Inspect it before training.

Training requires the optional \`gnn\` dependency set:

    python -m pip install -e ".[gnn]"
    python -m services.graph_ml.train_contract_gnn --dataset artifacts/datasets/cgt-ethor-reentrancy-swc107.jsonl --source-commit <chain2wire-git-sha> --seed 42

The training script writes a checkpoint, training history and prediction JSONL. It does not report held-out test metrics.

After the per-source license and label reviews, create a separate reviewed manifest with the exact \`dataset_sha256\` from the importer sidecar and use:

    python -m eval.benchmark --predictions artifacts/graph-ml/cgt-ethor-swc107.predictions.jsonl --manifest artifacts/datasets/cgt-ethor-reviewed-manifest.json --source-commit <chain2wire-git-sha> --target-recall 0.90 --bootstrap 1000 --seed 42

No public model metric or performance claim is available until all those steps have run successfully and the raw artifacts have been preserved.
