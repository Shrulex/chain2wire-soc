# Track B external validation runbook

**Status: handoff package. This document does not claim that any external review, dataset admission or experiment has occurred.**

This runbook coordinates the already-frozen R1 and R2 protocols. It does not replace them, alter thresholds, create labels, or authorize analysis before admission.

## Non-negotiable evidence rules

- Keep R1 SynthChain v4 **NOT_ADMITTED** until independent lineage review and publisher/custodian timestamp-semantics confirmation are recorded.
- Keep R2 **BLOCKED_EXTERNAL / NOT_ADMITTED** until genuinely independent execution groups, blinded independent labels, disagreement adjudication and custodian attestation are complete.
- R2 inferential scoring requires at least **10 independent malicious and 10 independent benign test groups**. The confirmatory target remains 20+ per class plus prospective power analysis.
- Do not treat a new seed, retry, restart, parameter change, duplicate archive, fork or repeated fixture as a new independent group.
- Unknown is not benign. Unmatched SynthChain telemetry is not benign.
- Never show reviewers predictions, scores, graph/tabular results, verifier verdicts or provenance-match outputs.
- Do not use synthetic fixtures or CI-generated packets as external evidence.
- Preserve R3 negative ICJ and R4 negative TTA results. TTA remains disabled for LIVE scoring.

## R1: SynthChain lineage review

### Materials to distribute

1. Pin the exact repository commit and R1 protocol hash before review.
2. Retrieve the R1 reviewer-specific CSVs and packet manifest from the CI artifact linked in `docs/research/R1_TIMESTAMP_SEMANTICS_SENSITIVITY_2026-12-30.md` / the latest R1 workflow.
3. Send Reviewer 1 only the Reviewer 1 file; send Reviewer 2 only the Reviewer 2 file. Never send the combined file or the other reviewer's completed decisions.
4. Provide the pinned public SynthChain v4 archive reference and SHA-256 from the R1 protocol. Reviewers must independently verify each proposed locator against source bytes.
5. Keep all model/detector outputs and graph/tabular arm outputs withheld.


### Exact current R1 packet

Use workflow [#52776958182](https://github.com/Shrulex/chain2wire-soc/actions/runs/52776958182), artifact [#18251906308](https://github.com/Shrulex/chain2wire-soc/actions/runs/52776958182/artifacts/18251906308). Artifact ZIP SHA-256: `5cdadd9d69ee831743c61e2bb8322b22eccef01449301a1b7a44acae04f0d903`.

Expected reviewer file hashes:
- Reviewer 1: `6abffc376af66ac4ae24c2f1b43fd6a5836bcf430dd33915e7382aacaf8f4e7e`
- Reviewer 2: `e6493d6f08bffb7516a2257204e8b0aeb493b967de0a2e8bfec28f794c7b4c19`

Verify each downloaded file against its expected hash before distribution. If the artifact or file hash differs, stop and inspect the workflow manifest; do not silently replace the pinned packet. The source archive SHA-256 is `b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893`.

### Reviewer task

For each row, preserve `blind_sample_id` and all source locator/hash fields unchanged. Fill only the assigned reviewer verdict field and review notes.

- `VERIFY_PROPOSED_LINK`: decide whether the proposed raw member/one-indexed line is an exact, unique match to the step event.
- `REVIEW_AMBIGUOUS_CANDIDATES`: inspect every listed candidate locator; do not choose one merely because it is plausible.
- `LOCATE_OR_EXPLAIN_UNRESOLVED`: report whether an exact source row can be located from available evidence; if not, state what field/crosswalk is missing.

Use these verdicts consistently: `CONFIRMED_EXACT`, `INCORRECT_LINK`, `AMBIGUOUS_MULTIPLE`, `UNRESOLVED`, `INSUFFICIENT_EVIDENCE`. Explain every non-confirmation in notes. Do not infer benign/malicious labels.

### R1 completion gate

- Both reviewer files returned independently and their SHA-256 values recorded.
- Reviewer independence/qualifications and conflict declarations confirmed by a custodian.
- Agreement calculated on the common blind sample IDs; report raw agreement and a chance-corrected statistic (Cohen's kappa where applicable), with class counts and limitations.
- Every disagreement and unresolved row retained; a third independent adjudicator records decision, rationale, identity and date.
- Publisher/custodian gives written confirmation of timestamp timezone semantics, including whether naive timestamps are UTC, the serialization precision, and whether the same semantics apply to every source.
- Preserve evidence, source hashes, reviewer files, adjudication, custodian correspondence and protocol/code hashes.
- Reassess each row and the dataset admission decision. Do not promote the 28,910 UTC-policy candidates merely because they are in the sensitivity output.


### R1 reviewer-pair agreement command

After both returned files are frozen and hash-recorded, run:

```bash
python -m eval.validate_r1_lineage_reviews \
  --reviewer-1 path/to/R1_LINEAGE_REVIEWER_1.csv \
  --reviewer-2 path/to/R1_LINEAGE_REVIEWER_2.csv \
  --output artifacts/research/r1-review-agreement.json
```

This reports raw agreement, Cohen's kappa, verdict counts and every disagreement. It deliberately leaves admission at NOT_ADMITTED; a distinct adjudicator and custodian evidence are still required.


### R1 disagreement adjudication

Use `docs/research/R1_LINEAGE_ADJUDICATION_TEMPLATE.csv` for one row per disagreement only. A third person, distinct from both reviewers, must record the two original verdicts, their adjudicated verdict, rationale, evidence reference and UTC date. Do not adjudicate agreements or erase unresolved outcomes.

Validate the adjudication against the two frozen reviewer files:

```bash
python -m eval.validate_r1_adjudication \
  --reviewer-1 path/to/R1_LINEAGE_REVIEWER_1.csv \
  --reviewer-2 path/to/R1_LINEAGE_REVIEWER_2.csv \
  --adjudication docs/research/R1_LINEAGE_ADJUDICATION_TEMPLATE.csv \
  --reviewer-1-id reviewer-1-pseudonym \
  --reviewer-2-id reviewer-2-pseudonym \
  --output artifacts/research/r1-adjudication-validation.json
```

The validator checks that every disagreement is adjudicated exactly once by a third ID and that original decisions are preserved. It does not authenticate people or verify the cited source evidence; custodian confirmation remains mandatory.

### R2 separate reviewer templates and agreement command

Use the repository's existing header-only templates:
- `docs/research/R2_REVIEWER_1_INDEPENDENT_TEMPLATE.csv`
- `docs/research/R2_REVIEWER_2_INDEPENDENT_TEMPLATE.csv`

Populate the same frozen case metadata in each file, but only the named reviewer's ID and label. Send each file separately. After both are returned, run:

```bash
python -m eval.validate_r2_reviewer_pair \
  --reviewer-1 path/to/R2_REVIEWER_1_RETURNED.csv \
  --reviewer-2 path/to/R2_REVIEWER_2_RETURNED.csv \
  --output artifacts/research/r2-review-agreement.json
```

The pair validator checks exact group-set and metadata equality, distinct reviewer IDs, labels, agreement and disagreements. It does not create the merged adjudication intake. A custodian/coordinator must create `R2_INDEPENDENT_ADJUDICATION_TEMPLATE.csv` only after both submissions are hash-frozen, with a third adjudicator's decision and rationale for each disagreement. Then run the existing `eval.validate_r2_adjudication_intake` and, only after real custodian approval, `eval.score_r2_verifier_ablation`.

## R2: independent execution corpus

### Minimum collection

The test split must contain at least 10 independent malicious execution groups and 10 independent benign execution groups after unknowns and inadmissible cases are excluded. Prefer 20+ per class and a prospective power analysis before confirmatory claims.

Each execution group must have:
- a distinct source case and mechanism, not a rerun of an existing case;
- source URI, source licence/rights, source SHA-256;
- execution manifest SHA-256 and environment/tool/version details;
- label evidence independent of the verifier and model features;
- a documented reason for the malicious/benign label;
- a frozen group-disjoint split assignment.

One CSV row is one execution group. The existing intake validator intentionally rejects duplicate group IDs, case IDs, source hashes and execution-manifest hashes. If multiple executions belong to one source case, they remain one group; do not create additional rows to inflate n.

### Blinded review and adjudication

1. Freeze the protocol and candidate case metadata before revealing any model/verifier output.
2. Give identical case evidence to two reviewers in separate files, each containing only that reviewer's label field.
3. Reviewers independently label `malicious`, `benign` or `unknown`; they must not see predictions, provenance matches, verifier results or the other reviewer's labels.
4. Freeze and hash both submissions before combining them.
5. A third reviewer, distinct from both, adjudicates every disagreement and records rationale. Preserve unknown where evidence is insufficient.
6. A custodian verifies reviewer independence, source rights, execution-group distinctness, label evidence non-circularity and split freeze.
7. Only after the attestation is complete may the frozen test predictions be scored.

### Existing R2 commands

Metadata intake (does not admit the dataset):
```bash
python -m eval.validate_r2_adjudication_intake \
  --csv docs/research/R2_INDEPENDENT_ADJUDICATION_TEMPLATE.csv \
  --protocol docs/research/R2_INDEPENDENT_ADJUDICATION_PROTOCOL.md
```

Scoring (requires a real custodian attestation bound to exact hashes and predictions):
```bash
python -m eval.score_r2_verifier_ablation \
  --intake docs/research/R2_INDEPENDENT_ADJUDICATION_TEMPLATE.csv \
  --protocol docs/research/R2_INDEPENDENT_ADJUDICATION_PROTOCOL.md \
  --attestation path/to/independent-custodian-attestation.json \
  --predictions path/to/frozen-test-predictions.csv \
  --output artifacts/research/r2-scoring-report.json
```

The scorer fails closed below 10 independent test groups per class. Never lower this threshold to accommodate a small corpus.

## Evidence custody and privacy

- Keep names/contact details off the public repository. Use pseudonymous reviewer/custodian IDs in research records; retain the identity mapping with the responsible institution/custodian.
- Store completed reviewer files and private correspondence in access-controlled storage. Publish only what participants and licences permit.
- Record UTC timestamps, SHA-256, protocol version, commit SHA, source URI/licence and custody transfer.
- Do not commit raw telemetry, secrets, private correspondence, personal data or restricted datasets to GitHub.
- The repository can contain blank templates, schemas, public protocol text and redacted evidence manifests.

## Exact external inputs still required

| Participant | Required return |
|---|---|
| R1 Reviewer 1 | Completed Reviewer 1 CSV, signed/dated or custodian-authenticated reviewer declaration, qualifications/conflict statement |
| R1 Reviewer 2 | Separate completed Reviewer 2 CSV and equivalent declaration |
| R1 publisher/custodian | Written timestamp semantics, source crosswalk clarification if available, archive/version confirmation and attestation of reviewer independence |
| R2 independent source providers | Distinct source cases and execution records with licence, hashes, manifests and independent label evidence |
| R2 Reviewer 1 and 2 | Separate blinded label files and reviewer declarations |
| R2 third adjudicator | Disagreement decisions, rationale and declaration of independence |
| R2 custodian | Completed attestation JSON bound to exact protocol/intake hashes, plus supporting provenance/rights evidence |

## Stop conditions

Stop and mark evidence inadmissible if source rights are unclear, hashes mismatch, reviewer blinding is broken, group independence cannot be demonstrated, label evidence is circular, reviewer identity conflicts, timestamp semantics are unsupported, or a required class falls below the minimum. Report the limitation; do not repair it by inference.
