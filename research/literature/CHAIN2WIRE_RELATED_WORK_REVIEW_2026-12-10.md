# Chain2Wire-SOC Related-Work Review Matrix

**Research snapshot:** 10 December 2026  
**Coverage:** 26 scientific works, including 22 IEEE / IEEE-ACM venue records and four additional scientific publications or preprints.  
**Purpose:** map each work to a project subsystem, identify what it supports, and record limitations that affect the Chain2Wire-SOC study design.

This is a structured literature screen, not a claim that all 26 papers have received full-text critical review. The DOI/publisher metadata and accessible abstracts were checked for primary sources cited below; complete author, page, issue, year and full-text checks remain a pre-submission task for entries flagged below. No copyrighted publisher PDF is mirrored into the private repository unless an explicit redistribution licence is established.

## Provenance graphs, APT correlation and network context

| Ref. | Work / venue | Project relevance | Critical reading question / limitation |
|---|---|---|---|
| [1] | HOLMES, IEEE S&P 2019. DOI: [10.1109/SP.2019.00026](https://doi.org/10.1109/SP.2019.00026) | Correlates suspicious information flows and produces high-level APT graphs; foundational support for cross-source graph reasoning. | Which provenance semantics and graph reductions preserve causality? How are false edges, missing events and overhead measured? |
| [2] | CrossHound, IEEE TIFS 2026. DOI: [10.1109/TIFS.2026.3734719](https://doi.org/10.1109/TIFS.2026.3734719) | Overall architecture base: host/network provenance linkage and attack-path reconstruction. | The paper uses five-tuples and temporal proximity. Compare this to explicit event lineage; do not assume temporal matching is equivalent to authenticated build/container provenance. |
| [18] | NetGuardian / “A Principled Approach for Detecting APTs in Massive Networks via Multi-Stage Causal Analytics,” IEEE INFOCOM 2025. DOI: [10.1109/INFOCOM55648.2025.11044565](https://doi.org/10.1109/INFOCOM55648.2025.11044565) | Multi-stage network anomaly correlation and attack-path threat scoring. | The study merges real traffic with simulated APT scenarios; inspect how simulated labels, temporal correlation and training/test separation are handled. |
| [19] | Y. Tian, G. Xin, C. Wang, T. Chen, Y. Wei, and J. Wang, “RDD: Real-Time Dynamic Detection of APT Attacks Based on Provenance Graph Matching,” IEEE MSN 2025, pp. 245–253. DOI: [10.1109/MSN69125.2025.00040](https://doi.org/10.1109/MSN69125.2025.00040) | Streaming provenance-graph matching and sequential evidence accumulation. | Posterior/probability semantics require calibration and assumptions about evidence dependence; the paper's three-dataset evaluation is not directly comparable to the synthetic Chain2Wire matrix. |
| [25] | UNSW-NB15, IEEE MilCIS 2015. DOI: [10.1109/MilCIS.2015.7348942](https://doi.org/10.1109/MilCIS.2015.7348942) | Historical network IDS dataset reference and dataset-governance context. | Dataset age, capture-generation, label semantics, feature artifacts and split leakage constrain claims of modern encrypted traffic generalization. |

## Software supply-chain and package analysis

| Ref. | Work / venue | Project relevance | Critical reading question / limitation |
|---|---|---|---|
| [3] | ProfMal, IEEE/ACM ASE 2025. DOI: [10.1109/ASE63991.2025.00042](https://doi.org/10.1109/ASE63991.2025.00042) | Static/dynamic package behavior graphs; strongest method-specific package subsystem comparator. | Examine object-sensitive analysis, unresolved call resolution, package sample construction and real-world confirmation scope. The reported F1 and detected package counts are paper-specific, not directly comparable to this project. |
| [4] | R. Shariffdeen, B. Hassanshahi, M. Mirchev, A. El Husseini, and A. Roychoudhury, “Detecting Python Malware in the Software Supply Chain with Program Analysis,” IEEE/ACM ICSE-SEIP 2025, pp. 203–214. DOI: [10.1109/ICSE-SEIP66354.2025.00024](https://doi.org/10.1109/ICSE-SEIP66354.2025.00024) | Python inter-package dependency analysis and reduction of package-detector false positives. | Validate ecosystem-specific assumptions and package/maintainer/source-family splits; paper-reported F1 is not comparable without aligning datasets and split units. |
| [5] | MalPacDetector, IEEE TIFS 2025. DOI: [10.1109/TIFS.2025.3580336](https://doi.org/10.1109/TIFS.2025.3580336) | LLM-assisted feature generation and dynamic malicious npm package detection. | Inspect dataset novelty, duplicate fragments, ground-truth confirmation, feature-generation leakage and temporal generalization. |
| [6] | Liang et al., “Detecting Malicious Packages in PyPI and NPM by Clustering Installation Scripts,” IEEE TSE 2026. DOI: [10.1109/TSE.2025.3618952](https://doi.org/10.1109/TSE.2025.3618952) | Installation-script clustering across two ecosystems. | Assess package version clusters, copied scripts, obfuscation and independent label evidence. |
| [7] | “One Detector Fits All,” IEEE ACSAC 2025. DOI: [10.1109/ACSAC67867.2025.00053](https://doi.org/10.1109/ACSAC67867.2025.00053) | Robust/adaptive package detection across PyPI and enterprise contexts. | Evaluate cross-domain shifts and what transfers between package sources; do not assume ecosystem portability without split controls. |
| [8] | Ladisa et al., cross-language npm/PyPI malicious-package detection, arXiv:2310.09571 (2023). | Cross-ecosystem generalization and common package behavior. | Preprint, not an IEEE journal paper; distinguish source-domain representation from independently validated transfer. |

## Encrypted traffic, concept drift and adaptation

| Ref. | Work / venue | Project relevance | Critical reading question / limitation |
|---|---|---|---|
| [9] | HyperVision, IEEE/ACM ToN 2024. DOI: [10.1109/TNET.2024.3370851](https://doi.org/10.1109/TNET.2024.3370851) | Flow-interaction graphs for unknown encrypted malicious traffic. | Confirm the observation model, graph construction, capture-level splits and how “unknown” maliciousness is labelled. |
| [10] | Concept-drift-resilient NIDS survey, IEEE Access 2026. DOI: [10.1109/ACCESS.2026.3691262](https://doi.org/10.1109/ACCESS.2026.3691262) | Survey basis for drift detection, chronological evaluation and adaptation. | Separate drift detection from attack classification; the survey does not establish that every detected distribution shift is malicious. |
| [20] | Stream-learning IDS for concept-drifting traffic, IEEE CSNet 2022. DOI: [10.1109/CSNet56116.2022.9955620](https://doi.org/10.1109/CSNet56116.2022.9955620) | Incremental stream-learning and new-traffic identification. | Inspect labelled-feedback assumptions, drift speed, resource cost and whether only a subset of traffic is labelled. |
| [21] | DSALSTM, IEEE ICFTIC 2025. DOI: [10.1109/ICFTIC68075.2025.11324708](https://doi.org/10.1109/ICFTIC68075.2025.11324708) | Concept-drift detection and adaptive LSTM comparison. | Distinguish statistical shift, concept shift and attack labels; check streaming vs static results and adaptation triggers. |
| [22] | A. R. Ridoy and A. K. Biswas, “Adaptive Intrusion Detection Systems: Leveraging Meta-Learning for Improved Cybersecurity,” *IEEE Transactions on Network and Service Management*, vol. 23, pp. 5662–5677, 2026. DOI: [10.1109/TNSM.2026.3706597](https://doi.org/10.1109/TNSM.2026.3706597) | Meta-learning as an alternative to fixed model retraining. | Audit task-distribution assumptions, low-shot labelled-feedback requirements, adaptation leakage, calibration and catastrophic forgetting. |
| [23] | S. Barrett, L. Li, G. Dorai, and S. Rajaganapathy, “FIRCE: A Framework for Intrusion Response and Conformal Evaluation,” IEEE SmartNets 2026. DOI: [10.1109/SmartNets69662.2026.11604738](https://doi.org/10.1109/SmartNets69662.2026.11604738) | Conformal evaluation, uncertainty and adaptive chunking under drift. | Check calibration and retraining gates; the described testbed includes simulated attack/drift conditions, so distinguish drift detection from independently labelled attack detection. |
| [26] | Paxson, “Bro: A System for Detecting Network Intruders in Real-Time,” *Computer Networks*, 1999. DOI: [10.1016/S1389-1286(99)00112-7](https://doi.org/10.1016/S1389-1286(99)00112-7) | Event-engine / policy separation and extensible network monitoring. | Historical architectural foundation, not a contemporary encrypted-traffic detector benchmark. |

## Smart-contract analysis, datasets and verification

| Ref. | Work / venue | Project relevance | Critical reading question / limitation |
|---|---|---|---|
| [11] | Slither, IEEE/ACM WETSEB 2019. DOI: [10.1109/WETSEB.2019.00008](https://doi.org/10.1109/WETSEB.2019.00008) | Static-analysis framework and contract intermediate representation. | Tool output is a candidate warning, not a proof of exploitability; pin tool and compiler versions. |
| [12] | SmartBugs, IEEE/ACM ASE 2020. DOI: [10.1145/3324884.3415298](https://doi.org/10.1145/3324884.3415298) | Reproducible multi-tool execution and smart-contract analysis harness. | Tool diversity does not make consensus labels independent; audit configuration and version drift. |
| [13] | Cai et al., standards-based reentrancy detection, IEEE TIFS 2025. DOI: [10.1109/TIFS.2025.3551535](https://doi.org/10.1109/TIFS.2025.3551535) | Domain rules for reentrancy and standards-aware contract checking. | Inspect rule coverage, standards assumptions, false positives and applicability outside the chosen contract standard. |
| [14] | B. Wang, S. Li, X. Yuan, X. Xie, J. Wang, T. Li, and W. Wang, “ContractScanner: Detecting and Localizing Vulnerabilities of Smart Contracts via Graph-Based Semantic Modeling of Source Code,” *IEEE Transactions on Network Science and Engineering*, vol. 13, pp. 4093–4106, 2026 (IEEE metadata gives online publication 27 June 2025). DOI: [10.1109/TNSE.2025.3583926](https://doi.org/10.1109/TNSE.2025.3583926) | Graph-based semantic modeling, contract-level classification and vulnerability localization. | Preserve the online-first versus final volume-year distinction; inspect clone splits and localization evidence rather than copying the reported F1 into cross-paper comparisons. |
| [15] | DIVE, *Scientific Data* 2026. DOI: [10.1038/s41597-026-07025-5](https://doi.org/10.1038/s41597-026-07025-5) | Candidate Solidity dataset with multiple vulnerability labels and pre/post-deployment features. | Tool-voted labels are not independent manual ground truth; verify archival version, file hashes and separate dataset/framework reuse terms. Not admitted yet. |
| [16] | Q. Nguyen, T. Vu, M. Pham, K. Nguyen, and C. Tran, “When Datasets Deceive: Exposing Overlap in Smart Contract Vulnerability Detection,” *ICT Express*, online 9 February 2026. DOI: [10.1016/j.icte.2026.02.002](https://doi.org/10.1016/j.icte.2026.02.002) | Direct evidence that function overlap can inflate smart-contract detection results. | The article reports over 34% function-level train/test overlap in examined datasets; audit its overlap definition and independently review the data availability and licensing before using its benchmark. |
| [24] | H. Liu, Y. Tong, S. Ji, and P. Zhang, “Smart Contract Reentrancy Vulnerability Localization Using Explainable Graph Neural Networks,” IEEE COMPSAC 2025, pp. 1126–1135. DOI: [10.1109/COMPSAC65507.2025.00145](https://doi.org/10.1109/COMPSAC65507.2025.00145) | Opcode attributed-control-flow graphs, GNN detection and explainable localization. | Check top-k localization metrics, vulnerability family coverage and dataset clone contamination. |

## Security operations, evidence narrative and decision support

| Ref. | Work / venue | Project relevance | Critical reading question / limitation |
|---|---|---|---|
| [17] | Cognitive SOC, IEEE BigData 2025. DOI: [10.1109/BigData66926.2025.11401968](https://doi.org/10.1109/BigData66926.2025.11401968) | Multi-agent LLM evidence-backed narrative and citations. | Measure evidence coverage and unsupported claims on the same incident cases; narrative quality is not a deterministic verdict. |

## Synthesis and project-specific research gap

The reviewed works support the component choices: provenance graphs for attack reconstruction [1], [2], [18], [19]; package behavior and inter-package analysis [3]–[8]; encrypted-flow interaction and drift-aware monitoring [9], [10], [20]–[23]; smart-contract analysis and reproducible tooling [11]–[16], [24]; and evidence-linked LLM narratives [17]. They do not, individually, validate a single end-to-end decision contract connecting all these modalities.

The main study should therefore not claim novelty merely from combining GNNs, flow features, static analyzers and LLM agents. The sharper research question is whether a typed, provenance-conditioned, verifier-gated SOC pipeline can keep association semantics explicit and reduce unsupported automated dispositions compared with (a) isolated detector alerts, (b) broad any-ID OR correlation, (c) weak-ID fallback, and (d) text-only triage. This must be evaluated with group-disjoint data, producer-authenticated identifiers, independently reviewed labels, deterministic verifier outcomes, and an explicit human-review state.

## Reading and bibliographic status

- The IEEE/IEEE-ACM count is 22 of 26 references. Other sources are the arXiv preprint [8], *Scientific Data* [15], *ICT Express* [16], and *Computer Networks* [26].
- The strongest directly relevant method bases are CrossHound [2] for overall provenance correlation and ProfMal [3] for package/code behavior graphs.
- The strongest cautionary works are the concept-drift survey [10] for temporal evaluation and the dataset-overlap study [16] for leakage controls.
- Publisher/author/institution metadata and accessible abstracts were checked for the cited sources. Complete full-text critical reading, page/issue reconciliation and backward/forward citation chaining remain pending across the set. The previously incomplete author lists for [4], [14], [16], [19], [22], [23], and [24] have now been filled from publisher or author/institution records. ContractScanner is listed in volume 13 (2026), with IEEE metadata recording online publication on 27 June 2025; both dates are preserved rather than collapsed into one.
- Do not report source papers' F1 values as comparable project baselines without aligning datasets, labels, units of analysis, splits, prevalence and evaluation metrics.
- No paper PDF, dataset archive, or malware package is copied or downloaded by this literature matrix.
