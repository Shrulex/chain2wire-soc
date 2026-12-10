# IEEE base-paper shortlist for Chain2Wire-SOC

**Screening date:** 2026-12-10  
**Selection basis:** relevance to the project charter's code/provenance, runtime verification, encrypted flow, Solidity, and SOC-decision layers. Papers are not ranked solely on headline accuracy.

## Recommendation

**Primary methodological anchor: PROFMAL (2025).**

PROFMAL most closely matches the core software-supply-chain research problem: static program evidence is enriched with observed runtime behavior, combined into a unified graph, and classified. It is an excellent method-level foundation for designing the package-analysis strand.

However, PROFMAL does not cover the entire Chain2Wire-SOC thesis. It does not provide the project's explicit PR/commit/build/container correlation graph, its separate encrypted-flow evidence path, the exact syscall/connect/confirmed-transfer evidence semantics, Solidity invariant verification, or the deterministic Investigator-Challenger-Judge disposition gate. Chain2Wire-SOC should therefore be framed as a cross-layer, evidence-governed extension, not as a reimplementation of PROFMAL.

## Ranked candidates

### 1. PROFMAL: Detecting Malicious NPM Packages by the Synergy between Static and Dynamic Analysis

- **Authors:** Yiheng Huang, Wen Zheng, Susheng Wu, Bihuan Chen, You Lu, Zhuotong Zhou, Yiheng Cao, Xiaoyu Li, Xin Peng.
- **Venue:** 40th IEEE/ACM International Conference on Automated Software Engineering (ASE 2025), 16-20 November 2025; IEEE Xplore record added 28 January 2026.
- **DOI:** [10.1109/ASE63991.2025.00042](https://doi.org/10.1109/ASE63991.2025.00042).
- **IEEE record:** [IEEE Xplore document 11334642](https://ieeexplore.ieee.org/document/11334642/).
- **PDF:** [author-hosted 13-page PDF](https://chenbihuan.github.io/paper/ase25-huang-profmal.pdf).
- **Method:** script/entry-file analysis; code property/behavior graph built from control-flow and data-dependency information; call-graph-assisted interprocedural analysis; object-sensitive API resolution; dynamic augmentation of statically unresolved behavior; sensitivity scoring; Heterogeneous Graph Transformer classifier.
- **Reported evidence:** the authors report a 92.4% F1 score on their curated benchmark and report 496 newly confirmed malicious npm packages in a three-month real-world monitoring exercise. Their deployment table reports 692 flagged packages, 496 confirmed, a 28.3% false-positive rate under that evaluation's definition, and 6.2% false-negative rate relative to the pooled detections considered by the authors. Dynamic augmentation increases measured per-package analysis time from 115.7s to 179.5s (55.1%).
- **Fit:** strongest direct foundation for merging static code relationships and observed behavior rather than treating detector outputs as independent votes.
- **Important limitations:** scope is primarily installation/import-time package behavior; the dataset removes packages that could not be dynamically executed and filters behavior not triggered at those lifecycle stages; environment/platform/dependency constraints affect execution; the authors identify missing system-level analysis as a source of false positives. The benchmark's cross-validation split unit needs careful inspection before using its headline result as a strict leakage-resistant comparison.
- **How Chain2Wire extends it:** explicit evidence provenance across PR/commit/build/container, separate metadata-only encrypted-flow analysis, independent deterministic verification (syscall attempt vs successful connection vs sinkhole-confirmed bytes), contract/EVM invariant path, and fail-closed SOC disposition.
- **Decision:** primary base paper for architecture/method design; benchmark comparisons must be independently reproduced on approved data.

### 2. MalPacDetector: An LLM-Based Malicious NPM Package Detector

- **Authors:** Jian Wang, Zhen Li, Jixiang Qu, Deqing Zou, Shouhuai Xu, Ziteng Xu, Zhenwei Wang, Hai Jin.
- **Venue:** IEEE Transactions on Information Forensics and Security, Volume 20, pp. 6279-6291, publication date 16 June 2025.
- **DOI:** [10.1109/TIFS.2025.3580336](https://doi.org/10.1109/TIFS.2025.3580336).
- **IEEE record:** [IEEE Xplore document 11037372](https://ieeexplore.ieee.org/document/11037372/).
- **PDF access:** IEEE Xplore record advertises a PDF under a Creative Commons licence. [Open the IEEE record and use Download PDF](https://ieeexplore.ieee.org/document/11037372/). The exact licence should be read from the PDF's own licence notice before redistribution.
- **Method:** LLM-generated/dynamically derived features for malicious npm package detection; the authors also build a dataset intended to reduce repetition of malicious code fragments.
- **Reported evidence:** the abstract reports 1.3% false-positive rate, 7.5% false-negative rate, and 39 previously unknown packages confirmed by the npm security team.
- **Fit:** an important contemporary package-detection comparator and useful reference for dataset de-duplication and false-positive control.
- **Important limitation for this project:** its LLM feature-generation path should not become a required hosted dependency. Chain2Wire-SOC's core must remain runnable without an API key or recurring model cost.
- **Decision:** secondary package-analysis comparator, not the base architecture.

### 3. DySec: A Machine Learning-Based Dynamic Analysis for Detecting Malicious Packages in PyPI Ecosystem

- **Authors:** Sk Tanzir Mehedi, Chadni Islam, Gowri Sankar Ramachandran, Raja Jurdak.
- **Venue:** IEEE Transactions on Information Forensics and Security, Volume 21, pp. 1316-1331, publication date 14 January 2026.
- **DOI:** [10.1109/TIFS.2026.3654388](https://doi.org/10.1109/TIFS.2026.3654388).
- **IEEE record:** [IEEE Xplore document 11352995](https://ieeexplore.ieee.org/document/11352995/).
- **PDF:** [arXiv author preprint PDF (v1, 1 March 2025)](https://arxiv.org/pdf/2503.00324); [arXiv record](https://arxiv.org/abs/2503.00324); [final IEEE Xplore record](https://ieeexplore.ieee.org/document/11352995/).
- **Access note:** the arXiv full text is available for reading; IEEE's final TIFS 2026 version is indexed as subscription content. The arXiv record's reuse licence was not confirmed in this screening, so link it but do not mirror the binary until its terms are checked.
- **Method:** eBPF kernel/user-level probes observe install-time package behavior. The abstract describes 36 runtime features spanning system calls, network traffic, resource usage, directory access, and installation patterns.
- **Reported evidence:** the abstract reports a 14,271-package dataset including 7,127 malicious traces, 96% accuracy, and under 0.5s ML inference latency after feature extraction.
- **Fit:** directly informs the boundary between static source analysis and runtime host/network evidence; especially relevant to the project's strace and controlled-sinkhole verification.
- **Important limitation for this project:** reproducing eBPF collection and their dataset may require privileged Linux instrumentation and access not available on the researcher's current laptop. Use it as a design reference; do not claim equivalence from the current fixed-fixture container verifier.
- **Decision:** runtime-observability reference and future baseline; not the primary base paper.

### 4. Flow Interaction Graph Analysis: Unknown Encrypted Malicious Traffic Detection (HyperVision)

- **Authors:** Chuanpu Fu, Qi Li, Ke Xu.
- **Venue:** IEEE/ACM Transactions on Networking, Volume 32, Issue 4, August 2024, pp. 2972-2987.
- **DOI:** [10.1109/TNET.2024.3370851](https://doi.org/10.1109/TNET.2024.3370851).
- **IEEE record:** [IEEE Xplore document 10474390](https://ieeexplore.ieee.org/document/10474390/).
- **PDF:** [author-hosted PDF](https://lovexl-oss.oss-cn-beijing.aliyuncs.com/halo/24-TON-Flow_Interaction_Graph_Analysis_Unknown_Encrypted_Malicious_Traffic_Detection.pdf). The copy carries an IEEE copyright notice allowing personal use but requiring permission for republication/redistribution; do not mirror it in this repository.
- **Method:** unsupervised graph learning over flow-interaction patterns to detect unknown encrypted malicious traffic without relying on prior labels for specific attack types.
- **Reported evidence:** the abstract reports experiments involving 140 attacks, 13.9% accuracy improvement over the compared state of the art, 15.82 Mpps throughput, and 0.29s average detection latency.
- **Fit:** strong conceptual reference for the encrypted-flow interaction graph in M3 and for handling unknown traffic families.
- **Important limitation for this project:** HyperVision is a traffic detector; it does not supply cross-layer software provenance or deterministic exploit verification. The current Chain2Wire KSWIN drift observation is not an attack detector and must not be equated with HyperVision.
- **Decision:** network-layer reference, not the primary base paper.

### 5. A Smart Contract Vulnerability Detection Mechanism Based on Deep Learning and Expert Rules

- **Authors:** Zhenpeng Liu, Mingxiao Jiang, Shengcong Zhang, Jialiang Zhang, Yi Liu.
- **Venue:** IEEE Access, Volume 11, pp. 77990-77999, publication date 24 July 2023.
- **DOI:** [10.1109/ACCESS.2023.3298048](https://doi.org/10.1109/ACCESS.2023.3298048).
- **IEEE record:** [IEEE Xplore document 10190630](https://ieeexplore.ieee.org/document/10190630/).
- **PDF:** [IEEE Access PDF](https://ieeexplore.ieee.org/stampPDF/getPDF.jsp?arnumber=10190630). The author's version identifies a Creative Commons Attribution-NonCommercial-NoDerivatives 4.0 (CC BY-NC-ND 4.0) licence; verify the exact version and licence notice before any redistribution.
- **Method:** a staged smart-contract security method combining graph/neural detection with expert-rule checks and an EVM/runtime checking stage that can block/report dangerous actions.
- **Fit:** relevant to Chain2Wire's Solidity graph and independent Foundry invariant verifier, and provides a useful comparison for machine-learned candidate detection plus deterministic checks.
- **Important limitation:** scope is smart-contract vulnerability detection, not package provenance, encrypted flow, or SOC cross-layer correlation. Its reported performance is the authors' own and is not transferable to this project.
- **Decision:** contract-verification reference.

## Recommendation for the paper

Use PROFMAL as the principal method-level base paper; cite MalPacDetector and DySec for malicious package and runtime evidence; cite HyperVision for encrypted-flow graph context; cite Liu et al. for the Solidity graph-plus-rules strand.

Do not describe Chain2Wire-SOC as simply "PROFMAL plus a dashboard". The proposed contribution is the integration and evaluation of an evidence-governed cross-layer chain with explicit provenance and independent verification, plus a carefully scoped encrypted-flow/contract extension. The research questions and comparison matrix define how to test that proposition.

## Additional candidates to read later

- **ContractScanner: Detecting and Localizing Vulnerabilities of Smart Contracts via Graph-Based Semantic Modeling of Source Code**, IEEE Transactions on Network Science and Engineering, DOI [10.1109/TNSE.2025.3583926](https://doi.org/10.1109/TNSE.2025.3583926). Very relevant to heterogeneous program graphs, semantic slicing, and function/sink localization; consider adding to the smart-contract and graph-localization related work.
- **VulDet: Smart Contract Vulnerability Detection Based on Graph Attention Networks**, IEEE 2nd International Conference on Artificial Intelligence and Blockchain Technology 2023, DOI [10.1109/AIBT57480.2023.00024](https://doi.org/10.1109/AIBT57480.2023.00024). Additional contract GAT reference.
