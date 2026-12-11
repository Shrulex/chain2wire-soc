# Chain2Wire-SOC research workspace

This branch is deliberately separate from the runnable application branch. It contains the paper-planning record, IEEE literature shortlist, critical reading notes, proposed research gap, pre-registration plan, evidence ledger, bibliography, and figure plan. It does not change runtime services, dashboard code, APIs, deployment configuration, or main-branch CI; its only workflow is scoped to this research branch.

## Working base paper

**CrossHound: Multi-Source Provenance Correlation for Advanced Persistent Threat Detection and Investigation** (Jiaping Gui et al., IEEE Transactions on Information Forensics and Security, 2026; DOI: [10.1109/TIFS.2026.3734719](https://doi.org/10.1109/TIFS.2026.3734719)) is now the **overall architectural base paper**. It studies host/network provenance graphs, cross-source correlation and attack-path reconstruction.

**PROFMAL** (Yiheng Huang et al., IEEE/ACM ASE 2025; DOI: [10.1109/ASE63991.2025.00042](https://doi.org/10.1109/ASE63991.2025.00042)) remains the closest method-specific base for the package/code graph subsystem.

CrossHound uses IP five-tuples and temporal proximity for host/network linkage. Chain2Wire's charter requires explicit stable identifiers and disallows timestamp-only causal edges. That difference defines a testable comparison, not an assumption of superiority. CrossHound's IEEE record is [here](https://ieeexplore.ieee.org/document/11695229/); the publisher PDF may require IEEE/institutional access. The released code is [01WarpDrive/CROSSHOUND](https://github.com/01WarpDrive/CROSSHOUND); its inspected repository tree had no visible top-level licence, so code, datasets, weights and figures are not copied.

PROFMAL's author-hosted PDF remains available at [the Fudan research page](https://chenbihuan.github.io/paper/ase25-huang-profmal.pdf), but no reuse licence was confirmed; link it rather than re-hosting it.

## Five primary IEEE options

1. **CrossHound (2026)** — whole-system base for host/network provenance correlation and attack-path reconstruction.
2. **PROFMAL (2025)** — static/dynamic package behavior graphs and heterogeneous graph learning.
3. **DySec (2026)** — eBPF package install-time system-call and network telemetry.
4. **HyperVision (2024)** — graph-based unknown encrypted-traffic detection.
5. **A Smart Contract Vulnerability Detection Mechanism Based on Deep Learning and Expert Rules (2023)** — contract graph learning plus expert-rule/EVM checking.

MalPacDetector is retained as an additional package detector comparator.

Full citations, fit, limitations, and PDF-access notes are in the literature folder. The [MalPacDetector critical review](literature/MALPACDETECTOR_CRITICAL_REVIEW.md) records an author-disclosed feature-generation leakage risk. The latest public Render verifier passed 16/16 checks on 2026-12-10, including direct requests to all three analysis pages; the exact JSON report, SHA-256, workflow run and artifact metadata are recorded in [the reproducibility log](REPRODUCIBILITY_LOG.md). Engineering validation snapshots and evidence-class boundaries remain recorded there.

## Research question carried forward

Does provenance-conditioned fusion of code-graph evidence, privacy-preserving runtime/flow observations, and independently measured deterministic verification improve multi-stage attack detection and reduce unsupported SOC dispositions compared with isolated detectors and text-only triage?

The central comparison must be tested, not presumed. A passing synthetic demo, a passing unit test, or a KSWIN drift flag is not evidence of real-world malicious-traffic detection.

## Work status

- Literature review: an expanded related-work matrix now records 29 peer-reviewed publications (25 IEEE, two ACM and two Elsevier), with per-item methods, relevance, transfer limitations and screening depth. It is a scoped review, not a PRISMA systematic review. See [the expanded matrix](literature/EXPANDED_RELATED_WORK_MATRIX.md). **Correction (11 December 2026):** the 21-page v0.2 manuscript described in an earlier status note is not present in the tracked research branch (no Word/PDF/LaTeX or complete Markdown source was found). That claim is not currently verifiable. The branch presently contains the outline and research dossier; a full evidence-bounded manuscript must be created and committed before it can be called a draft.
- Literature metadata and abstract/method screening: initial five-paper IEEE shortlist recorded; CrossHound is the overall architectural base and PROFMAL the package-analysis base.
- Full-text critical read: PROFMAL author-hosted 13-page PDF inspected. CrossHound abstract and released code/docs inspected; its host/network matching, temporal-window rule, STP approximation, dependency stack and lack of visible source licence recorded.
- PDF mirroring: not done. Only copies with an explicit redistribution licence may be committed. Private repository access does not erase copyright restrictions.
- Research hypotheses and experiment plan: Stage 1 synthetic provenance-correlation and three-state triage experiment v0.3.0 is executable. It compares the current OR rule, strict build/container matching, weak fallback, tuple/time baselines and negative controls across 2,400 pairs / 24 conditions; 19 tests passed. The strict comparator's 0 false links coincided with 0.750 recall; weak fallback reached 0.917 recall but 0.167 false-link rate. The three-state policy held ambiguous cases for review. These are synthetic mechanism results, not real SOC performance. See the [protocol](method/CORRELATION_STRESS_PROTOCOL.md), [reproducibility log](REPRODUCIBILITY_LOG.md), and [machine-readable evidence](evidence/correlation-triage-stress-2026-12-10-seed42.json).
- Dataset admission: no external corpus is admitted and no public data has been acquired or trained. The [dataset admission register](DATASET_ADMISSION_REGISTER.md) separates subsystem candidates from the synthetic end-to-end provenance/triage evaluation. DIVE is the lead Solidity candidate but remains blocked pending immutable record/checksum, source-rights, label and leakage-group review; Datadog is a separately gated package candidate; CESNET-QUIC22 remains rights-blocked.
- Results: no real-world detection-performance result exists yet.
- Master manuscript: **not yet present as a complete tracked artifact**. The branch currently contains a paper outline, literature dossier, bibliography, method/experiment plans, evidence ledger and submission strategy. The earlier 21-page master claim is superseded because no corresponding Word/PDF/LaTeX or full Markdown source was found in the repository audit. A full manuscript must be authored in this branch and committed before it is called a draft. See [manuscript status](MANUSCRIPT_STATUS_2026-12-10.md) and the [related-work matrix](literature/CHAIN2WIRE_RELATED_WORK_REVIEW_2026-12-10.md).
- Venue conversion: [MANUSCRIPT_SUBMISSION_STRATEGY.md](MANUSCRIPT_SUBMISSION_STRATEGY.md) documents why IEEE and Elsevier page limits are venue-specific, distinguishes a short conference conversion from a full journal version, and preserves the no-fee/no-billing gate.
- Application integration update (11 December 2026): PR #48 merged to main as `b3f4b76c0c818b3bffb3f6502baa2555c19225dd`, adding the typed Kafka-to-SOC relay and a Kafka offset metadata compatibility fix. PR CI run #201 and post-merge main run #202 both passed 295 tests, with 11 optional tests skipped. Both API and dashboard are live on the deployed main commit and remain configured on Render Free plans; Render logs show API `/healthz` responses returning 200 and the Next.js dashboard reporting Ready. The previous external public smoke report passed 16/16 before this deployment and has not yet been repeated after PR #48. Live Redpanda broker-to-relay runtime validation is still pending. The typed relation taxonomy from [PR #46](https://github.com/Shrulex/chain2wire-soc/pull/46) remains backward compatible; see [implementation linkage](method/IMPLEMENTATION_RESEARCH_LINKAGE.md).
- Application implementation: unchanged by this branch.

## Branch isolation

Merge this branch only when the literature notes and research protocol have been reviewed. Application work continues independently on main or a separate implementation branch.
