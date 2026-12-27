# R2 independent adjudication: scoring and custodian handoff

**State: READY FOR INDEPENDENT INTAKE; no human labels have been supplied or admitted.**

The intake validator checks row completeness and consistency. It does not authenticate reviewers, verify source bytes/licences, or establish independent adjudication. The scoring script adds a fail-closed boundary: it refuses to calculate verifier metrics unless an independent custodian supplies an attestation bound to the exact protocol and intake file hashes.

## Required sequence

1. Freeze and hash `R2_INDEPENDENT_ADJUDICATION_PROTOCOL.md` before model/verifier outputs are inspected.
2. Independent custodians source distinct vulnerable and benign cases. Repeated seeds, retries, restarts or parameter changes on one source case do not count as independent execution groups.
3. Two reviewers independently assign `malicious`, `benign` or `unknown`, blinded to verifier/model outputs. A distinct third adjudicator resolves disagreement. Label evidence must not derive from verifier outputs.
4. Complete `R2_INDEPENDENT_ADJUDICATION_TEMPLATE.csv`; preserve `unknown` when evidence is ambiguous.
5. Run metadata validation:
   ```bash
   python -m eval.validate_r2_adjudication_intake \
     --csv docs/research/R2_INDEPENDENT_ADJUDICATION_TEMPLATE.csv \
     --protocol docs/research/R2_INDEPENDENT_ADJUDICATION_PROTOCOL.md
   ```
6. An independent custodian reviews source rights, execution-group independence, reviewer separation and label evidence, then creates a custodian attestation using `R2_CUSTODIAN_ATTESTATION_TEMPLATE.json`. Fill the exact SHA-256 values for the frozen protocol and completed intake. Set attestation booleans to true only after those checks. The pseudonymous `custodian_id` must be traceable to the responsible custodian outside this repository.
7. Produce one prediction per test execution group and per arm using the exact CSV header:
   `execution_group_id,arm,prediction`
   Allowed arms: `score_only`, `provenance_only_plus_score`, `deterministic_verification_only`, `provenance_plus_deterministic_verification`. Prediction is exactly `0` or `1`. Do not include train/validation predictions in the scoring file.
8. Score:
   ```bash
   python -m eval.score_r2_verifier_ablation \
     --intake docs/research/R2_INDEPENDENT_ADJUDICATION_TEMPLATE.csv \
     --protocol docs/research/R2_INDEPENDENT_ADJUDICATION_PROTOCOL.md \
     --attestation path/to/independent-custodian-attestation.json \
     --predictions path/to/frozen-test-predictions.csv \
     --output artifacts/research/r2-scoring-report.json
   ```

## Scoring contract

- The prediction groups must exactly equal the frozen test groups, with exactly one prediction for each of the four arms.
- Only independently admitted `malicious` and `benign` test groups enter binary metrics. `unknown` groups are listed and excluded; they are never coerced to benign.
- Both binary classes must be present in the test split.
- Reported metrics: macro-F1, precision, recall, FPR and accuracy per arm. Metrics with an undefined denominator are null.
- 95% percentile intervals use a deterministic execution-group bootstrap. Every arm uses the same resampled groups; the report includes the paired combined-minus-score-only macro-F1 difference interval.
- Hashes of protocol, intake and prediction files are recorded in the result.
- The script does not authenticate the custodian or prove their assertions. The attestation is an explicit external trust boundary, not a digital signature or an automated source-rights check. Independent audit remains necessary.

## Fixture verification

Synthetic tests deliberately use `FIXTURE_ONLY` rows and attestations. They validate parser, group alignment, bootstrap determinism and unknown handling; they are not research data and must never be used as project labels or results.

```bash
python -m pytest tests/test_r2_adjudication_intake.py tests/test_r2_scoring.py -q
```

Until real independent intake and custodian review are complete, R2 remains **BLOCKED_EXTERNAL / NOT_ADMITTED**. No accuracy claim is supported.
