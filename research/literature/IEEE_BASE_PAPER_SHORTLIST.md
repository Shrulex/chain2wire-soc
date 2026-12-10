# IEEE base-paper shortlist for Chain2Wire-SOC

**Screening date:** 2026-12-10.  
**Selection basis:** direct fit to the project charter's multi-source provenance, software/package analysis, runtime telemetry, encrypted network evidence, deterministic verification, Solidity and SOC investigation layers. These are five primary IEEE options, not a claim that the literature review is exhaustive.

## Recommendation: CrossHound is the overall base paper; PROFMAL is the package-analysis base

**Primary whole-system foundation: CrossHound (IEEE TIFS 2026).** It is the closest match to the overall cross-source provenance/host-network correlation and attack-path reconstruction question. Its method and public source have now been inspected. A key distinction is that CrossHound's inspected correlator uses IP five-tuples plus a temporal window, whereas Chain2Wire's charter requires explicit PR/commit/build/container/event/alert identifiers or exact evidence references and forbids time proximity alone as proof of causality.

**Primary package-analysis foundation: PROFMAL (IEEE/ACM ASE 2025).** It is the closest match for the package/code strand: static behaviour graphs enriched by observed runtime resolution, followed by graph classification.

The correct research position is to use CrossHound to frame multi-source provenance correlation, PROFMAL to ground package static/dynamic graph analysis, and test whether Chain2Wire's stricter provenance and deterministic-verification contract provides measurable benefits. Neither paper's headline metrics are Chain2Wire results.

## Five primary options

### 1. CrossHound: Multi-Source Provenance Correlation for Advanced Persistent Threat Detection and Investigation

- **Authors:** Jiaping Gui, Yixin Zhou, Xianggeng Zhu, Xiaohan Li, Xiaofan Xu, Cunqing Hua, Ping Du.
- **Venue:** IEEE Transactions on Information Forensics and Security, Volume 21, pp. 8750–8765.
- **Publication date:** 17 September 2026.
- **DOI:** [10.1109/TIFS.2026.3734719](https://doi.org/10.1109/TIFS.2026.3734719).
- **IEEE record:** [IEEE Xplore document 11695229](https://ieeexplore.ieee.org/document/11695229/).
- **PDF:** [IEEE Xplore article / Download PDF](https://ieeexplore.ieee.org/document/11695229/). A lawful public author PDF was not located during this screening; the publisher PDF may require IEEE or institutional access.
- **Released code:** [01WarpDrive/CROSSHOUND](https://github.com/01WarpDrive/CROSSHOUND).
- **Method:** decoupled anomaly detection on host and network provenance graphs; cross-source correlation with IP five-tuples and temporal proximity; attack-path reconstruction as a Steiner Tree Problem (STP).
- **Reported evidence:** the IEEE abstract reports 3–18% higher F1 scores than compared state-of-the-art baselines, 29% fewer false positives, and reconstruction of 97% of OpTC attack steps. These are the authors' results on their datasets and setup.
- **Fit:** strongest overall foundation for fragmented host/network traces, provenance-based correlation, investigation and attack-path reconstruction.
- **Important difference:** the inspected released `investigate/match.py` uses endpoint tuples and temporal windows to match host FLOW events to network events. Chain2Wire's architecture deliberately disallows timestamp-only causal links and requires explicit stable IDs or exact evidence references. This difference is a clear, testable research question—not proof of superiority.
- **Implementation/reuse limitations:** the public repository has no visible top-level licence in the tree inspected on 2026-12-10; do not copy its source, datasets, checkpoints or figures without permission. The pinned environment includes Python 3.8, PyTorch 1.12.1+CUDA 11.6 and DGL 1.0.0; it is not a drop-in CPU/free-resource deployment path. OpTC/LANL data rights must be reviewed separately.
- **Decision:** **best overall base paper** for cross-source provenance architecture and attack investigation. Read alongside PROFMAL for software package analysis.

### 2. PROFMAL: Detecting Malicious NPM Packages by the Synergy between Static and Dynamic Analysis

- **Authors:** Yiheng Huang, Wen Zheng, Susheng Wu, Bihuan Chen, You Lu, Zhuotong Zhou, Yiheng Cao, Xiaoyu Li, Xin Peng.
- **Venue:** 40th IEEE/ACM International Conference on Automated Software Engineering (ASE 2025), 16–20 November 2025; IEEE Xplore record added 28 January 2026.
- **DOI:** [10.1109/ASE63991.2025.00042](https://doi.org/10.1109/ASE63991.2025.00042).
- **IEEE record:** [IEEE Xplore document 11334642](https://ieeexplore.ieee.org/document/11334642/).
- **PDF:** [author-hosted 13-page PDF](https://chenbihuan.github.io/paper/ase25-huang-profmal.pdf).
- **Research artifact:** [authors' ProfMal implementation repository](https://github.com/yiheng98/ProfMal). Check its current licence, pinned dependencies, and artifact version before attempting reproduction; the repository's existence does not itself grant permission to reuse third-party datasets or execute packages.
- **Method:** script/entry-file analysis; code property/behaviour graph using control-flow and data-dependency relationships; call-graph-assisted interprocedural analysis; object-sensitive API resolution; dynamic augmentation of statically unresolved behaviour; sensitivity scoring; Heterogeneous Graph Transformer classifier.
- **Reported evidence:** the authors report 92.4% F1 on their curated benchmark and 496 newly confirmed malicious npm packages in a three-month monitoring exercise. Their deployment table reports 692 flagged, 496 confirmed, and its own false-positive/false-negative estimates. Dynamic augmentation increases measured per-package analysis time from 115.7s to 179.5s.
- **Fit:** strongest method reference for joining static code graph evidence with observed package runtime behaviour.
- **Important limitations:** scope focuses on install/import-time behaviour; packages that could not execute in their environment were excluded from some dynamic evaluation; environment and dependency constraints affect behaviour triggering; system-level context is limited. The benchmark's split unit needs scrutiny for package-family and source-family leakage.
- **How Chain2Wire extends it:** PR/commit/build/container provenance, separate encrypted-flow evidence, deterministic syscall/connect/transfer verification, Solidity/EVM path, and fail-closed SOC dispositions.
- **Decision:** **best package/code analysis base paper** and closest technical foundation for the M2/M4 subsystem. Do not describe the whole project as "PROFMAL plus a dashboard."

### 3. DySec: A Machine Learning-Based Dynamic Analysis for Detecting Malicious Packages in PyPI Ecosystem

- **Authors:** Sk Tanzir Mehedi, Chadni Islam, Gowri Sankar Ramachandran, Raja Jurdak.
- **Venue:** IEEE Transactions on Information Forensics and Security, Volume 21, pp. 1316–1331.
- **Publication date:** 14 January 2026.
- **DOI:** [10.1109/TIFS.2026.3654388](https://doi.org/10.1109/TIFS.2026.3654388).
- **IEEE record:** [IEEE Xplore document 11352995](https://ieeexplore.ieee.org/document/11352995/).
- **PDF:** [arXiv author preprint PDF v1](https://arxiv.org/pdf/2503.00324); [arXiv record](https://arxiv.org/abs/2503.00324). The final IEEE version is listed on IEEE Xplore. The arXiv v1 page links its explicit CC BY 4.0 licence; this is an author preprint, not the final IEEE PDF.
- **Method:** eBPF kernel/user-level probes observe install-time package behaviour. The paper describes 36 runtime features spanning system calls, network traffic, resource usage, directory access and installation patterns.
- **Reported evidence:** the final IEEE abstract reports a 14,271-package dataset including 7,127 malicious traces, 96% accuracy and less than 0.5s ML inference latency after feature extraction.
- **Fit:** informs runtime system-call and network instrumentation, especially the project's strace/controlled-sinkhole evidence semantics.
- **Important limitation:** eBPF requires privileged Linux instrumentation and cannot be equated with Chain2Wire's present fixed-fixture verifier. The current system has not replicated DySec or trained a model on its corpus.
- **Decision:** runtime-observability reference and future comparator, not the overall base paper.

### 4. Flow Interaction Graph Analysis: Unknown Encrypted Malicious Traffic Detection (HyperVision)

- **Authors:** Chuanpu Fu, Qi Li, Ke Xu.
- **Venue:** IEEE/ACM Transactions on Networking, Volume 32, Issue 4, August 2024, pp. 2972–2987.
- **DOI:** [10.1109/TNET.2024.3370851](https://doi.org/10.1109/TNET.2024.3370851).
- **IEEE record:** [IEEE Xplore document 10474390](https://ieeexplore.ieee.org/document/10474390/).
- **PDF:** [author-hosted PDF](https://lovexl-oss.oss-cn-beijing.aliyuncs.com/halo/24-TON-Flow_Interaction_Graph_Analysis_Unknown_Encrypted_Malicious_Traffic_Detection.pdf). The copy states personal use is permitted and republication/redistribution requires IEEE permission; do not mirror it.
- **Method:** unsupervised graph learning over flow-interaction patterns to detect unknown encrypted malicious traffic without needing labels for each specific attack type.
- **Reported evidence:** the abstract reports experiments over 140 attacks, 13.9% accuracy improvement over compared state of the art, 15.82 Mpps throughput and 0.29s average detection latency.
- **Fit:** strongest network-layer reference for encrypted-flow interactions and unknown traffic families.
- **Important limitation:** it does not address software build provenance, package behaviour or independent exploit verification. Chain2Wire's KSWIN drift signal remains distribution-change context, not a malicious-traffic verdict.
- **Decision:** encrypted-traffic reference.

### 5. A Smart Contract Vulnerability Detection Mechanism Based on Deep Learning and Expert Rules

- **Authors:** Zhenpeng Liu, Mingxiao Jiang, Shengcong Zhang, Jialiang Zhang, Yi Liu.
- **Venue:** IEEE Access, Volume 11, pp. 77990–77999.
- **Publication date:** 24 July 2023.
- **DOI:** [10.1109/ACCESS.2023.3298048](https://doi.org/10.1109/ACCESS.2023.3298048).
- **IEEE record:** [IEEE Xplore document 10190630](https://ieeexplore.ieee.org/document/10190630/).
- **PDF:** [IEEE Access PDF](https://ieeexplore.ieee.org/stampPDF/getPDF.jsp?arnumber=10190630). The author version identifies CC BY-NC-ND 4.0; do not modify the paper and verify exact licence conditions before any redistribution.
- **Method:** staged smart-contract security method combining deep-learning detection, expert-rule checks and EVM/runtime checking.
- **Fit:** relevant to Chain2Wire's Solidity graph and independent Foundry invariant verifier. It provides a comparison for learned candidate detection plus deterministic checks.
- **Important limitation:** it does not cover package provenance, encrypted flow or cross-layer SOC correlation. Its reported metrics are not transferable to this project.
- **Decision:** smart-contract and deterministic-verification reference.

## Other important candidates (not part of the five primary options)

- **MalPacDetector: An LLM-Based Malicious NPM Package Detector**, IEEE TIFS 2025, DOI [10.1109/TIFS.2025.3580336](https://doi.org/10.1109/TIFS.2025.3580336), IEEE record [11037372](https://ieeexplore.ieee.org/document/11037372/). Useful LLM-assisted package feature-generation comparator; accessible author-version text carries CC BY 4.0. Its authors disclose that LLM feature generation used all malicious samples before the subsequent train/test split, a potential leakage risk. See [critical review](MALPACDETECTOR_CRITICAL_REVIEW.md).
- **A Unified Log-Processing Framework for Multi-Source SIEM-Based Intrusion Detection**, IEEE CNS 2026, DOI [10.1109/CNS69863.2026.11720908](https://doi.org/10.1109/CNS69863.2026.11720908). Correlates DNS, web, auth, process and network-flow evidence in a shared temporal interaction representation. Strong additional SOC-related work, but full PDF was not available in this screening.
- **Deepro: Provenance-based APT Campaigns Detection via GNN**, IEEE TrustCom 2022, DOI [10.1109/TrustCom56396.2022.00106](https://doi.org/10.1109/TrustCom56396.2022.00106). Uses GNNs on provenance graphs to detect process, file and network entities and reconstruct APT campaigns. Adds important provenance graph background.

## Final recommendation

For the project-wide IEEE paper, use **CrossHound as the main architectural base** and **PROFMAL as the package/code method foundation**. CrossHound is the closest match for multi-source host/network provenance and path reconstruction; PROFMAL grounds the package static/dynamic graph strand. DySec, HyperVision and Liu et al. cover runtime telemetry, encrypted-flow graph analysis and the Solidity verifier path.

A key research comparison is CrossHound's tuple-plus-time-window linkage versus Chain2Wire's stricter explicit-identifier correlation. Test this under clock skew, address/port reuse, NAT, delayed logs, missing IDs and orphan evidence. Do not assume that strict identity linkage is superior: measure false-link precision and evidence-coverage/recall trade-offs.

The related-work search is still a scoping review, not exhaustive. Novelty claims require the additional provenance, causal attack-graph and runtime-verification literature listed in SEARCH_PROTOCOL.md. MalPacDetector's author-version threat-to-validity note is tracked separately rather than silently treating its reported benchmark as leakage-free.
