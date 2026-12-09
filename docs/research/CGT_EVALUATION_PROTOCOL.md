# CGT eThor Reentrancy Label Audit

<badge>Audit-only — not approved for model training</badge>

## Source snapshot

- Upstream repository: https://github.com/gsalzer/cgt
- Pinned repository commit inspected: \`f8cd72cf7fbbfebc809c454667eee271706a4b2b\`
- Metadata: \`consolidated.csv\`
- Candidate filter: \`dataset=eThor\`, \`property=reentrancy\`, \`swc=107\`

## Source inventory

A metadata inventory of the pinned CSV contained 702 matching assessment rows. Grouping by the upstream normalized source fingerprint \`fp_sol2\` yielded 596 unique source groups: 172 positive and 424 negative labels, with no conflicting labels inside that selected dataset/property grouping. This is a count of labels in the CSV; it does not validate the labels or establish imported graph counts.

The CGT repository describes its collection as consolidating weakness datasets whose classifications were manually made by the original authors. Its paper also documents label-quality problems in the eThor reentrancy/SWC-107 data: 166 problematic/incorrect classifications were identified during manual review. This is large enough to invalidate an uncritical use of the subset as primary ground truth. The paper's manual review finding takes precedence over the superficially balanced label counts.

## Decision

**Do not train, validate, or report performance using the eThor reentrancy/SWC-107 labels as supplied.** Do not set \`labels_verified=true\`. Do not use the current 172/424 counts as evidence of a valid class distribution.

The subset may be retained for an explicit label-noise audit only. A future correction would require mapping the affected source IDs to the paper's manual review outcomes, verifying each correction against the original contract and property definition, and creating a new versioned label file with an immutable audit trail. This repository branch does not implement that correction.

The code work moved forward in a dataset-agnostic direction: a graph-level contract dataset loader, mean-pooled graph head, and trainer can consume a future reviewed graph-level dataset. The eThor-specific importer was removed from the candidate change set.

## Other source candidates

- **ReentrancyStudy-Data:** a separate repository advertises a large reentrancy corpus with a \`true_positive\` field and a human-review workflow. Its exact label semantics, negative-class meaning, source mapping, per-contract license terms, and a practical small sampling strategy still require direct audit. It is not approved yet.
- **SmartBugs Curated:** useful for source-line localization because vulnerable lines are annotated, but it is not a balanced benign/malicious corpus. Unannotated nodes are weak negatives only.
- **CVE Smart Contracts:** contains CVE-linked contract/function claims and location metadata, but its maintainers explicitly caution that the vulnerability claims are not independently verified. Treat it as exploratory evidence until adjudicated.
- **SolidiFI / controlled mutation sets:** potentially useful for known-by-construction positive/negative pairs, but the exact mutation provenance, base-contract status, and source licensing must be recorded.

## Licensing

The CGT repository says its MIT license covers repository Python/SQL code; the underlying smart-contract sources retain their original licenses. No blanket MIT permission applies to contracts or derived graph snippets. A per-source license audit is required before training for a publishable study or redistributing source-derived artifacts.

## Research status

No CGT contracts were imported into the project working environment, no model was trained on the eThor labels, no checkpoint was produced, and no performance metric was calculated. The M7 public binary benchmark remains unselected.
