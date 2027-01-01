# R2 independent custodian execution and intake handoff

**State: READY FOR EXTERNAL CUSTODIAN INTAKE; no independent labels or custodian approval are present.**

This document turns the existing R2 protocol into an actionable collection and transfer checklist. It does not relax the 10-per-class minimum, create execution groups, or treat repository fixtures as independent cases.

## 1. Responsibilities and separation

| Role | Permitted work | Prohibited overlap |
|---|---|---|
| Independent custodian | Source and rights verification, case selection, group identity, split freeze, reviewer identity/separation, hash custody, attestation | Must not build the model/verifier or see model predictions before labels are frozen. |
| Reviewer 1 | Independently label each case from source evidence | Must not see Reviewer 2, predictions, verifier outputs or provenance matches. |
| Reviewer 2 | Independently label the same frozen cases | Same restrictions as Reviewer 1. |
| Third adjudicator | Resolve only disagreements after both reviewer files are separately frozen | Must not be either original reviewer or the model developer. |
| Model/research team | Freeze predictions, supply protocol and validators, run scoring only after admission | Must not select labels, resolve disagreements or self-attest independence. |

## 2. Case admission packet — one row per independent source case

For each candidate case, the custodian must provide:

- Unique `execution_group_id` and `case_id`.
- Public source URI, licence/terms reference, source version and source SHA-256.
- Independent execution-manifest SHA-256 and immutable raw evidence references.
- Environment, OS/container image digest, tool versions, configuration and execution date.
- Mechanism description and reason this is a distinct source case rather than a rerun, fork, retry, seed change or duplicate archive.
- Label evidence independent of the Chain2Wire verifier, model scores, graph edges and predicted outcomes.
- Proposed label: `malicious`, `benign` or `unknown`; unknown must be preserved.
- Pre-registered split assignment and the frozen split-manifest SHA-256.

A new execution of the same source case remains the same group. Forks, repackaged copies, repeated seeds and restarts do not increase independent n.

## 3. Minimum cohort and stop conditions

- Confirmatory test split: at least 10 independent malicious and 10 independent benign groups after exclusions.
- Target: 20+ independent groups per class and a prospective power analysis.
- If either class has fewer than 10 independent groups, do not report inferential metrics or group-bootstrap confidence intervals.
- If label evidence depends on the verifier being evaluated, reject the case for confirmatory scoring.
- If rights, source bytes, group independence or reviewer separation cannot be verified, retain the case as `unknown` or exclude it with a reason.
- Never infer benign from missing telemetry, absence of an alert or absence of a verifier finding.

## 4. Frozen transfer sequence

1. Freeze and hash the R2 protocol, case manifest, split manifest, environment specification and model/verifier code commit.
2. Custodian verifies source rights and group distinctness and assigns blinded case IDs.
3. Provide identical source evidence to two reviewers in separate reviewer-specific CSVs. Each file contains only that reviewer's label field.
4. Reviewers independently choose `malicious`, `benign` or `unknown`, write evidence references and conflict declarations, and return their files separately.
5. Custodian records each returned file SHA-256 and access/receipt time. Do not combine files before both are frozen.
6. Third adjudicator reviews disagreements only, records both original decisions and rationale, and returns a separately hashed adjudication file.
7. Custodian verifies reviewer separation, independent evidence, rights, group uniqueness, frozen split and exact hashes.
8. Custodian completes `R2_CUSTODIAN_ATTESTATION_TEMPLATE.json`. Booleans may be true only when evidence has actually been inspected. This JSON is a declaration, not a cryptographic signature; authenticate it through the institution or custodian channel.
9. Model team freezes one prediction per test group for each of the four registered arms before labels are disclosed.
10. Run the existing intake validator, reviewer-pair validator, adjudication validator and scorer. Preserve all unknowns and exclusions in the output.

## 5. Hash manifest to return

The custodian must return a signed/authenticated manifest containing:

- protocol SHA-256;
- case manifest SHA-256;
- split manifest SHA-256;
- source archive/object hashes;
- execution manifest hashes;
- reviewer 1 and reviewer 2 submission hashes;
- disagreement adjudication hash;
- frozen prediction file hash;
- final attestation hash;
- software commit SHA and validator version.

The custodian must state who had access to each file and confirm the reviewers did not access predictions or each other's submissions before freeze.

## 6. Existing validators and scoring commands

Use the frozen command definitions in `EXTERNAL_VALIDATION_RUNBOOK.md` and `R2_SCORING_AND_CUSTODIAN_HANDOFF.md`:

- `python -m eval.validate_r2_reviewer_pair --reviewer-1 path/to/reviewer-1.csv --reviewer-2 path/to/reviewer-2.csv --output artifacts/research/r2-review-agreement.json`
- `python -m eval.validate_r2_adjudication_intake --csv path/to/frozen-intake.csv --protocol docs/research/R2_INDEPENDENT_ADJUDICATION_PROTOCOL.md --output artifacts/research/r2-intake-validation.json`
- `python -m eval.score_r2_verifier_ablation --help` to inspect the scorer's required intake, protocol, attestation and prediction paths before any scoring attempt.

Run metadata validators before scoring. The scorer must reject missing custodian attestation, mismatched hashes, missing arms, non-test predictions, duplicated groups and underpowered classes.

## 7. What this handoff does not establish

- It does not source any independent cases.
- It does not verify a licence or execute a case.
- It does not authenticate a reviewer or custodian.
- It does not provide malicious/benign labels.
- It does not admit the dataset or establish verifier accuracy.

R2 remains **BLOCKED_EXTERNAL / NOT_ADMITTED** until actual independent execution groups, two blinded reviews, third-party disagreement adjudication, custodian attestation and the required test-group counts are received and validated.
