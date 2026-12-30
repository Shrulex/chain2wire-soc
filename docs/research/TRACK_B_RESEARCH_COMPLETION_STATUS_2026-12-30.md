# Track B — research completion and evidence closeout

**Assessment date:** 30 December 2026  
**Repository baseline inspected:** `9cb2db493f14fdb93ff1a53d33a380693114c9b9`  
**Research/lab candidate:** [v1.0.0-rc.7](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.7)  
**Scope:** R1 provenance/graph-versus-tabular, R2 independent deterministic-verifier adjudication, R3 ICJ triage, R4 TTA, statistical validity, manuscript reconciliation.

## Executive decision

**Track B is NOT fully complete.** Repository-side protocols, validators, experiment harnesses, safety controls, negative-result records and reproducibility evidence are substantially implemented. Two essential research gates cannot be closed from repository automation:

- **R1:** the pinned SynthChain v4 exports do not provide a raw source-line/event identifier for the 82,094 step-event rows. The source-file suffix audit resolves each row to one archive member, but that is not a row-to-line crosswalk. Unknown IOC offsets/references cannot be converted into labels. The paired seven-scenario graph/tabular experiment has not run on an admitted, fully mapped cohort.
- **R2:** no genuinely independent execution-group corpus, blinded reviewer labels or independent custodian attestation has been supplied. The existing four-row verifier experiment is a mechanism test with circular runtime-derived labels, not an independent effectiveness benchmark.

These are evidence dependencies, not CI failures. The project must not fabricate source mappings, benign labels, reviewers, attestations or independent validation to make the track appear complete.

## R1 — event-level lineage and paired graph/tabular experiment

### Verified source and audit state

Pinned SynthChain v4 archive SHA-256:

`b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893`

Pinned appendix SHA-256:

`c902ee217740b22fe269880f4a82540b52da8e3a4383777905eadcaa85daf526`

Publisher-described cohort: 593,729 normalized runtime telemetry records, seven controlled scenarios, 11 telemetry source types and 2,919 unique positive IOC file-line references across 22 files.

The bounded IOC audit found:
- 2,152 literal positive IOC line matches.
- 685 non-literal references retained as UNKNOWN.
- 4 blank-line references retained as UNKNOWN.
- 78 Parquet/binary offsets for which a text-line mapping is unsupported.
- 82,094 case step-event rows in SC1, SC2 and SC4. Their source-file paths resolve to one archive member each (82,094 mapped; zero ambiguous; zero missing), but the exports do not include source-line IDs. Archive-member resolution is not exact event-to-line linkage.

The 2,919 IOC records are positive references only. Unmatched records are unknown, not benign. Scenario attack-window labels are a candidate-volume proxy, not independently adjudicated per-event labels. The publisher graph's time/user/host/IP joins are not causal PR/build/container provenance.

### Frozen design

The repository has a pinned archive manifest, source/label audit, adapter contract and seven-fold whole-scenario split manifest. The planned comparison requires the exact same source records, features, labels and scenario split in both arms:
- Tabular event baseline with no explicit cross-source graph edges.
- Typed event-relationship graph using only documented process/parent, stable flow/UID, file/hash and source-reference joins.

The split holds each scenario out once for test and once for validation, with the remaining five for training. The seven-group sample is small; uncertainty must be interpreted at the scenario/group level, never by treating hundreds of thousands of rows as independent observations.

### Admission decision and remaining dependency

**NOT_ADMITTED for supervised detector efficacy.** The missing source-row/source-line crosswalk prevents exact mapping of the step-event exports to raw telemetry/IOC lines. The existing audit's UNKNOWN categories remain unresolved. There is no defensible benign cohort for FPR/specificity.

Required external input: a publisher/custodian-provided, version-bound mapping from each step-event row to the exact raw source record/line (including documented Parquet row/offset semantics), plus clarification of the v4 redistribution/licence scope where required. Any supplied mapping must be hashed, independently checked against the pinned archive, and reviewed before admission.

Until then, do not report graph-versus-tabular detection metrics, false-positive reduction, specificity or provenance lift. Even if the bounded SynthChain experiment later succeeds, it tests runtime telemetry relationships, not the complete PR/commit/build/container provenance thesis.

## R2 — independent verifier execution groups and blinded adjudication

### Repository work completed

The repository contains:
- Pre-registration protocol defining the unit of analysis, classes, exclusions, execution groups, frozen split, paired arms, bootstrap unit and reviewer blinding.
- Header-only adjudication intake CSV.
- Intake validator and scoring/bootstrap implementation.
- Custodian-attestation JSON schema/template.
- Fail-closed scoring that refuses to report metrics without an attestation bound to exact protocol/intake hashes.
- Synthetic fixture tests for parser, group alignment, deterministic bootstrap and UNKNOWN handling.

### Why existing results cannot close R2

The current verifier mechanism corpus contains four rows from two Forge and two package execution pairs. Labels are derived from the same Foundry invariant/strace/sinkhole evidence consumed by the verifier. The result is self-consistency/mechanism evidence, not independent accuracy. Repeating a fixture with a new seed, run ID or restart does not create an independent execution group.

Screened public candidates do not supply the required paired, independent runtime execution groups for this verifier task. Smart-contract taxonomy labels, package findings and host process labels must not be repurposed as runtime exploit ground truth.

### Required external action

An independent custodian must source genuinely distinct vulnerable and benign cases. Two qualified reviewers must independently label malicious/benign/unknown while blinded to verifier outputs and model scores. A distinct third adjudicator resolves disagreements. The custodian must attest to source rights, group independence, reviewer separation, blinding, non-circular label evidence and the frozen split. The final test set is evaluated once; all arms use identical held-out groups and paired group-bootstrap resampling.

**R2 remains BLOCKED_EXTERNAL / NOT_ADMITTED.** No human labels or custodian attestation have been supplied. The empty intake template is intentionally not populated with synthetic labels.

## R3 — Bastet / ICJ triage

**Status: NEGATIVE_RESULT_VERIFIED; retain unchanged.**

Latest exact-main workflow: [#52752418903](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418903). The RC.7 release notes record artifact ZIP SHA-256 `bb17192e4787a5193257638b13df83886f03d1239eed5dcb2475ddcd458a5e3a` and embedded report SHA-256 `e5faae91dc8470a048436bf8870b2a1d94d0076c651227f477a6ee8a9c1931dd`.

The four-fold repository-disjoint result over 166 eligible findings from 42 repository groups:
- TF-IDF + LinearSVC Macro-F1: **0.2815467**; group-bootstrap 95% CI **0.2290640–0.3392886**.
- Text-only Qwen 0.5B Macro-F1: **0.0895319**; CI **0.0484094–0.1299752**.
- Calibrated ICJ Judge Macro-F1: **0.0000000**; CI **0–0**; coverage **0%**; human review **100%** (166/166 abstained).
- Raw forward/reverse Judge order diagnostics: **0.0707885 / 0.1146502** Macro-F1; only **50/166 (30.12%)** predictions were order-stable.

The dataset contains 572 tag-labelled rows versus 849 annotations reported in the paper, and does not expose reviewer identity/status metadata. Investigator, Challenger and Judge share model weights and are prompt-separated roles, not independently trained agents. This task is selected vulnerability-finding taxonomy classification, not end-to-end SOC incident triage.

The predeclared validation precision/stability gate caused all calibrated Judge predictions to abstain. This is a fail-closed safety outcome, not automated triage utility. TF-IDF outperformed the tested LLM/ICJ configuration. Do not tune prompt order against held-out test predictions or claim workload reduction.

## R4 — test-time adaptation

**Status: negative efficacy result; LIVE adaptation remains opt-in/quarantined and must remain disabled for scoring.**

The held-out TQH-C2 evaluation [#52752418932](https://github.com/Shrulex/chain2wire-soc/actions/runs/52752418932) covered 11,528 flows and reported recall **2.2912%**, FPR **1.3384%**, precision **26.01%**, F1 **0.0421**, median alert delay **234.93 seconds**, P95 **955.57 seconds**. The tested adaptation did not improve detector metrics. Confidence-only pseudo-label gates admitted malicious updates in the controlled poisoning replay.

Repository safety controls have progressed beyond the earlier SQLite-only state: LIVE has a PostgreSQL-backed quarantine/control plane using verified `SocPrincipal` identity, LIVE tenant/role checks, distinct reviewer identity, persisted drift evidence, expected model-version concurrency, review reason, transactional model-state/audit writes and rollback. The operator contract explicitly says to leave `LIVE_TTA_INITIAL_MEAN` and `LIVE_TTA_FEATURE_NAMES` unset until the model/feature/normalization contract and independent efficacy evaluation are approved.

This control plane is not proof of adaptation efficacy. Keep TTA out of the production scorer. Do not set LIVE TTA environment values or enable it for this closeout. Any future promotion requires an independently validated checkpoint, exact feature-order and normalization contract, attack-family-disjoint evaluation, trusted benign feedback, poisoning tests, durable restart/rollback tests and evidence of improvement against a frozen baseline.

## Statistical and independent-validation policy

- Resample the independent unit (scenario, repository or execution group), not individual correlated events or repeated runs.
- Use paired resampling for model-arm comparisons on identical held-out groups.
- Freeze splits and thresholds before test evaluation; no test-set prompt/model selection.
- Keep UNKNOWN/unlabelled records outside binary metrics and report their counts/reasons.
- Report confidence intervals and per-group results; with seven SynthChain scenarios, explicitly warn that the effective sample size is seven.
- Distinguish a successful workflow from a successful model. CI success means the evaluation completed and its assertions passed; it does not mean the model performed well.
- Independent review cannot be claimed from publisher labels without accessible reviewer metadata and a verified adjudication process.

## Manuscript and final-year report claims

The defensible central conclusion is **not yet established**: current evidence does not show that cross-layer provenance correlation plus deterministic verification improves detection or reduces false-positive SOC decisions over isolated detectors/text-only triage.

The paper/report must:
1. Present R1 as not admitted and the paired SynthChain experiment as not run.
2. Present R2 as blocked, not as verifier accuracy.
3. Present R3 as a negative benchmark, including the TF-IDF comparison and zero ICJ coverage.
4. Present R4 as a negative/neutral adaptation result and describe the quarantine as a safety control, not a performance improvement.
5. Present GraphSAGE as scoped flow-edge evidence with poor independent benign transfer and no full cross-layer provenance claim.
6. Separate engineering/lab CI from independent scientific validation and production acceptance.
7. Avoid any "proven", "improved", "reduced false positives", "autonomous triage success" or production claims not supported by the above.

## Track B completion matrix

| Work item | Repository-side state | Research verdict |
|---|---|---|
| R1 archive/source audit | Acquired, hashed, bounded audit and split protocol frozen | Partial; NOT_ADMITTED |
| R1 exact event-to-line lineage | File-member mapping only; no row-to-line IDs | Blocked on publisher/custodian crosswalk |
| R1 paired graph/tabular experiment | Harness/protocol prepared; not run on admitted cohort | Not evaluated |
| R2 independent execution groups | Protocol, intake, validator and scorer ready | Blocked on independent corpus |
| R2 blinded labels and custodian attestation | Templates and fail-closed gate ready; no real intake | Blocked on independent people/evidence |
| R3 ICJ evaluation | Exact-main four-fold evaluation completed | Negative result retained |
| R4 TTA evaluation | Held-out/poisoning evaluation completed | No detection lift; do not enable scorer |
| R4 LIVE safety controls | PostgreSQL quarantine and auth/transaction control plane implemented | Safety mechanism only; efficacy not established |
| Statistical analysis | Grouped/bootstrap and leakage controls implemented where admitted | Limited by cohort/label constraints |
| Manuscript evidence reconciliation | This closeout supplies current authoritative results/limitations | Needs human/supervisor review; no peer-review claim |

## External handoff required to finish Track B

1. **SynthChain publisher/custodian:** provide the missing exact step-event-to-source-record/line crosswalk and clarify any binary Parquet offset semantics, bound to the pinned v4 archive hash. Do not provide a hand-authored guessed mapping.
2. **Independent R2 custodian:** supply distinct execution groups and source manifests, arrange two blinded reviewers and a third adjudicator, then complete the protocol-bound attestation.
3. **Independent reviewer/supervisor:** review the frozen methodology, exclusions, statistical unit, negative findings and final manuscript. This review must be recorded as external review, not inferred from CI.

No repository agent can honestly supply these independent inputs or attest on behalf of the publisher/reviewers. No purchase or paid service is required by this handoff.

## Final Track B verdict

**Repository-side Track B preparation and evidence reconciliation: substantially complete.**  
**Scientific Track B completion: NOT COMPLETE / BLOCKED_EXTERNAL.**  
**Central research hypothesis: NOT ESTABLISHED.**

Do not close Track B as fully complete until R1's mapping and paired experiment and R2's independent adjudication/scoring are completed, or until the research scope is formally narrowed and approved by the academic supervisor with the untested hypotheses explicitly removed from the claims. A negative R3/R4 result is a valid finding and must not be optimized away.
