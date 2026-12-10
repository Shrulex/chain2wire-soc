# IEEE PDF access and rights register

**Purpose:** make the reading set immediately usable while preventing unlicensed redistribution into the private GitHub repository.

A DOI/IEEE Xplore page is the authoritative article identifier. A PDF accessible in a browser is not automatically licensed for upload to GitHub. A private repository is still a copy/redistribution channel. The project therefore stores stable citations and source links, and only stores a paper binary after the exact version's licence permits it.

| Paper | PDF access route located | Access status in this environment | Redistribution decision |
|---|---|---|---|
| CrossHound (IEEE TIFS 2026) | [IEEE Xplore record / PDF access](https://ieeexplore.ieee.org/document/11695229/); [released code](https://github.com/01WarpDrive/CROSSHOUND) | IEEE record and abstract reviewed; no openly redistributable full PDF found. Public source tree inspected; no visible top-level LICENSE. | **Do not mirror.** Use IEEE/institutional access or request author copy. Do not copy code/data/weights/figures without licence/permission. |
| PROFMAL (ASE 2025) | [Author-hosted 13-page PDF](https://chenbihuan.github.io/paper/ase25-huang-profmal.pdf); [IEEE Xplore record](https://ieeexplore.ieee.org/document/11334642/) | Full paper read in-browser from the author-hosted PDF. | **Do not mirror yet.** No explicit reuse licence was confirmed in the copy or hosting page. Keep the author link and citation. |
| MalPacDetector (IEEE TIFS 2025) | [IEEE Xplore record](https://ieeexplore.ieee.org/document/11037372/); [author-version full text](https://www.researchgate.net/publication/392743971_MalPacDetector_An_LLM-Based_Malicious_NPM_Package_Detector); [alternate author-version copy](https://www.academia.edu/144078102/MalPacDetector_An_LLM_Based_Malicious_NPM_Package_Detector) | The accessible author-version text carries an explicit CC BY 4.0 notice; IEEE Xplore flags the record as Creative Commons. The exact publisher PDF could not be retrieved in this runtime. | **Author version is shareable under CC BY 4.0 with attribution**; keep it distinct from the final publisher PDF and preserve the original notice. Mirror only the exact unmodified licensed author-version bytes and record SHA-256. |
| DySec (IEEE TIFS 2026) | [arXiv author preprint PDF v1](https://arxiv.org/pdf/2503.00324); [arXiv record and licence](https://arxiv.org/abs/2503.00324); [IEEE Xplore record](https://ieeexplore.ieee.org/document/11352995/) | arXiv v1 (submitted 1 March 2025) explicitly links to CC BY 4.0; the final IEEE publisher version is separately listed as subscription content. | **Author preprint v1 may be mirrored unchanged with CC BY 4.0 attribution and licence link.** Do not treat this as the final IEEE publisher PDF; preserve the exact version and its notice. |
| HyperVision (IEEE/ACM ToN 2024) | [Author-hosted PDF](https://lovexl-oss.oss-cn-beijing.aliyuncs.com/halo/24-TON-Flow_Interaction_Graph_Analysis_Unknown_Encrypted_Malicious_Traffic_Detection.pdf); [IEEE Xplore record](https://ieeexplore.ieee.org/document/10474390/) | Full PDF accessible from an author/academic-hosted URL. The PDF states: © 2024 IEEE; personal use permitted; republication/redistribution requires IEEE permission. | **Do not mirror.** Link to the author-hosted copy only. |
| Deep learning and expert rules for smart contracts (IEEE Access 2023) | [IEEE Access PDF](https://ieeexplore.ieee.org/stampPDF/getPDF.jsp?arnumber=10190630); [IEEE Xplore record](https://ieeexplore.ieee.org/document/10190630/) | Full PDF was surfaced by the search index. The author's-version notice states CC BY-NC-ND 4.0. | Exact unmodified PDF redistribution may be permitted for non-commercial use with attribution under CC BY-NC-ND 4.0; verify the copy's licence and retain its attribution/notice before mirroring. |

## Practical PDF retrieval

1. Open the IEEE Xplore record, select Download PDF, and use SRM/IITM institutional access if IEEE prompts for authentication.
2. For MalPacDetector, the accessible author-version text carries CC BY 4.0; only mirror that exact version unchanged with attribution and the licence notice. Do not assume the final publisher PDF is identical.
3. For author-hosted PROFMAL and HyperVision, keep the official author link unless explicit reuse/redistribution terms are obtained.
4. Never remove a paper's copyright, licence, or attribution notice.
5. Do not transform, annotate, watermark, crop, or re-export a CC BY-NC-ND paper. The research notes and our original figures may be created separately.
6. Record the exact PDF version, SHA-256, byte size, source URL, access date, DOI, licence text, and any redistribution restrictions whenever a permitted PDF is added.

## Why the binary PDFs are not in this branch yet

Full texts and PDF access routes have been screened. CrossHound remains publisher/institutional-access only; PROFMAL and HyperVision are link-only pending explicit reuse rights. DySec's arXiv v1 is explicitly CC BY 4.0 and may be mirrored unchanged with attribution, but the final IEEE publisher version is not thereby open. MalPacDetector's accessible author-version text explicitly carries CC BY 4.0 and IEEE Xplore marks the record under a Creative Commons licence; the exact author-version bytes and notice must be retained and its SHA-256 recorded if mirrored. Binary transfer into this GitHub-editing runtime was unavailable in this pass, so no PDF binary was fabricated or added. The branch stores verified access links and rights decisions; add only the original lawful bytes in a separate commit once a direct file transfer path is available.


## Additional author-version evidence reviewed on 2026-12-10

- MalPacDetector's accessible author-version text includes a repeated CC BY 4.0 notice. Its authors also disclose a feature-generation dependency on the full malicious sample set before train/test division; see [the critical review](MALPACDETECTOR_CRITICAL_REVIEW.md). This is recorded as a research-validity issue, not as proof that every reported result is invalid.
- The DySec arXiv v1 PDF was opened as a 15-page author preprint; its abstract reports 95.99% accuracy, which the final IEEE abstract rounds to 96%. Preserve this version distinction when quoting results.
