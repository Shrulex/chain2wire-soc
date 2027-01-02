# R1/R2 independent reviewer and custodian handoff index

**Purpose:** hand off the frozen external-validation protocols and materials to independent reviewers/custodians. This is a coordination index only. No external review, independent label, custodian attestation or dataset admission is claimed.

**Latest repository snapshot — 2 January 2027.** Main is `ec02b28eb751a10737966e71e48b36063e408dd2`. All 17 exact-SHA push-triggered workflows passed. PR #388 remains the open documentation closeout; its previously observed head `fb606f763f5f4879a29cfffd53031bce98a87b8a` passed all four applicable PR workflows, but this documentation refresh requires new-head checks. No reviews or review threads were recorded. The rulesets API returned an empty list; standard branch-protection access returned HTTP 403, so required reviews/checks remain unverified.

PR #388 replaces the stale statement that no push workflows were returned for PR #387's merge SHA: they were returned and are recorded in the README and machine-readable ledger. Do not transfer the earlier `b5b215f` 16/16 matrix to `ec02b28eb751a10737966e71e48b36063e408dd2`.

**R1 proposed first contacts (not confirmed custodians):** public author information identifies Zhuoran Tan (`tzrzhuoran@outlook.com`) and SynthChain co-author/data-curation contributor Wenbo Guo (`wenbo002@e.ntu.edu.sg`). The exact v4 Zenodo page `https://zenodo.org/records/23884315` was not directly retrievable during this audit; verify the version-specific contact and custodian authority from Zenodo metadata before sending. Use the prepared cover message and crosswalk request in `R1_PUBLISHER_CROSSWALK_REQUEST.md`. No request has been sent and neither author is claimed to have accepted custodian responsibility.

**R1:** NOT_ADMITTED until the publisher returns a source-native crosswalk with archive member, physical line/offset, timezone/precision, source parser/version, IOC record mapping, licence and SHA-256; independent review and custodian attestation are mandatory.

**R2:** BLOCKED_EXTERNAL until the custodian provides independent malicious and benign source cases/groups, source/licence evidence and frozen hashes; two independent blinded labels; separate third-party adjudication; and custodian identity/separation attestation. No synthetic labels are being substituted.

No model scores, predictions, ICJ outputs, verifier verdicts or graph/tabular results are to be shared with blinded reviewers.

## Additional closeout handoff artifacts — 1 January 2027

- [R1 publisher/custodian crosswalk request](R1_PUBLISHER_CROSSWALK_REQUEST.md): exact source-line, IOC, timestamp and schema questions. Prepared, not sent or answered.
- [R2 custodian execution and intake handoff](R2_CUSTODIAN_EXECUTION_AND_INTAKE_HANDOFF.md): role separation, independent-group requirements, file-freeze sequence and hash manifest.
- [M5 synthetic ablation status](M5_SYNTHETIC_ABLATION_STATUS_2027-01-01.md): separates synthetic implementation evidence from independent research claims.
- [Graph ablation and paired evaluation protocol](GRAPH_ABLATION_AND_PAIRED_EVALUATION_PROTOCOL.md): matched tabular baseline, typed-edge/node-feature ablations and group-level inference.

## R1 — SynthChain v4 source-lineage review

**State: NOT_ADMITTED / BLOCKED_EXTERNAL.** R1 is a source-lineage and timestamp-semantics admission exercise, not an attack-detection or detector-accuracy benchmark.

### Pinned source and current packet

- Dataset publisher record: [Zenodo 23884315](https://doi.org/10.5281/zenodo.23884315).
- Publisher archive SHA-256: `b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893`.
- Appendix SHA-256: `c902ee217740b22fe269880f4a82540b52da8e3a4383777905eadcaa85daf5260`.
- Timestamp-policy audit workflow [#52776958182](https://github.com/Shrulex/chain2wire-soc/actions/runs/52776958182), artifact [#18251906308](https://github.com/Shrulex/chain2wire-soc/actions/runs/52776958182/artifacts/18251906308).
- Artifact ZIP SHA-256: `5cdadd9d69ee831743c61e2bb8322b22eccef01449301a1b7a44acae04f0d903`.
- Reviewer 1 packet hash: `6abffc376af66ac4ae24c2f1b43fd6a5836bcf430dd33915e7382aacaf8f4e7e`.
- Reviewer 2 packet hash: `e6493d6f08bffb7516a2257204e8b0aeb493b967de0a2e8bfec28f794c7b4c19`.

Verify each downloaded file against its expected hash. If the artifact or per-reviewer file differs, stop and inspect the pinned workflow manifest; do not replace it silently.

### Current lineage limits

The publisher has 82,094 step-event rows but has not supplied an exact event-to-source-record/physical-line crosswalk. The adapter preserves literal IOC-positive source-line references and leaves non-literal, blank and unsupported-offset cases UNKNOWN. The current timestamp sensitivity audit reports 2,623 conservative candidates, 28,910 UTC-normalized candidates and 5,144 ambiguous rows. These are candidate counts, not independent confirmed lineages or attack/benign labels. No unmatched or ambiguous row may be coerced to benign.

### Who receives what

1. Freeze the repository commit, protocol document and packet hashes; record the exact SHA-256 in the intake record.
2. Confirm each reviewer is independent of the matching method author and has declared relevant conflicts.
3. Send Reviewer 1 only their reviewer-specific CSV and the pinned public source archive/reference. Send Reviewer 2 only their own file. Never send a combined file or the other reviewer's decisions.
4. Withhold all model/detector predictions, scores and graph/tabular outputs. Reviewers must use only the supplied source bytes and locator evidence.
5. Each reviewer returns only their assigned verdict column plus notes and a separately signed independence declaration to the designated custodian.
6. The custodian freezes and hashes each return independently, verifies declarations and reviewer separation, records disagreements and produces a signed attestation bound to the exact source archive, protocol, packet and return-file hashes.
7. Preserve unresolved, ambiguous and insufficient-evidence decisions. Dataset admission remains blocked until every mandatory condition in the protocol and custodian gate is verified.

Allowed R1 decisions are `CONFIRMED_EXACT`, `INCORRECT_LINK`, `AMBIGUOUS_MULTIPLE`, `UNRESOLVED` and `INSUFFICIENT_EVIDENCE`. A confirmed match requires the exact archive member and one-indexed physical line with distinguishing source fields; timestamp-only or endpoint-only similarity is insufficient.

### R1 materials in the repository

- [R1 reviewer instructions](R1_EXTERNAL_REVIEWER_INSTRUCTIONS.md)
- [R1 source/lineage protocol](R1_SYNTHCHAIN_V4_BOUNDED_ABLATION_PROTOCOL.md)
- [R1 timestamp sensitivity report](R1_TIMESTAMP_SEMANTICS_SENSITIVITY_2026-12-30.md)
- [R1 custodian attestation template](R1_CUSTODIAN_ATTESTATION_TEMPLATE.json)
- [R1 lineage adjudication template](R1_LINEAGE_ADJUDICATION_TEMPLATE.csv)
- [Track B external validation runbook](EXTERNAL_VALIDATION_RUNBOOK.md)

## R2 — independent verifier ground-truth adjudication

**State: BLOCKED_EXTERNAL / NOT_ADMITTED.** The current four-case mechanism evidence reuses execution pairs and verifier-derived labels; it is circular and is not an independent accuracy benchmark. The existing protocol, scoring code and templates are handoff materials only. No independent human labels have been supplied or admitted.

### Who must supply independent evidence

- An independent custodian must source distinct malicious and benign execution groups from external, licensed and documented cases.
- Two reviewers must independently assign labels while blind to verifier outputs, provenance-match results, graph/tabular results and the other reviewer's decisions.
- A distinct third adjudicator must resolve disagreements after each reviewer file has been separately frozen and hashed.
- A custodian must verify source rights, group independence, reviewer identity/separation, label-evidence provenance, protocol and file hashes, and sign the attestation.

Repeated seeds, retries, restarts, parameter changes, multiple executions of one source case, forks or duplicate archives do not create independent groups. Labels may use only independent source/evidence references. Absence of a verifier finding is not evidence of benign behavior.

### Admission threshold and scoring

- Minimum confirmatory test split after exclusions: at least 10 independently sourced malicious and 10 independently sourced benign groups.
- Target remains 20 or more per class, with prospective power analysis before confirmatory scoring.
- `unknown` remains unknown and is excluded from binary metrics; it is never coerced to benign.
- Predictions must be frozen before labels are exposed to the model/verifier team.
- The four fixed arms and scorer contract are specified in the R2 protocol/scoring handoff. Bootstrap resampling is by independent execution group and paired across arms.
- Validator success proves only file metadata/schema integrity. It does not authenticate reviewers, establish independence, verify source rights or admit the dataset.

### R2 materials in the repository

- [R2 reviewer instructions](R2_EXTERNAL_REVIEWER_INSTRUCTIONS.md)
- [R2 independent adjudication protocol](R2_INDEPENDENT_ADJUDICATION_PROTOCOL.md)
- [R2 ground-truth admission gate](R2_GROUND_TRUTH_ADMISSION_GATE.md)
- [R2 scoring and custodian handoff](R2_SCORING_AND_CUSTODIAN_HANDOFF.md)
- [R2 custodian attestation template](R2_CUSTODIAN_ATTESTATION_TEMPLATE.json)
- [R2 independent adjudication intake template](R2_INDEPENDENT_ADJUDICATION_TEMPLATE.csv)
- [R2 Reviewer 1 template](R2_REVIEWER_1_INDEPENDENT_TEMPLATE.csv)
- [R2 Reviewer 2 template](R2_REVIEWER_2_INDEPENDENT_TEMPLATE.csv)

### Custodian submission checklist

| Control | R1 | R2 |
|---|---|---|
| Source rights and provenance verified | Required | Required |
| Exact protocol and packet/intake hashes frozen | Required | Required |
| Reviewer independence/conflict declarations | Two independent reviewers | Two independent reviewers |
| Blind, separate reviewer files | Required | Required |
| Independent evidence for each decision | Source record/line | Independent execution evidence |
| Separate third adjudicator | Per frozen R1 protocol | Required for disagreements |
| Attestation signed by independent custodian | Required | Required |
| Unknown/ambiguous rows preserved | Required | Required |
| Admission decision recorded outside model team | Required | Required |

**Release gate:** no R1/R2 accuracy, detector efficacy, verifier effectiveness or generalization claim may be made until the respective independent admission gate is satisfied and the exact artifacts are revalidated. A completed template, generated CSV, passing metadata validator or synthetic fixture is not external evidence.
