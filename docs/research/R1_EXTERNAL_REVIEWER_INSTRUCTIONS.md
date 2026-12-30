# R1 SynthChain lineage review — independent reviewer instructions

**For external reviewers.** This is a review of event-to-source-record lineage only. It is not a detector-performance assessment and does not ask you to infer benign or malicious labels.

## Independence and confidentiality

You must not have developed the matching algorithm or selected its candidate links. Declare relevant collaboration, authorship, financial or supervisory conflicts before beginning. Do not discuss decisions with the other reviewer. Do not seek or inspect model predictions, detector scores, graph/tabular outputs or the other reviewer's file. Use only the pinned archive and supplied evidence references. Do not modify source locator, row hash or blind ID fields.

## Review unit and decisions

Each CSV row has a stable `blind_sample_id`, a hash of the step-event row, a source archive member and one or more proposed raw-line locators.

Complete only the verdict column assigned to you and `review_notes`.

| Verdict | Meaning |
|---|---|
| `CONFIRMED_EXACT` | The cited raw record is an exact, unique source-record match under the documented source schema and precision. |
| `INCORRECT_LINK` | The proposed locator is contradicted by the source bytes or does not match the step event. |
| `AMBIGUOUS_MULTIPLE` | Two or more raw records remain plausible; no unique link can be defended. |
| `UNRESOLVED` | No exact raw record can be established from the available archive and fields. |
| `INSUFFICIENT_EVIDENCE` | The source schema, crosswalk or evidence needed to decide is absent. |

For `CONFIRMED_EXACT`, identify the exact member and one-indexed physical line in notes and state which distinguishing fields agree. Timestamp-only, host-only, user-only or endpoint-only similarity is not sufficient. Do not round timestamps. Do not assume timezone conversion unless the protocol and publisher evidence explicitly authorize it.

For ambiguous rows, inspect every supplied candidate locator. For unresolved rows, state what additional publisher crosswalk or field would be needed. Do not turn unresolved or unmatched rows into negative/benign labels.

## Submission

Return the original CSV with only your assigned verdict column and notes completed. Preserve all other columns exactly. Include a separate declaration with:
- pseudonymous reviewer ID;
- date and protocol hash reviewed;
- confirmation you did not build the method;
- relevant expertise and conflict-of-interest statement;
- confirmation you did not see model outputs or the other reviewer's decisions;
- signature or institutional/custodian authentication.

Do not email the other reviewer. Send your file only to the designated coordinator/custodian. Your individual file will be hash-frozen before any cross-review comparison.

## What happens next

The coordinator will calculate agreement on common blind IDs and prepare a disagreement list. A distinct third adjudicator may resolve disagreements. Your review does not itself admit the dataset. Final admission requires the two independent reviews, adjudication where necessary, and publisher/custodian confirmation of timestamp semantics and source provenance.
