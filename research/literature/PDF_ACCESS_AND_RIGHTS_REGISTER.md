# PDF access and rights register

**Checked:** 12 December 2026  
**Policy:** a DOI, an open Xplore abstract, or a browser-accessible PDF is not by itself permission to commit or redistribute the PDF. Do not upload publisher PDFs or author manuscripts until the exact version and licence expressly permit it. Private GitHub visibility does not remove copyright obligations.

| Paper | PDF route | Current access/rights assessment | Repository decision |
|---|---|---|---|
| CrossHound (IEEE TIFS 2026) | [IEEE Xplore record](https://ieeexplore.ieee.org/abstract/document/11695229/) | Publisher access route confirmed; no openly redistributable author PDF verified in screening. Inspected code repository has no visible root LICENSE at the checked paths. | Link only. No paper, code, dataset, checkpoint or figure mirrored. |
| ProfMal (IEEE/ACM ASE 2025) | [Author-hosted PDF](https://chenbihuan.github.io/paper/ase25-huang-profmal.pdf) · [IEEE record](https://ieeexplore.ieee.org/abstract/document/11334642) | Full author-hosted PDF route identified; no explicit reuse/redistribution licence confirmed. | Link only. Do not copy the PDF to Git. |
| DySec (IEEE TIFS 2026) | [arXiv record](https://arxiv.org/abs/2503.00324) · [arXiv v1 PDF](https://arxiv.org/pdf/2503.00324) · [IEEE record](https://ieeexplore.ieee.org/document/11352995) | Previous review of the arXiv v1 recorded a CC BY 4.0 licence. This is a versioned author preprint, not the final IEEE publisher PDF. Re-check the licence on the exact version before mirroring. | Link only in this commit. A future unchanged author-preprint copy may be considered with attribution, licence file and SHA-256 after exact version/rights verification. |
| HyperVision (IEEE/ACM ToN 2024) | [Author-hosted PDF](https://lovexl-oss.oss-cn-beijing.aliyuncs.com/halo/24-TON-Flow_Interaction_Graph_Analysis_Unknown_Encrypted_Malicious_Traffic_Detection.pdf) · [IEEE record](https://ieeexplore.ieee.org/document/10474390) | PDF states personal use is permitted and republication/redistribution requires IEEE permission. | Link only. Do not mirror. |
| Alert2Vec (IEEE TDSC 2026) | [IEEE Xplore record](https://ieeexplore.ieee.org/abstract/document/11164361) | IEEE record/abstract located; no lawful public author PDF identified during this screen. | Link only; obtain through institutional access or author request. |
| Smart-contract deep learning + expert rules (IEEE Access 2023) | [IEEE PDF access](https://ieeexplore.ieee.org/stampPDF/getPDF.jsp?arnumber=10190630) · [IEEE record](https://ieeexplore.ieee.org/document/10190630) | Surfaced author-version notice states CC BY-NC-ND 4.0. Confirm exact notice and version before redistribution. No derivative edits are allowed under ND terms. | Not mirrored. If later shared, only unchanged original bytes with required attribution/licence notice and SHA-256. |

## Operational reading guidance

1. Open the DOI/IEEE record; use SRM/IITM library access when required.
2. Prefer an author manuscript only when the author or repository provides it lawfully.
3. Keep author preprints distinct from final publisher versions.
4. For any file that is later authorised for repository storage, record: exact version, source URL, access date, publisher/author status, licence text, licence URL, byte size and SHA-256.
5. Never strip notices, edit, watermark, annotate or re-export an ND-licensed PDF.
6. Do not treat source-code repository visibility as a software licence.

## Why this branch contains links rather than five PDF binaries

The access/rights review found lawful read routes for several papers, but did not find redistribution permission for CrossHound, ProfMal, HyperVision or Alert2Vec. The DySec arXiv v1 appears shareable under CC BY 4.0 based on the previously inspected version notice, but the exact binary has not been transferred or hash-verified in this commit. No PDF binary has therefore been fabricated, scraped from an access-controlled endpoint, or added without rights confirmation.

This does not prevent reading: the IEEE/DOI pages and identified author/preprint links are recorded in IEEE_BASE_PAPER_SHORTLIST.md. A paper-copy request to its authors or institutional library access is the lawful route for restricted items.
