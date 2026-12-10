# Claim and evidence ledger

This ledger prevents proposal text, synthetic test results, paper-reported results, and Chain2Wire-measured results from being mixed.

| Claim ID | Claim | Evidence currently available | Status / allowed wording | Required next evidence |
|---|---|---|---|---|
| C-01 | Explicit provenance correlation is implemented. | services/soc/correlator.py, unit tests, M8 synthetic demo. | Implemented and tested on explicit identifiers/synthetic cases; no real event-link precision estimate. | Oracle-labelled multi-stage scenario dataset and measured edge precision/recall. |
| C-02 | SOC triage uses Investigator/Challenger/Judge evidence policy. | services/soc/tools.py, services/soc/triage.py, tests, M8. | Deterministic policy implementation; nodes are not separate trained LLM agents. | Full ablation against score-only and text-only baselines. |
| C-03 | Sandbox verifier differentiates attempt, successful connection, and bytes received. | M4 verifier code, sinkhole validation tests. | Fixed-fixture contract implemented; actual Docker/Foundry runtime remains manual-only/not yet run. | Successful ephemeral Docker and Foundry workflow execution with logs/artifacts and security review. |
| C-04 | KSWIN provides distribution-drift observations. | Synthetic M7-E3 runner and CI artifact. | Synthetic mechanism test passed; drift is not maliciousness. | Rights-cleared chronological traffic and labelled benign/attack test if claiming detection value. |
| C-05 | Heterogeneous GNN detects malicious packages/contracts. | Model architecture/trainer and fail-closed dataset admission code. | No public dataset admitted; no trained checkpoint; no performance result. | Dataset audit, training run, frozen threshold, group-disjoint test predictions. |
| C-06 | Cross-layer integration improves detection and reduces false SOC decisions. | Central hypothesis; synthetic M6/M8 policy fixtures. | Hypothesis only; not yet demonstrated on real data. | B1-B6 ablations on approved data with group/chronological holdout and uncertainty. |
| C-07 | A read-only public research demo can be deployed at zero compute plan charge. | Main CI run #156 (commit `007975b`); Render Blueprint `exs-dcd8qfrrjlhs73805l00`; API `srv-dcd9udbl550s73cnj040` / deploy `dep-dcda18i9lscs738584d0`; dashboard `srv-dcd9ut3l550s73cnl4mg` / deploy `dep-dcda18mifb1s73fl94v0`; external hosted verifier run [#1](https://github.com/Shrulex/chain2wire-soc/actions/runs/48550962384), 11/11 checks passed; archived JSON `research/evidence/render-live-verification-2026-12-10.json` SHA-256 `55296f7485b6dd57e04390c652cd6224e164b6d78bcec2b0bf81c9c6e14484ce`. | API and dashboard are live on configured Free plans; external API and dashboard GETs returned 200; all four mutation probes returned 405; 8 scenarios/7 incidents and three dispositions verified. This is a read-only synthetic demo, not evidence of real-world detection accuracy. User confirmed no payment method; no paid resource or billing change. | Preserve external report and repeat after meaningful deployment changes; monitor included Free quotas. Never add payment method or upgrade. |
| C-08 | IEEE PROFMAL supports static/dynamic evidence fusion via package behaviour graphs. | Full 13-page author-hosted PDF inspected; DOI metadata and critical review in research/literature. | Paper-reported method; package-analysis foundation only; do not attribute PROFMAL metrics to Chain2Wire. | Check author artifact/code, benchmark split unit, reuse licence and data availability. |
| C-09 | IEEE CrossHound correlates host and network provenance and reconstructs APT paths. | IEEE abstract/metadata and public source repository inspected; source match and STP code read; review in research/literature/CROSSHOUND_CRITICAL_REVIEW.md. | Closest whole-system prior work; paper-reported metrics only. Its tuple-plus-time-window link rule differs from Chain2Wire's explicit-ID rule. | Obtain lawful full text; audit full method and OpTC/LANL splits; inspect data rights; build oracle cases comparing explicit IDs vs tuple/time matching. |

## Evidence classification

- **R (repository evidence):** code, schemas, tests, PRs, CI and commit SHA.
- **S (synthetic mechanism evidence):** generated oracle fixtures, seeded M8 scenarios, synthetic drift, M6 ablations.
- **P (paper-reported evidence):** metrics/claims reported by cited external work, clearly attributed.
- **D (dataset evidence):** source manifests, hashes, labels, license/rights, split records.
- **L (live-system evidence):** service/deploy IDs, live HTTP health, observed UI, request/response tests, deployment logs.
- **H (human-reviewed evidence):** adjudicated labels, licensing, analyst verification and decision logs.

A project-paper claim must state which evidence class supports it. R/S/P must not be described as D/L/H.
