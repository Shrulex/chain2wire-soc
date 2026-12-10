# Base paper PDF access links

This directory contains the recommended paper and four complementary IEEE papers. The branch stores citation metadata, reading notes, and source links. It does not currently contain the publisher/author PDF binaries: the available runtime could read PDF content through the browser but could not retrieve PDF bytes into Git, and several copies have redistribution restrictions.

## Recommended primary base paper

**PROFMAL: Detecting Malicious NPM Packages by the Synergy between Static and Dynamic Analysis**  
Yiheng Huang et al., IEEE/ACM ASE 2025.  
DOI: https://doi.org/10.1109/ASE63991.2025.00042  
IEEE record: https://ieeexplore.ieee.org/document/11334642/  
PDF: https://chenbihuan.github.io/paper/ase25-huang-profmal.pdf

**Why this one:** it joins static code behavior graphs with dynamic resolution evidence and a heterogeneous graph classifier. It is the closest architectural starting point for the supply-chain side of Chain2Wire-SOC. Its scope does not include our explicit build/container provenance, encrypted-flow linkage, deterministic verifier chain, Solidity path, or SOC decision gate.

**Binary policy:** author-hosted PDF available for reading; reuse/redistribution licence not confirmed. Do not copy to GitHub without author permission or a clear licence.

## Four complementary IEEE papers

1. **MalPacDetector: An LLM-Based Malicious NPM Package Detector** — IEEE TIFS 2025. [PDF access at IEEE](https://ieeexplore.ieee.org/document/11037372/) · [Author version (ResearchGate)](https://www.researchgate.net/publication/392743971_MalPacDetector_An_LLM-Based_Malicious_NPM_Package_Detector) · DOI 10.1109/TIFS.2025.3580336. Author version is marked CC BY 4.0; download the exact original PDF and preserve attribution and licence notice before mirroring.
2. **DySec: A Machine Learning-Based Dynamic Analysis for Detecting Malicious Packages in PyPI Ecosystem** — IEEE TIFS 2026. [Author preprint PDF](https://arxiv.org/pdf/2503.00324) · [arXiv record](https://arxiv.org/abs/2503.00324) · [Final IEEE record](https://ieeexplore.ieee.org/document/11352995/) · DOI 10.1109/TIFS.2026.3654388. The preprint is readable; its reuse licence is not yet confirmed, so do not mirror until checked.
3. **Flow Interaction Graph Analysis: Unknown Encrypted Malicious Traffic Detection (HyperVision)** — IEEE/ACM ToN 2024. [Author PDF](https://lovexl-oss.oss-cn-beijing.aliyuncs.com/halo/24-TON-Flow_Interaction_Graph_Analysis_Unknown_Encrypted_Malicious_Traffic_Detection.pdf) · [IEEE record](https://ieeexplore.ieee.org/document/10474390/) · DOI 10.1109/TNET.2024.3370851. The author copy allows personal use; redistribution requires permission. Link only.
4. **A Smart Contract Vulnerability Detection Mechanism Based on Deep Learning and Expert Rules** — IEEE Access 2023. [IEEE PDF](https://ieeexplore.ieee.org/stampPDF/getPDF.jsp?arnumber=10190630) · [IEEE record](https://ieeexplore.ieee.org/document/10190630/) · DOI 10.1109/ACCESS.2023.3298048. The PDF states CC BY-NC-ND 4.0; do not modify the paper. Verify non-commercial redistribution terms before committing the unchanged PDF.

## Paper order for reading

1. PROFMAL (main method).
2. DySec (runtime instrumentation and dataset design).
3. HyperVision (encrypted flow interactions).
4. MalPacDetector (LLM-based comparison and data leakage/duplication controls).
5. Liu et al. (graph plus expert rules / EVM runtime stage).

See `../literature/PROFMAL_CRITICAL_REVIEW.md`, `../literature/IEEE_BASE_PAPER_SHORTLIST.md`, and `../literature/PDF_ACCESS_AND_RIGHTS_REGISTER.md`.
