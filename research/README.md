# Chain2Wire-SOC research workspace

This branch is deliberately separate from the runnable application branch. It contains the paper-planning record, IEEE literature shortlist, critical reading notes, proposed research gap, pre-registration plan, evidence ledger, bibliography, and figure plan. It does not change runtime services, dashboard code, APIs, deployment configuration, or CI.

## Working base paper

**PROFMAL: Detecting Malicious NPM Packages by the Synergy between Static and Dynamic Analysis** (Yiheng Huang et al., 40th IEEE/ACM International Conference on Automated Software Engineering, 2025; DOI: [10.1109/ASE63991.2025.00042](https://doi.org/10.1109/ASE63991.2025.00042)).

Reason: it is the closest methodological match to Chain2Wire-SOC's supply-chain side. It constructs unified package behavior graphs by combining static analysis with dynamic evidence, then applies graph learning. It is a strong starting point for the package-analysis strand.

This is a **provisional base paper for method design**, not a claim that Chain2Wire-SOC reproduces PROFMAL or has already surpassed it. Its PDF is author-hosted at [the Fudan research page](https://chenbihuan.github.io/paper/ase25-huang-profmal.pdf). No reuse licence was confirmed in the PDF/source record, so this branch links it instead of re-hosting a copy.

## Five-paper reading set

1. **PROFMAL (2025)** — static/dynamic evidence fusion and behavior graphs for malicious npm packages. Primary base paper.
2. **MalPacDetector (2025)** — LLM-derived features and false-positive/false-negative evaluation for malicious npm packages. Useful comparator; its IEEE page marks a Creative Commons licence.
3. **DySec (2026)** — eBPF install-time telemetry for PyPI packages, with system-call, network, filesystem, and resource features. Strong runtime-observability reference.
4. **HyperVision (2024)** — graph-based detection of unknown encrypted malicious traffic using flow-interaction patterns. Main network-layer reference.
5. **A Smart Contract Vulnerability Detection Mechanism Based on Deep Learning and Expert Rules (2023)** — graph learning plus staged expert-rule/EVM checking. Solidity and deterministic-verification reference.

Full citations, fit, limitations, and PDF-access notes are in the literature folder.

## Research question carried forward

Does provenance-conditioned fusion of code-graph evidence, privacy-preserving runtime/flow observations, and independently measured deterministic verification improve multi-stage attack detection and reduce unsupported SOC dispositions compared with isolated detectors and text-only triage?

The central comparison must be tested, not presumed. A passing synthetic demo, a passing unit test, or a KSWIN drift flag is not evidence of real-world malicious-traffic detection.

## Work status

- Literature metadata and abstract/method screening: started; five IEEE-published candidates recorded.
- Full-text critical read: PROFMAL author-hosted 13-page PDF inspected; method, dataset selection, evaluation, ablations, overhead, and stated limitations recorded.
- PDF mirroring: not done. Only copies with an explicit redistribution licence may be committed. Private repository access does not erase copyright restrictions.
- Research hypotheses and preregistered experiment plan: drafted.
- Dataset admission: unchanged; no public dataset is approved for primary training, and no data or model has been acquired/trained.
- Results: no real-world detection-performance result exists yet.
- Application implementation: unchanged by this branch.

## Branch isolation

Merge this branch only when the literature notes and research protocol have been reviewed. Application work continues independently on main or a separate implementation branch.
