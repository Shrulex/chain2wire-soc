# Chain2Wire-SOC — final-year presentation outline

**Evidence baseline:** RC.7 research/lab candidate, 30 December 2026.  
**Research verdict:** central hypothesis not established; R1/R2 not evaluated; R3/R4 negative results preserved.  
**Production verdict:** LIVE NO-GO pending external acceptance.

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
- Publisher describes 593,729 normalized records, seven scenarios, eleven sources and 2,919 unique positive IOC references.
- IOC line audit: 2,152 literal positive matches; 685 non-literal UNKNOWN; four blank UNKNOWN; 78 Parquet/binary UNKNOWN.
- Conservative exact-field audit [#52771496684](https://github.com/Shrulex/chain2wire-soc/actions/runs/52771496684): 2,619 unique candidates (3.19%), all SC4 Zeek; zero reverse collisions.
- UTC-normalized/shared-precision sensitivity audit [#52772629560](https://github.com/Shrulex/chain2wire-soc/actions/runs/52772629560): 28,910 candidates, 5,144 ambiguous, 45,722 no candidate, 2,312 insufficient identifiers, six unsupported; zero reverse collisions.
- All 2,619 conservative candidates are a subset of the expanded set; expanded policy adds 26,291 candidates, mostly SC4 Suricata `eve.json`. It remains sensitivity-only pending publisher timestamp-semantics confirmation and independent review.
- Ambiguous/unresolved rows remain unknown; see the R1 timestamp-semantics sensitivity report.
- Final separate reviewer files are ready in artifact [#18249278245](https://github.com/Shrulex/chain2wire-soc/actions/runs/52772629560/artifacts/18249278245); distribute them separately. No independent decisions or custodian attestation yet.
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
- CESNET-QUIC22 benign cohort: 80,013 flows; no attack labels.
- Frozen GraphSAGE FPR 78.8984%; frozen edge-logistic 8.0074%.
- After temporal calibration on earlier weeks: GraphSAGE 4.8193%, edge-logistic 4.8143% on held-out W47.
- Conclusion: no graph advantage; attack recall cannot be estimated on this benign-only cohort.

## Slide 12 — Statistical discipline
- Bootstrap independent groups, not correlated events.
- Paired comparisons reuse identical held-out groups.
- Preserve UNKNOWN; do not convert missing evidence to benign.
- Distinguish workflow success from model success.

## Slide 13 — Engineering validation
- RC.7 exact-main release gate: 15/15 required workflows successful on the tagged SHA.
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
