# Chain2Wire-SOC — research workspace

**Reconciled to application main:** 6718e89a1483be56c60e03796670fcbd83d56eec (14 December 2026; PR #170 adds LIVE worker offset fail-stop safety).
**Purpose:** research design, literature synthesis, dataset governance and reproducible evaluation planning for the Chain2Wire-SOC engineering platform. This directory is not a second runtime implementation.

## Research question

Does explicit, auditable cross-source provenance correlation plus independently measured deterministic verification improve the precision, recall/coverage and auditability of multi-stage security investigation compared with isolated detectors, endpoint/time-window correlation and text-only alert triage?

The core contribution is a falsifiable evidence-governance hypothesis, not a claim that the project already outperforms prior work. Exact identifiers and evidence references are the conservative correlation contract; their expected trade-off is fewer unsupported joins but potentially more orphaned evidence. That trade-off must be measured.

## Engineering baseline

Application main includes one shared typed SOC engine with isolated SOC_MODE=demo and SOC_MODE=live runtime profiles. PR #146 merged the unified implementation. PR #155 added fixed-tenant PostgreSQL RLS and LIVE database recovery acceptance; PR #158 verified DEMO role/RLS/reset privileges; PR #159 verified an in-cluster LIVE S3-compatible backup/restore path. Exact workflow evidence and operational limits are in docs/research/RESEARCH_STATUS_2026-12-14.md and docs/live/PRODUCTION_READINESS.md.

Engineering proof is not empirical security performance. The Render service is a legacy read-only synthetic showcase. The new interactive DEMO and LIVE profiles are local Compose lab targets. No hosted LIVE/customer telemetry, production SLA, HA, independent security certification, VM-grade hostile-code execution or autonomous enforcement is claimed.

## Literature synthesis

- **Overall architectural comparator:** CrossHound (IEEE TIFS 2026), multi-source host/network provenance correlation and attack-path reconstruction.
- **Package/code analysis:** ProfMal (IEEE/ACM ASE 2025), DySec (IEEE TIFS 2026), MalPacDetector (IEEE TIFS 2025), MalGuard and HERCULE.
- **Encrypted flow:** HyperVision (IEEE/ACM ToN 2024), with TTA/drift treated as context rather than a maliciousness verdict.
- **SOC alert intelligence and provenance PIDS:** Alert2Vec, Ppin, TUMBLER, SheepHunter and Pegasus.
- **Smart contract source/graph analysis:** ContractScanner, VulDet, LLM Dual-View, UCGVulDetector, SmartCFG, HF-Sec and VulCrosser, plus IEEE Access expert-rule work.

The linked shortlist covers 20 IEEE works. It is a focused literature screen, not a systematic review or novelty proof. Reported metrics are attributed to their authors; never restate them as Chain2Wire results.

## Dataset and model status

**No balanced, independently label-audited public dataset has been admitted for model-performance evaluation. No public-dataset model/checkpoint has been trained, and no Chain2Wire real-world detection metric is claimed.**

- OpenSSF and Datadog are positive-only SBOM/threat-intelligence context, not balanced classifier datasets.
- DIVE has a verified feature/label ID join and a conservative opcode-feature family/time split, but its eight labels are tool-voted and it has no separate verified-safe class. At most, an exploratory model can measure agreement with those weak labels; it cannot establish true vulnerability detection.
- SmartBugs Curated is 143/143 parser imports and weak vulnerable-line localization only. Source licences remain unreviewed; unannotated code is not verified safe.
- Corrected OpTC Version 1.0 (DOI 10.57745/UXCWOC) is a candidate for a bounded cross-layer experiment, subject to Custom Dataset Terms review, exact file/member inventory, checksums, label-method audit and event-to-ground-truth mapping. Its smallest daily TAR is 12.5 GB; some exceed 100 GB. No files were acquired and the current profiler does not process TAR directly.
- **SynthChain (DOI 10.5281/zenodo.18481572)** is a newly screened candidate for a controlled software-supply-chain cross-source provenance experiment. The v1 Zenodo record declares CC BY 4.0 and lists a 48.7 MB ZIP, but the archive was not acquired or inspected and no SHA-256/member manifest exists. Its seven controlled scenarios and manually verified IOC/chain annotations may support a bounded scenario-grouped provenance-graph versus tabular ablation after schema, rights and label-provenance audit. It is synthetic, not enterprise ground truth; it does not automatically supply PR/build provenance or independent R2 verifier labels. See the [SynthChain admission gate](../docs/research/SYNTHCHAIN_DATASET_ADMISSION_GATE_2026-12-26.md). The later CCS evaluation artifact (DOI 10.5281/zenodo.22133645) is a separate release whose exact file-level licence and contents were not verified; do not substitute it without a separate audit.
- LANL is unlabelled and suitable only for schema/identity-coverage work unless separate ground truth is found.
- ASE 2026 NPM, MalwareBench, Mendeley NPM V2 and CESNET-QUIC22 remain constrained/unadmitted for the reasons recorded in the candidate screen.

No model training or evaluation should proceed until the relevant dataset passes the rights, labels, identity, split, privacy and reproducibility gate in the research protocol.

## Contents

- [20-paper IEEE shortlist](literature/IEEE_BASE_PAPER_SHORTLIST.md)
- [PDF access and rights register](literature/PDF_ACCESS_AND_RIGHTS_REGISTER.md)
- [Base-paper comparison and experiment map](literature/CHAIN2WIRE_BASE_PAPER_EXPERIMENT_MAP.md)
- [Candidate dataset screen](datasets/CANDIDATE_DATASET_SCREEN_2026-12-12.md)
- [Original OpTC upstream/errata gate](../docs/research/OPTC_FEASIBILITY_GATE_2026-12-14.md)
- [Corrected OpTC Version 1.0 admission gate](../docs/research/CORRECTED_OPTC_DATASET_GATE_2026-12-14.md)
- [SynthChain admission gate](../docs/research/SYNTHCHAIN_DATASET_ADMISSION_GATE_2026-12-26.md)
- [Pre-registered research protocol](method/RESEARCH_PROTOCOL_2026-12-12.md)
- [Canonical dataset manifest](../docs/research/DATASET_MANIFEST.md)
- [Research status and acceptance matrix](../docs/research/RESEARCH_STATUS_2026-12-14.md)
- [Baseline deep-research gap reconciliation](../docs/research/BASELINE_RESEARCH_GAP_RECONCILIATION_2026-12-14.md)
- [First-review and viva guide](../docs/research/FIRST_REVIEW_AND_VIVA_GUIDE.md)
- [Experiment log](../docs/research/EXPERIMENT_LOG.md)
- [Failure and contradiction register](../docs/research/FAILURE_ANALYSIS.md)
- [Critical examiner acceptance gates](../docs/review/CRITICAL_REVIEW_AND_ACCEPTANCE_GATES.md)

## Zero-purchase and safety constraints

No paid compute, model/API service, cloud database, subscription, payment method, billing activation, dataset purchase or extra hardware is part of this plan. Use bounded ephemeral CI and existing free resources. Do not download large corpora to the researcher's laptop. Do not install or execute untrusted packages. The current fixed-fixture shared-kernel container is not an arbitrary malware sandbox. Preserve negative/null results and never convert unknown/no-advisory/tool-zero labels to verified benign.

## OpTC primary-candidate feasibility screen

A metadata/errata review of the official FiveDirections release is recorded in [the OpTC feasibility gate](../docs/research/OPTC_FEASIBILITY_GATE_2026-12-14.md). It identifies endpoint eCAR, network BRO and the eCAR-BRO bridge carrying `bro-id`, and specifies exact-file hashing, ground-truth mapping, benign-control review, and errata-aware split rules. OpTC remains a candidate, not an admitted benchmark.

## OpTC bounded profiling utility

A dependency-free, bounded JSONL metadata profiler is provided as `python -m eval.optc_profiler`. It hashes user-supplied files and reports schema/timestamp keys, process identifier sentinels, duplicate process objects, module-load hash gaps, FLOW-OPEN acuity anomalies, path styles and candidate eCAR-BRO/BRO exact-string overlap. Its output never assigns attack labels and never considers a candidate field join semantically validated. See the [OpTC feasibility gate](../docs/research/OPTC_FEASIBILITY_GATE_2026-12-14.md) for CLI usage and admission limits.

## DIVE dataset boundary

The DIVE Scientific Data paper (DOI [10.1038/s41597-026-07025-5](https://doi.org/10.1038/s41597-026-07025-5)) documents Power-based multi-tool label aggregation followed by post-hoc validation. These are traceable weak labels, not independent exploit-confirmed ground truth. The dataset licence is CC BY 4.0; the framework code is CC BY-NC 4.0; the article is CC BY-NC-ND 4.0. Keep these scopes distinct. The GitHub framework repository does not itself contain the feature/label dataset tables; the data archive is separately released.

## Corrected OpTC label and rights boundary

The INRIA/DGA/AMIAD [corrected OpTC release](https://doi.org/10.57745/UXCWOC) is a candidate, not an admitted dataset. Its host/network labels are derived from documented attacker context, C2 and PID/process-tree reasoning with manual network-log review; the authors identify future work on three-level malicious / related / benign labels. The Data Gouv deposit uses Custom Dataset Terms and contains large daily TAR files. Do not download or train until its terms and label lineage are audited. See the [corrected OpTC gate](../docs/research/CORRECTED_OPTC_DATASET_GATE_2026-12-14.md).

## OpTC TAR metadata inventory utility

A bounded standard-library helper is available as `python -m eval.optc_tar_inventory`. It hashes a local uncompressed TAR and reports header-only member names, types, declared sizes, link/path risks, duplicate names and filename-based JSONL candidates. The SHA-256 pass reads the archive as opaque bytes, but the inventory pass does not interpret or parse member payloads; nothing is extracted or executed. The default input cap is 16 GiB and the default member cap is 50,000; exceeding the member cap marks the report incomplete. Use only after dataset terms and permitted use are reviewed. No corrected OpTC archive has been acquired or admitted.
