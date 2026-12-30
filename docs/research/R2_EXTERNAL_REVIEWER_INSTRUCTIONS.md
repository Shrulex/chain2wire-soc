# R2 independent reviewer instructions

**Scope:** assign ground-truth labels to independently sourced execution groups. This is not an evaluation of the Chain2Wire verifier and must not be influenced by its output.

## Independence and blinding

You must not have developed the verifier or its scoring/feature pipeline. Declare expertise and conflicts before review. Do not inspect predictions, verifier verdicts, provenance-match results, graph/tabular outputs, model scores, or the other reviewer's decisions. Each reviewer receives a separate file containing only their own label field. Do not coordinate decisions with the other reviewer.

## Unit of review

One row is one independently sourced execution group. Repeated runs, seeds, retries, restarts, parameter changes, or multiple executions of one source case do not create new groups. Review the source case and its execution evidence as one unit.

## Allowed labels

- `malicious`: independent evidence establishes malicious/exploit behavior under the frozen definition.
- `benign`: independent evidence establishes benign behavior under the frozen definition; absence of a finding or a verifier miss is not evidence of benign behavior.
- `unknown`: evidence is insufficient, contradictory, or does not support either binary label.

For every label, cite the supplied independent evidence reference and explain the basis. Do not use verifier output, Foundry invariant results, strace-derived verifier features, sinkhole byte counters or other model features as label evidence. Preserve unknown when uncertain.

## Review process

1. Read the frozen protocol and record its SHA-256.
2. Confirm the source/evidence references and hashes provided for each case.
3. Independently label every case in your assigned reviewer file.
4. Do not change case IDs, group IDs, source hashes, evidence hashes, protocol ID or split metadata.
5. Return the completed file only to the designated coordinator/custodian.
6. Provide a separate declaration containing pseudonymous reviewer ID, date, expertise, conflict statement, confirmation you did not build the verifier, and confirmation that predictions and the other reviewer's labels were withheld.

A distinct third adjudicator will resolve disagreements after both reviewer files have been frozen and hashed. Unknown cases remain unknown unless the adjudicator has sufficient independent evidence.

## Research admission boundary

The confirmatory test requires at least 10 genuinely independent malicious and 10 genuinely independent benign execution groups in the frozen test split after unknown/inadmissible cases are excluded. The target remains 20+ per class and a prospective power analysis. A passing metadata validator does not authenticate reviewer identity, prove independent evidence, establish source rights, or admit the dataset. Only the independent custodian can attest those matters.