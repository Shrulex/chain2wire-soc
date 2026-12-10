# IEEE PDF access and rights register

**Purpose:** make the reading set immediately usable while preventing unlicensed redistribution into the private GitHub repository.

A DOI/IEEE Xplore page is the authoritative article identifier. A PDF accessible in a browser is not automatically licensed for upload to GitHub. A private repository is still a copy/redistribution channel. The project therefore stores stable citations and source links, and only stores a paper binary after the exact version's licence permits it.

| Paper | PDF access route located | Access status in this environment | Redistribution decision |
|---|---|---|---|
| CrossHound (IEEE TIFS 2026) | [IEEE Xplore record / PDF access](https://ieeexplore.ieee.org/document/11695229/); [released code](https://github.com/01WarpDrive/CROSSHOUND) | IEEE record and abstract reviewed; no openly redistributable full PDF found. Public source tree inspected; no visible top-level LICENSE. | **Do not mirror.** Use IEEE/institutional access or request author copy. Do not copy code/data/weights/figures without licence/permission. |
| PROFMAL (ASE 2025) | [Author-hosted 13-page PDF](https://chenbihuan.github.io/paper/ase25-huang-profmal.pdf); [IEEE Xplore record](https://ieeexplore.ieee.org/document/11334642/) | Full paper read in-browser from the author-hosted PDF. | **Do not mirror yet.** No explicit reuse licence was confirmed in the copy or hosting page. Keep the author link and citation. |
| MalPacDetector (IEEE TIFS 2025) | [IEEE Xplore PDF access](https://ieeexplore.ieee.org/document/11037372/) | IEEE Xplore labels the record as PDF/Creative Commons; secondary bibliographic index identifies CC BY 4.0. | Potentially redistributable under CC BY 4.0, but verify the exact licence notice in the publisher PDF before adding the binary. |
| DySec (IEEE TIFS 2026) | [arXiv author preprint PDF v1](https://arxiv.org/pdf/2503.00324); [IEEE Xplore record](https://ieeexplore.ieee.org/document/11352995/) | Full 15-page author preprint was readable through arXiv; the final IEEE version is listed as subscription content. arXiv reuse licence was not confirmed. | **Link, do not mirror yet.** Use institutional IEEE access for the final version or verify the arXiv reuse licence first. |
| HyperVision (IEEE/ACM ToN 2024) | [Author-hosted PDF](https://lovexl-oss.oss-cn-beijing.aliyuncs.com/halo/24-TON-Flow_Interaction_Graph_Analysis_Unknown_Encrypted_Malicious_Traffic_Detection.pdf); [IEEE Xplore record](https://ieeexplore.ieee.org/document/10474390/) | Full PDF accessible from an author/academic-hosted URL. The PDF states: © 2024 IEEE; personal use permitted; republication/redistribution requires IEEE permission. | **Do not mirror.** Link to the author-hosted copy only. |
| Deep learning and expert rules for smart contracts (IEEE Access 2023) | [IEEE Access PDF](https://ieeexplore.ieee.org/stampPDF/getPDF.jsp?arnumber=10190630); [IEEE Xplore record](https://ieeexplore.ieee.org/document/10190630/) | Full PDF was surfaced by the search index. The author's-version notice states CC BY-NC-ND 4.0. | Exact unmodified PDF redistribution may be permitted for non-commercial use with attribution under CC BY-NC-ND 4.0; verify the copy's licence and retain its attribution/notice before mirroring. |

## Practical PDF retrieval

1. Open the IEEE Xplore record, select Download PDF, and use SRM/IITM institutional access if IEEE prompts for authentication.
2. For the open-access MalPacDetector record, inspect the exact licence block before sharing a local copy.
3. For author-hosted PROFMAL and HyperVision, keep the official author link unless explicit reuse/redistribution terms are obtained.
4. Never remove a paper's copyright, licence, or attribution notice.
5. Do not transform, annotate, watermark, crop, or re-export a CC BY-NC-ND paper. The research notes and our original figures may be created separately.
6. Record the exact PDF version, SHA-256, byte size, source URL, access date, DOI, licence text, and any redistribution restrictions whenever a permitted PDF is added.

## Why the binary PDFs are not in this branch yet

The full texts and PDF access routes have been screened, but binary retrieval into this environment was not available. CrossHound is available through the IEEE Xplore PDF access route but no lawful open PDF copy was found, so use IEEE/institutional access. In addition, several PDFs are not licensed for repository redistribution. This branch therefore contains direct PDF access links and rights decisions, not fabricated PDF placeholders or re-created copies. MalPacDetector's author version is explicitly marked CC BY 4.0 in the surfaced full-text copy; it is the strongest candidate for a lawful binary mirror, but the exact source file still needs to be downloaded and its notice/hash recorded. Once a licence-cleared PDF is lawfully saved, add its original unchanged bytes and accompanying source metadata in a dedicated commit.
