# R2 independent ground-truth adjudication protocol

**Purpose:** prepare a non-circular, group-disjoint runtime execution corpus for the deterministic verifier ablation. This protocol is an intake specification, not evidence that labels or reviewers have been supplied.

## Pre-registration (before any model/verifier output is inspected)

Freeze and hash:
1. Research question, unit of analysis, malicious/benign definitions and exclusions.
2. Source inclusion criteria, public source licence/use rights, and the independent evidence types accepted for labels.
3. Execution environment, exploit/benign scenario procedure, tool versions, timeouts and evidence retention.
4. Independent execution-group definition and at least 10 independently sourced test groups per class as a hard floor for inferential scoring; target 20 or more per class and complete a prospective power analysis before confirmatory evaluation. Cohorts below 10 groups in either class are not scored for inferential metrics or bootstrap confidence intervals.
5. Group-disjoint train/validation/test assignment and split-manifest hash.
6. Primary metrics, threshold-selection rule, paired comparison, bootstrap unit and number of resamples.
7. Reviewer blinding, disagreement handling and conflict-of-interest policy.

The final test groups and labels are frozen before model fitting or threshold selection. The test set is evaluated once.

## Independent execution group

One row in `R2_INDEPENDENT_ADJUDICATION_TEMPLATE.csv` represents one independently sourced case/execution group. A new run ID, seed, retry, container restart or parameter change on the same source fixture does **not** create a new independent group. Distinct groups require distinct source cases and independently documented exploit/benign mechanisms. Record source and execution-manifest SHA-256 values.

## Ground-truth procedure

- Two reviewers independently assign `malicious`, `benign` or `unknown` using source-level evidence, a public vulnerability record, an independent security audit or a separately specified exploit/benign behaviour.
- Reviewers must be blinded to verifier verdicts, model scores, provenance-match results and the predictions being compared.
- The label evidence must not be the verifier's own Foundry invariant result, strace trace, sinkhole byte counter or any derived verifier feature.
- If reviewers disagree, a third adjudicator records the final label and rationale. Unknown/ambiguous cases remain unknown and are excluded from binary performance metrics, but their count and reason are reported.
- Reviewer IDs may be pseudonymous, but the independent custodian must be able to attest that the reviewers are distinct and qualified. Do not publish personal contact details.

## Independent reviewer intake files

Do not circulate a single CSV containing both reviewer verdict columns. Once case metadata and label evidence are frozen, prepare identical case rows in the two separate header-only templates:

- `R2_REVIEWER_1_INDEPENDENT_TEMPLATE.csv` — reviewer 1 identity and label only.
- `R2_REVIEWER_2_INDEPENDENT_TEMPLATE.csv` — reviewer 2 identity and label only.

Send each file only to its named reviewer. Both files must contain the same case IDs, source hashes, evidence references and protocol hash, but neither reviewer may see the other's verdicts. Keep verifier predictions, provenance-match results and model scores withheld. Only after both files are returned and frozen may a custodian combine them into `R2_INDEPENDENT_ADJUDICATION_TEMPLATE.csv`, compute consensus, and request a third adjudicator for disagreements. The merged intake validator remains a metadata check; it cannot prove reviewer independence or authenticate identities.

## Evaluation protocol

1. Freeze group-disjoint train/validation/test assignment before fitting.
2. Train/fit transforms only on train groups; select model/checkpoint/threshold on validation groups only.
3. Evaluate score-only, provenance-only, verifier-only and combined arms on exactly the same untouched test groups.
4. Report per-group and per-class counts, confusion matrices, precision, recall, FPR, F1 and calibration/abstention.
5. Bootstrap **execution groups**, not repeated runs or individual events. Use a class-stratified group bootstrap with replacement, preserving the observed number of malicious and benign test groups in each resample. For paired arm comparisons, draw one resampled group set and reuse it unchanged for every arm; report the distribution of metric differences. Record the seed, resample count and class-group counts. This clarification is frozen before any R2 intake has been admitted or scored.
6. Publish false-positive/false-negative examples with source hashes and reviewer rationale, while respecting source licences and privacy.
7. Report all exclusions, missing labels, disagreement rates and any protocol deviations.

## Intake columns

See `R2_INDEPENDENT_ADJUDICATION_TEMPLATE.csv`. The CSV deliberately contains only a header until independent reviewers supply real adjudications. Do not fill it with synthetic labels or inferred labels from verifier output.

## Admission decision

The corpus is admissible only after an independent reviewer/custodian attests to source rights, distinct source cases, reviewer blinding, non-circular label evidence and the frozen split. If these conditions are not met, the correct result is **R2 not evaluated**, not a positive or negative verifier accuracy estimate.
