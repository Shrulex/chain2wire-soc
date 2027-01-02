# Chain2Wire-SOC — final-year presentation outline

**Evidence baseline:** live main `ec02b28eb751a10737966e71e48b36063e408dd2`, observed 2 January 2027. Exact-main push workflows: 17/17 passed on `ec02b28eb751a10737966e71e48b36063e408dd2`. PR #388 remains the open documentation closeout; its previous head `fb606f763f5f4879a29cfffd53031bce98a87b8a` passed four applicable workflows, and this docs refresh requires fresh checks. Branch-protection requirements remain unverified (HTTP 403); no reviews were recorded. RC.7 is latest; RC.8 publication is waiting for PR closure and a new exact-main gate.  
**Research verdict:** central hypothesis not established; R1/R2 not admitted; R3/R4 negative; GraphSAGE matched comparison inconclusive; M5/M6 synthetic-only.  
**Production verdict:** LIVE NO-GO; C1–C6 require real independent/operator evidence.

## Slide 1 — Title and scope
- Chain2Wire-SOC: cross-layer evidence correlation for software supply-chain security operations.
- Individual final-year project; implementation, experiments and research limitations.
- Explicitly distinguish a working research/lab platform from production certification.

## Slide 2 — Problem
- Supply-chain incidents span repository, build, host and network layers.
- Isolated alerts lose context; weak time/host/user joins can create false causal links.
- Text-only triage can sound confident despite incomplete evidence.

## Slide 3 — Research question
- Does cross-layer provenance plus deterministic verification improve multi-stage detection and reduce false-positive decisions?
- State the hypothesis as unproven, not as a result.
- Four research components: R1 lineage/graph comparison, R2 independent verifier ablation, R3 ICJ triage, R4 adaptation.

## Slide 4 — System architecture
- Source adapters → Redpanda-compatible stream → normalization → evidence persistence → correlation/verification → triage → API/dashboard.
- Stable evidence IDs and hashes; at-least-once transport with idempotent persistence.
- Causal provenance edges are distinct from contextual associations.

## Slide 5 — DEMO/LIVE boundaries
- DEMO supports repeatable inert scenarios and synthetic data.
- LIVE is separately configured with identity, tenant, persistence and audit controls.
- Public showcase is read-only; it is not external authenticated LIVE acceptance.

## Slide 6 — Evidence and deterministic verification
- Evidence references are content-addressed and retained with audit context.
- Verification results can confirm/challenge hypotheses but must not become circular ground truth in an experiment evaluating the verifier.
- Unknown and ambiguous evidence remains unknown.

## Slide 7 — R1 SynthChain dataset audit
- Publisher describes 593,729 normalized records, seven scenarios, eleven sources and 2,919 unique IOC locators (not all positive labels).
- IOC line audit: 2,152 literal positive matches; 685 non-literal UNKNOWN; four blank UNKNOWN; 78 Parquet/binary UNKNOWN.
- Uploaded archive SHA-256: `b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893`; DOI 18545445 and 23884315 are version DOIs under concept DOI 18481571; version-file identity and component rights still need publisher confirmation.
- Latest paired-policy audit [#52776958182](https://github.com/Shrulex/chain2wire-soc/actions/runs/52776958182): conservative naive-distinct policy finds 2,623 unique candidates (2,619 Zeek plus four Azure process); UTC policy finds 28,910 unique candidates and 5,144 ambiguous rows.
- All 2,623 conservative candidates are shared; UTC adds 26,287 Suricata EVE candidates. UTC-only links remain sensitivity-only pending publisher timestamp-semantics confirmation and independent review.
- Reviewer packet contains 100 candidate, 100 ambiguous and 100 unresolved tasks per reviewer in separate 300-row CSVs; no independent decisions or custodian attestation yet.
- Ambiguous/unresolved rows remain unknown; see the R1 timestamp-policy comparison and review handoff report.
- Paired graph/tabular experiment remains unadmitted; no FPR/detection-lift claim is made.
## Slide 8 — R2 deterministic verifier evaluation
- Existing four-case mechanism test reuses two Forge and two package execution pairs.
- Labels are derived from verifier evidence; therefore accuracy is circular.
- Public alternatives screened: SmartBugs CGT/CVE Smart Contracts are source-level; SCONE-bench/PoPoC are positive-only; the 389-case benchmark has only 17 safe cases and no per-case runtime manifests.
- R2 needs independent execution groups, two blinded reviewers, adjudication and custodian attestation.
- New scorer uses class-stratified paired group bootstrap and fails closed below 10 independent test groups per class; no real R2 labels have been admitted.

## Slide 9 — R3 ICJ triage: negative result
- 166 findings from 42 repository groups.
- TF-IDF LinearSVC Macro-F1 0.2815 (95% CI 0.2291–0.3393).
- Text-only Qwen 0.5B 0.0895 (0.0484–0.1300).
- Calibrated ICJ 0.0000, zero coverage, 100% human review (166/166 abstained).
- Stable validation precision was 22–43%; Wilson lower bounds were 6–16%, below the frozen 70% acceptance target.
- Paired 20k repository-cluster bootstrap: ICJ−TF-IDF ΔMacro-F1 −0.27997 (95% CI −0.33779 to −0.23188); ICJ−Qwen Δ −0.09082 (−0.13767 to −0.04942).
- Conclusion: safe abstention, no automated triage lift; TF-IDF outperformed the tested LLM methods.

## Slide 10 — R4 TTA: no detection improvement
- TQH-C2 held-out profile D: 11,528 flows.
- Recall 2.2912%, FPR 1.3384%, precision 26.01%, F1 0.0421.
- Group-bootstrap 95% intervals: recall 0–2.87%, FPR 1.16–1.49%, F1 0–0.0537.
- Ordinary pseudo-label stress accepted three malicious updates; quarantine staged 23 and applied zero without reviewer approval.
- Forced-drift stress: confidence-only self-training accepted 100 malicious updates; durable quarantine staged 256, committed zero and cleared pending candidates after authorized rollback; trusted-feedback accepted zero.
- No detection lift; TTA remains disabled from scorer use. See the R4 revalidation report.

## Slide 11 — Graph transfer and domain shift
- CESNET-QUIC22 known-service benign cohort: 80,013 flows; no attack labels.
- Frozen GraphSAGE FPR 78.8984%.
- Separate predeclared temporal calibration: GraphSAGE 4.8193%, matched edge-logistic 4.8143% on held-out W47.
- A distinct earlier policy comparison reported frozen edge-logistic FPR 8.007% and gated TTA 8.186–8.
- Latest exact-main rerun #53260235904: seed 44 F1 changed from 0.98816 to 0.99342 while seeds 42/43 were stable; checkpoint hash changed, cause unresolved. Preserve both runs; no stable graph superiority or bitwise reproducibility claim.249%; those arms are not the same as the later calibration experiment.
- Conclusion: no stable graph advantage; attack recall cannot be estimated on this benign-only cohort.

## Slide 12 — Statistical discipline
- Bootstrap independent groups, not correlated events.
- Paired comparisons reuse identical held-out groups.
- Preserve UNKNOWN; do not convert missing evidence to benign.
- Distinguish workflow success from model success.

## Slide 13 — Engineering validation
- Historical RC.7 gate: 15/15 required workflows passed on the RC.7 candidate's own tagged SHA; this is not evidence for a later main commit.
- Main `ec02b28...` snapshot: all 17/17 push workflows passed. Guarded release evaluation [#53204290490](https://github.com/Shrulex/chain2wire-soc/actions/runs/53204290490) then waited because PR #388 was open; publish was skipped.
- DEMO/LIVE, security, identity, reproducibility, backup/restore and integration workflows provide bounded lab evidence.
- CI results are not independent research validation or production SLO acceptance.

## Slide 14 — Limitations and external dependencies
- R1: exact publisher step-event-to-raw-record/line linkage and independent validation.
- R2: independent execution corpus, blinded reviewers and custodian attestation.
- Supervisor review of methods and final manuscript.
- Production: external penetration testing, PII review, independently administered DR/key custody, multi-host validation and operator sign-off.

## Slide 15 — Conclusion
- Chain2Wire-SOC implements an evidence-aware SOC engineering platform.
- Current experiments do not establish improved detection or lower false-positive decisions.
- ICJ and TTA negative results are retained; GraphSAGE has no demonstrated benign-transfer advantage.
- The contribution is reproducible engineering, evidence integrity, cautious correlation and fail-closed automation—not a proven detection-lift claim.


## Slide 16 — Final evidence and release decision (2 January 2027)
- Main SHA: `ec02b28eb751a10737966e71e48b36063e408dd2`; PR #387 merged; documentation closeout PR #388 open.
- Exact-main Actions snapshot: 17/17 push-triggered workflows passed on `ec02b28eb751a10737966e71e48b36063e408dd2`; Bastet/ICJ and GraphSAGE are complete on this SHA.
- PR #388's earlier head `fb606f763f5f4879a29cfffd53031bce98a87b8a` passed all four applicable workflows. Subsequent documentation-only updates retrigger the same four PR workflows; use the latest head's four exact-SHA results before merge.
- Latest guarded release evaluation [#53204290490](https://github.com/Shrulex/chain2wire-soc/actions/runs/53204290490) passed main workflow gates but waited on open PR #388; RC.8 was not published. RC.7 remains at earlier target `9cb2db493f14fdb93ff1a53d33a380693114c9b9`, unsigned and `immutable=false`.
- PostgreSQL TTA quarantine control-plane tests passed on PR #319 and post-merge main; TTA scorer remains disabled because the research result is negative.
- R1 publisher crosswalk and R2 independent custody/review are external blockers; no central thesis proof.
- C1–C6 production acceptance is not complete. Final verdict: repository engineering closeout in progress; academic report/manuscript are evidence-qualified drafts; production NO-GO.


## Viva answer discipline

- Separate the implemented platform from the hypothesis under evaluation.
- State the latest commit/run/artifact SHA when quoting a result; historical RC.7 evidence is not current-main evidence.
- Report raw and calibrated ICJ operating points separately.
- Explain that GraphSAGE is a flow-interaction GNN, not the cross-layer PR/build/container provenance graph.
- Treat M5/M6 scores as synthetic fixture behaviour, not independent accuracy.
- State that the central hypothesis is not demonstrated and production LIVE is NO-GO.
- Never imply external reviewers, publisher acceptance, penetration testing or production sign-off have occurred.
