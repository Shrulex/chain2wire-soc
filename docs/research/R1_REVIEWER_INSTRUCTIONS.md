# R1 blinded reviewer instructions and submission validation

## Purpose and admission boundary

This handoff asks two independent reviewers to verify a deterministic sample of publisher step-event to raw-record candidate links from the pinned SynthChain v4 archive. It is a lineage review only. It does not create benign labels, establish detector performance, or admit R1 for the paired graph/tabular experiment.

Pinned archive SHA-256:

`b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893`

The custodian must provide both reviewers access to the same immutable archive and the exact artifact generated from the same archive hash.

## Distribution rules

1. Distribute `R1_LINEAGE_REVIEWER_1.csv` only to reviewer 1.
2. Distribute `R1_LINEAGE_REVIEWER_2.csv` only to reviewer 2.
3. Never send the combined `R1_LINEAGE_BLINDED_REVIEW.csv` to either reviewer. It is custodian-only and contains both verdict fields.
4. The two reviewer files have the same blind sample IDs and row identities, but each contains only that reviewer's verdict column.
5. Reviewers must not see model predictions, verifier scores, graph/tabular arm outputs, or the other reviewer's work.
6. Do not alter `blind_sample_id`, task, step-file, step-row, event hash, source-member, or proposed-line fields.

## Allowed verdicts

For `VERIFY_PROPOSED_LINK` rows:

- `VERIFIED_UNIQUE`: one exact raw archive line is verified.
- `NOT_VERIFIED`: the proposed line does not match the step event.
- `AMBIGUOUS_MULTIPLE`: more than one raw line remains plausible.
- `UNABLE_TO_REVIEW`: no defensible decision can be made.

For `LOCATE_OR_EXPLAIN_UNRESOLVED` rows:

- `VERIFIED_UNIQUE`: an exact unique raw line was recovered.
- `AMBIGUOUS_MULTIPLE`: multiple raw lines remain plausible.
- `NO_MATCH`: no exact raw line could be located.
- `INSUFFICIENT_FIELDS`: the available fields do not uniquely identify a raw line.
- `UNSUPPORTED_FORMAT`: the source format cannot be reliably inspected.
- `UNABLE_TO_REVIEW`: no defensible decision can be made.

For `VERIFIED_UNIQUE`, fill all three fields:

- `verified_source_archive_member`
- `verified_raw_line_number_1_indexed`
- `verified_raw_line_sha256`

The SHA-256 must be computed over the exact physical line bytes in the pinned archive, including the line ending. For every other verdict, leave all three verified-line fields blank and explain the decision in `review_notes`. Notes are required for all non-`VERIFIED_UNIQUE` verdicts.

## Validation after both submissions return

Keep the original custodian packet and the two completed reviewer files unchanged. Run:

```bash
python -m eval.validate_synthchain_lineage_review \
  --template R1_LINEAGE_BLINDED_REVIEW.csv \
  --reviewer-1 R1_LINEAGE_REVIEWER_1_COMPLETED.csv \
  --reviewer-2 R1_LINEAGE_REVIEWER_2_COMPLETED.csv \
  --archive SynthChain-CCS26-AE.zip \
  --output R1_REVIEW_VALIDATION_REPORT.json
```

The validator checks the sample-ID set, identity fields, verdict/task compatibility, reviewer separation, required evidence fields, and every claimed verified raw-line hash against the exact archive member and physical line. It reports reviewer agreement and Cohen's kappa by task, and lists disagreements for third-party adjudication.

A successful validator run is not an admission decision. The custodian must adjudicate disagreements, retain unknown outcomes as unknown, obtain publisher/custodian confirmation for unresolved source semantics, and then rerun the pre-registered R1 analysis gate. No detection metric or graph lift may be claimed before those conditions are met.
