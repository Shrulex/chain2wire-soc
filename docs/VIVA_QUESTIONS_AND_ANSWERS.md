# Chain2Wire-SOC — viva preparation notes

**Evidence baseline:** main commit `ec02b28eb751a10737966e71e48b36063e408dd2`, observed 2 January 2027. PR #388 is the documentation closeout. Its latest checks must be revalidated before merge. These notes are intended as an honest defence of the implemented engineering work and the current negative/inconclusive research results.

## 60-second project summary

Chain2Wire-SOC is a dual-mode security-operations platform that ingests, normalizes, persists and correlates evidence from software repositories, CI/CD, host and network layers. It provides an evidence-aware investigation workflow with provenance/context links, deterministic verification hooks, triage and a read-only dashboard/API. The project combines a substantial software engineering implementation with controlled research evaluations. The key research hypothesis—that cross-layer provenance plus deterministic verification improves detection and reduces false-positive decisions—has **not** been demonstrated. ICJ and TTA results are negative, GraphSAGE comparisons are seed-sensitive, and synthetic ablations are mechanism evidence only. R1/R2 remain blocked on independent source evidence and adjudication. Production LIVE remains NO-GO pending external acceptance.

## Core viva questions and defensible answers

### Project scope and architecture

**1. What problem does the project solve?**

Software-supply-chain and DeFi-related attacks can span source control, build pipelines, artifacts, containers, hosts and network activity. Security teams often see separate alerts. The platform is designed to preserve evidence and connect related observations while avoiding unsupported claims of causality.

**2. What is the main research question?**

Whether cross-layer provenance correlation combined with deterministic verification can improve multi-stage attack detection and lower false-positive SOC decisions compared with isolated detectors and text-only triage. The project has implemented a platform and performed bounded evaluations, but the hypothesis remains unproven.

**3. What are the main engineering contributions?**

A broker-backed ingestion path; typed event normalization; durable evidence and incident persistence; idempotent/conflict-aware evidence handling; contextual and provenance relationships; deterministic verification interfaces; Investigator–Challenger–Judge triage; authenticated LIVE API controls; and a read-only investigation dashboard. State only those components demonstrated in the repository and lab evidence.

**4. Describe the event flow.**

Adapters produce events; the streaming layer transports them; normalization maps source records into a common event representation; persistence stores incident/evidence metadata and content-addressed raw objects; correlation and verification add relationships and verdict context; triage and the API/dashboard expose the result. The exact deployment profile determines whether the system is in DEMO or LIVE mode.

**5. Why distinguish causal provenance from contextual association?**

A matching endpoint or nearby timestamp can suggest two records are related but does not prove that one caused the other. Causal claims need stronger source-native identifiers and explicit lineage. The system records context separately so an analyst is not misled by a weak join.

**6. What is the difference between DEMO and LIVE?**

DEMO runs repeatable inert scenarios with synthetic evidence and resettable state. LIVE uses separate identity, tenant, credentials, persistence and audit controls for authorised telemetry. A public Render showcase is read-only and synthetic; it is not production LIVE acceptance.

**7. Why use a message broker?**

It decouples producers from consumers, buffers bursts and supports consumer recovery. It does not itself guarantee exactly-once end-to-end processing. The project therefore relies on stable event identifiers and idempotent persistence to handle replay and duplicate delivery.

**8. How is evidence integrity handled?**

Evidence objects are content-addressed and associated with stable IDs, source metadata and hashes. The system checks duplicate/conflicting evidence and preserves audit context. A hash establishes byte integrity, not truthfulness or the correctness of the source assertion.

**9. Why use common event normalization?**

A common schema helps downstream correlation and queries across sources. Normalization must preserve original source fields and avoid erasing source-specific semantics. The original raw evidence remains separately referenced.

### Authentication, security and operations

**10. What controls protect LIVE APIs?**

The LIVE path uses verified bearer identity, role-based access, tenant scoping and audit evidence. Authentication must be tied to validated issuer/audience/key material; a caller-supplied boolean is not a security boundary. The PostgreSQL TTA quarantine routes also check the authenticated principal and distinct reviewer permissions.

**11. What did the PostgreSQL TTA quarantine work prove?**

The merged implementation and real-PostgreSQL CI tested principal/tenant/role enforcement, evidence-bound staging, distinct stager/reviewer, duplicate and stale-version handling, concurrency controls, restart recovery, rollback and transactional hash-chain audit. That demonstrates control-plane correctness under the tested scenarios; it does not prove that adaptive scoring improves detection.

**12. What happens if two reviewers or processes try to act on the same candidate?**

The database transaction and locking/version checks are intended to prevent a stale or concurrent decision from being silently applied twice. The integration tests exercise concurrent staging/review and stale model-version conflicts. Do not claim a formal proof for every possible distributed failure.

**13. Why is a hash not enough to prove an event is true?**

A hash confirms that the bytes later inspected are the same bytes that were hashed. It does not prove who generated them, whether the source was compromised or whether the semantic claim is correct. Authenticity and provenance need source identity and chain-of-custody evidence.

**14. What is still missing for production?**

Independent security assessment and retest; production identity/key governance; separately administered backups and recovery-key custody; separate-host or multi-zone disaster-recovery tests with measured RPO/RTO; alert delivery and on-call exercises; authenticated LIVE browser acceptance; and independent operator sign-off. This is why the verdict is NO-GO.

### Research methodology and results

**15. What is R1?**

R1 is the publisher-native lineage/crosswalk work for SynthChain v4. The current exports can be mapped to archive members, but they lack raw source line identifiers. A conservative timestamp policy produced 2,623 candidate associations; UTC-normalized sensitivity produced 28,910 candidates, including 5,144 ambiguous rows. These are candidates, not confirmed truth. Publisher parser/timezone semantics, source-native locators, IOC mappings, component rights and independent custodian review are still missing. The uploaded ZIP is pinned at SHA-256 `b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893`; its 2,919 unique IOC locators include only 2,152 literal positive text lines, with non-literal, blank and Parquet references kept UNKNOWN. The embedded citation DOI 18545445 and reported download DOI 23884315 are version DOIs under concept DOI 18481571.

**16. Why is R1 not admitted?**

The event-to-source-record mapping is not sufficiently source-native or independently validated. Without exact line/offset, timestamp meaning, source/parser version and custodian confirmation, the extra UTC matches could be artifacts of an unsupported timezone assumption. The evidence is not suitable for a confirmatory experiment yet.

**17. What is R2 and why is it blocked?**

R2 is the independent custody and blinded-adjudication experiment. The existing four-case mechanism fixture derives labels from the same runtime evidence being tested, so it is circular. R2 needs independently sourced malicious and benign groups, frozen source/label hashes, two blinded reviewers and a third adjudicator. Those independent inputs and attestations have not been received.

**18. What did the ICJ experiment show?**

On 166 selected vulnerability-finding rows from 42 repository groups, the raw four-fold Macro-F1 was 0.2897 for TF-IDF, 0.0895 for text-only Qwen and 0.0566 for raw ICJ. The raw Judge predicted Access Control on 158/166 rows. A stricter calibrated abstention gate later emitted no predictions: zero coverage and 100% human review, with calibrated ICJ Macro-F1 0.000. These are negative results; abstaining safely is not the same as improving classifier accuracy or analyst utility. This is a vulnerability taxonomy task, not end-to-end SOC incident triage.

**19. Why report both raw and calibrated ICJ results?**

They are different operating points. The raw four-fold evaluation shows poor classification and class collapse. The later frozen calibration gate prioritizes selective precision and fails closed on all held-out cases. Combining those numbers into one metric would hide the trade-off. Both results show no ICJ superiority.

**20. What did the GraphSAGE experiment test?**

It tested a graph model over flow/endpoint interaction features on TQH-C2, with capture-group holdout. It did not test the complete cross-layer repository/build/container provenance graph. The held-out Testbed D profile also shares a Merlin C2 family with training Testbed B, so it is not an independent adversary-family test.

**21. Did GraphSAGE beat the tabular baselines?**

Not robustly. The prior exact-main run reported 0.96524, 0.96399 and 0.98816; the latest exact-main rerun reports 0.96524, 0.96399 and 0.99342. The seed-44 checkpoint SHA changed between runs and the cause is not isolated. Matched 29-feature logistic F1 was 0.97606 and matched histogram-gradient-boosting F1 was 0.95543. Paired capture-group intervals change direction by seed against logistic and all cross zero against HGB. Therefore the result is seed-sensitive and does not establish stable graph superiority or bitwise reproducibility.

**22. What did the feature ablation show?**

Removing node-feature families produced effects that varied by seed. For example, removing flow-volume features yielded F1 deltas of −0.0276, −0.8022 and +0.0150 for seeds 42, 43 and 44. This shows sensitivity to initialization and feature-family interaction. It does not justify a universal ranking of feature importance.

**23. What did CESNET transfer show?**

CESNET-QUIC22 supplied known-service benign flows, not attack labels. Frozen GraphSAGE FPR was 78.8984%. After a separate predeclared temporal calibration, GraphSAGE FPR was 4.8193% and matched edge-logistic was 4.8143% on held-out W47. The benign cohort can inform FPR calibration but cannot estimate attack recall. The near-equal results do not show a graph advantage.

**24. What did TTA show?**

On 11,528 held-out TQH-C2 flows, frozen, pseudo-label-gated and quarantine-only scoring were identical: recall 2.2912%, FPR 1.3384%, precision 26.0116%, F1 0.0421. Forced-drift confidence-only self-training accepted 100 malicious updates; the durable quarantine committed zero after rollback. The quarantine is a safety mechanism, not a detection improvement. TTA remains disabled for production scoring.

**25. What did the deterministic-verification experiment show?**

The four-case M4-E2 result had a circular verifier-only perfect score because the runtime oracle was derived from the same underlying executions. The combined provenance-plus-verifier condition did not improve over the score-only condition. The later 16-scenario M6 fixture verifies repeatable mechanism behaviour and artifact hashes, but it is synthetic and cannot establish real-world FPR or accuracy.

**26. What does the central hypothesis status mean?**

It means the project has not yet shown, with independent labels and matched arms, that cross-layer provenance plus deterministic verification improves detection or reduces false positives. The correct academic conclusion is “not demonstrated,” not “false in all possible settings” and not “proven.”

### Reproducibility and final acceptance

**27. What is the exact engineering evidence baseline?**

The observed main SHA is ec02b28eb751a10737966e71e48b36063e408dd2. Seventeen push workflows were associated with that exact SHA and all 17 completed successfully (17/17). The Bastet/ICJ evaluation completed with a negative ICJ result. GraphSAGE, TTA, Dual-runtime Compose, dependency/security, identity, off-host backup and HA workflows passed. This is a time-stamped snapshot, not a 17/17 completed matrix.

**28. Is RC.8 published?**

No. RC.7 is the latest release and points to an earlier commit, 9cb2db493f14fdb93ff1a53d33a380693114c9b9. The tag is unsigned and GitHub does not report it immutable. Guarded release evaluation [#53204290490](https://github.com/Shrulex/chain2wire-soc/actions/runs/53204290490) passed workflow gates but returned WAITING because PR #388 remained open; publication was skipped. RC.7 remains the latest candidate; RC.8 is not published. Do not say RC.8 is ready until the gate actually publishes it and the tag/release/artifacts are verified.

**29. Is the project production-ready?**

No. Repository CI and controlled lab acceptance do not substitute for C1–C6 external acceptance. Production LIVE remains NO-GO.

**30. What would be the next scientifically valid experiment?**

Obtain publisher-native R1 locators and independent R2 source groups; freeze labels and source hashes before scoring; have two blinded reviewers label each case and a third adjudicate; define the same independent group split for isolated detector, matched tabular, provenance graph, deterministic verification and triage arms; predeclare thresholding and abstention; use paired group-level confidence intervals; retain unknown labels; and release a reproducibility manifest.

## Key metrics to memorise

| Area | Result | Correct interpretation |
|---|---|---|
| Main CI | 17/17 successful on `ec02b28…` | Exact-SHA repository workflow matrix complete; release gate still waits on open PR #388 |
| GraphSAGE F1 | 0.96524 / 0.96399 / 0.98816 | Three seeds; seed-sensitive |
| Matched logistic F1 | 0.97606 | Same 29-feature view |
| Matched HGB F1 | 0.95543 | Same 29-feature view |
| CESNET GraphSAGE FPR | 78.8984% frozen; 4.8193% calibrated | Benign-only cohort; no attack recall |
| CESNET edge-logistic FPR | 4.8143% calibrated | Similar to calibrated GraphSAGE; no graph advantage |
| ICJ raw Macro-F1 | TF-IDF .2897; Qwen .0895; ICJ .0566 | Raw four-fold result |
| ICJ calibrated gate | 0.000 Macro-F1; 0% coverage; 100% review | Fail-closed, no prediction utility |
| TTA holdout | Recall 2.2912%; FPR 1.3384%; F1 .0421 | No detection lift |
| M6 | 16 synthetic scenarios | Mechanism/reproducibility only |
| Research verdict | Not demonstrated | R1/R2 lack independent evidence |
| Production verdict | NO-GO | C1–C6 not complete |

## Questions to ask your supervisor before submission

- Which university report template, page limits and similarity/citation style must be followed?
- Does the final-year submission require a formal ethics/data-use statement for the public datasets and local LLM evaluation?
- Should the manuscript be submitted as a technical report/preprint or only included as a project appendix?
- Which external reviewer or faculty member can independently inspect the frozen R1/R2 protocol and results?
