# Base paper PDF access links

The five primary IEEE options are ranked in `../literature/IEEE_BASE_PAPER_SHORTLIST.md`. The best overall architectural foundation is CrossHound; PROFMAL is the closest specialised paper for the package/code graph strand. This directory stores stable citations and PDF access links. It does not currently contain paper PDF binaries because the available runtime could not transfer source PDF bytes into Git in this pass and several papers have redistribution restrictions. A CC BY 4.0 author-preprint route for DySec and a CC BY 4.0 author-version route for MalPacDetector are recorded in the rights register; mirror only the exact licensed versions with attribution and SHA-256.

## Recommended overall base paper

**CrossHound: Multi-Source Provenance Correlation for Advanced Persistent Threat Detection and Investigation**  
Jiaping Gui, Yixin Zhou, Xianggeng Zhu, Xiaohan Li, Xiaofan Xu, Cunqing Hua, Ping Du.  
IEEE Transactions on Information Forensics and Security, Volume 21, pp. 8750–8765, 17 September 2026.  
DOI: https://doi.org/10.1109/TIFS.2026.3734719  
IEEE record / PDF access: https://ieeexplore.ieee.org/document/11695229/

**Why this is the best overall fit:** it addresses multi-source host and network provenance, cross-source correlation, anomaly evidence and attack-path reconstruction. This is closest to Chain2Wire-SOC's system-level question.

**Critical difference:** CrossHound's released implementation matches host FLOW events to network flows using IP/port tuples plus temporal windows, then reconstructs an STP/MST-style path. Chain2Wire-SOC deliberately requires explicit PR/commit/build/container/event/alert/evidence-reference identifiers and does not create causal edges from time proximity alone. Our research should test whether this strict identity requirement improves link precision/auditability and what recall trade-off it creates.

**Code inspection:** https://github.com/01WarpDrive/CROSSHOUND. The public repository has no visible top-level LICENSE file in the tree inspected on 2026-12-10. Do not copy its code, data, checkpoints or diagrams into this repository without permission/licence review. The pinned CUDA/PyTorch/DGL environment is also not a drop-in fit for our zero-purchase CPU path.

**PDF policy:** use IEEE Xplore/institutional access. A lawful public author PDF was not found during the current screening, so do not mirror a binary.

## Package-analysis base paper

**PROFMAL: Detecting Malicious NPM Packages by the Synergy between Static and Dynamic Analysis**  
Yiheng Huang et al., 40th IEEE/ACM ASE 2025.  
DOI: https://doi.org/10.1109/ASE63991.2025.00042  
IEEE record: https://ieeexplore.ieee.org/document/11334642/  
Author-hosted PDF: https://chenbihuan.github.io/paper/ase25-huang-profmal.pdf

**Why it matters:** joins static code behavior graphs with dynamic resolution evidence and a heterogeneous graph classifier. It is the closest method-level base for the package/code strand.

**PDF policy:** author-hosted PDF is readable, but a reuse/redistribution licence was not confirmed. Link it; do not copy to GitHub without permission or a clear licence.

## Four complementary IEEE papers

1. **DySec: A Machine Learning-Based Dynamic Analysis for Detecting Malicious Packages in PyPI Ecosystem** — IEEE TIFS 2026. [Author preprint PDF v1](https://arxiv.org/pdf/2503.00324) · [arXiv record](https://arxiv.org/abs/2503.00324) · [Final IEEE record](https://ieeexplore.ieee.org/document/11352995/) · DOI 10.1109/TIFS.2026.3654388. eBPF system-call, network, filesystem and resource telemetry.
2. **Flow Interaction Graph Analysis: Unknown Encrypted Malicious Traffic Detection (HyperVision)** — IEEE/ACM ToN 2024. [Author PDF](https://lovexl-oss.oss-cn-beijing.aliyuncs.com/halo/24-TON-Flow_Interaction_Graph_Analysis_Unknown_Encrypted_Traffic_Detection.pdf) · [IEEE record](https://ieeexplore.ieee.org/document/10474390/) · DOI 10.1109/TNET.2024.3370851. The author copy allows personal use but requires permission for redistribution; link only.
3. **A Smart Contract Vulnerability Detection Mechanism Based on Deep Learning and Expert Rules** — IEEE Access 2023. [IEEE PDF](https://ieeexplore.ieee.org/stampPDF/getPDF.jsp?arnumber=10190630) · [IEEE record](https://ieeexplore.ieee.org/document/10190630/) · DOI 10.1109/ACCESS.2023.3298048. PDF states CC BY-NC-ND 4.0; do not modify it, and verify redistribution conditions before committing the unchanged binary.
4. **MalPacDetector: An LLM-Based Malicious NPM Package Detector** — IEEE TIFS 2025. [IEEE record/PDF access](https://ieeexplore.ieee.org/document/11037372/) · DOI 10.1109/TIFS.2025.3580336. Author version is marked CC BY 4.0; preserve attribution/licence notice if sharing the exact original PDF.

## Recommended reading order

1. CrossHound — overall multi-source provenance and attack-path reconstruction.
2. PROFMAL — static/dynamic package behavior graphs.
3. DySec — runtime system-call and network telemetry.
4. HyperVision — encrypted traffic interaction graphs.
5. Liu et al. — smart-contract graph learning and deterministic expert/EVM checks.
6. MalPacDetector — supplementary package detector and dataset de-duplication comparator.

See `../literature/CROSSHOUND_CRITICAL_REVIEW.md`, `../literature/PROFMAL_CRITICAL_REVIEW.md`, `../literature/IEEE_BASE_PAPER_SHORTLIST.md` and `../literature/PDF_ACCESS_AND_RIGHTS_REGISTER.md`.
