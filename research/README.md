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

- Literature metadata and abstract/method screening: initial five-paper IEEE shortlist recorded; CrossHound is the overall architectural base and PROFMAL the package-analysis base.
- Full-text critical read: PROFMAL author-hosted 13-page PDF inspected. CrossHound abstract and released code/docs inspected; its host/network matching, temporal-window rule, STP approximation, dependency stack and lack of visible source licence recorded.
- PDF mirroring: not done. Only copies with an explicit redistribution licence may be committed. Private repository access does not erase copyright restrictions.
- Research hypotheses and experiment plan: drafted. The executable [synthetic correlation stress protocol](method/CORRELATION_STRESS_PROTOCOL.md) compares the current explicit-ID/evidence-reference OR rule, a research-only build/container conflict-aware variant, tuple-only and tuple-plus-time baselines, and scenario/time negative controls. The expanded 2,000-pair seed-42 run passed 17 tests; it measured 0 false links / 0.900 recall for the strict variant on the designed matrix, with all remaining misses caused by absent lineage. Exact metrics, hashes, limits and artifact details are in the [reproducibility log](REPRODUCIBILITY_LOG.md) and [machine-readable evidence](evidence/correlation-build-container-stress-2026-12-10-seed42.json). These are synthetic mechanism results, not real-world SOC performance.
- Dataset admission: no external corpus is admitted and no public data has been acquired or trained. The [dataset admission register](DATASET_ADMISSION_REGISTER.md) separates subsystem candidates from the synthetic end-to-end provenance/triage evaluation. DIVE is the lead Solidity candidate but remains blocked pending immutable record/checksum, source-rights, label and leakage-group review; Datadog is a separately gated package candidate; CESNET-QUIC22 remains rights-blocked.
- Results: no real-world detection-performance result exists yet.
- Application implementation: unchanged by this branch.

## Branch isolation

Merge this branch only when the literature notes and research protocol have been reviewed. Application work continues independently on main or a separate implementation branch.
