# Literature search and screening protocol

**Status:** initial scoping review; not yet a completed systematic review.  
**Screening date:** 2026-12-10.  
**Primary publisher focus:** IEEE Xplore. Supporting discovery: ACM Digital Library, Crossref, arXiv and author pages. Search results are discovery leads; final citation fields should be checked against IEEE Xplore/DOI metadata and the actual PDF.

## Research concepts

The project combines:
1. Software supply-chain malicious package detection and package provenance.
2. Static program graphs and dynamic execution/syscall evidence.
3. Build/container/runtime provenance and evidence correlation.
4. Encrypted traffic metadata and flow-interaction graph detection.
5. Smart-contract vulnerability localization and deterministic EVM verification.
6. SOC triage, false-positive reduction and explainable evidence-gated decisions.

## Initial search strings

Search each concept separately and then combine terms. Record exact query, provider, date, result count, filters and included/excluded papers in a future screening log.

- ("malicious package" OR "package poisoning" OR "software supply chain") AND (static AND dynamic) AND (graph OR provenance)
- ("npm" OR "PyPI") AND ("system call" OR eBPF OR sandbox) AND malware detection
- ("encrypted traffic" OR QUIC OR TLS) AND ("flow interaction graph" OR graph neural network) AND detection
- ("smart contract" OR Solidity) AND (graph neural network OR code property graph) AND vulnerability detection
- ("security provenance" OR "attack provenance graph") AND (correlation OR cross-layer) AND detection
- ("host network provenance" OR "multi-source provenance") AND ("attack path" OR APT) AND (correlation OR graph)
- ("five tuple" OR "temporal proximity") AND provenance AND correlation AND host AND network
- ("Steiner tree" OR "attack path reconstruction") AND provenance graph AND intrusion detection
- ("security alert triage" OR "false positive reduction") AND evidence AND SOC
- ("deterministic verification" OR "runtime verification") AND exploit AND security

## Inclusion criteria

- Peer-reviewed IEEE publication preferred for the core related-work set.
- Direct method relevance to at least one named Chain2Wire layer.
- Clearly identifiable DOI, venue, year, authors and version.
- Method and evaluation section accessible for critical appraisal.
- Dataset/label/split/evaluation information sufficiently described to discuss validity.
- Full-text access route recorded, even when it is not legally redistributable.

## Exclusion / downgrade criteria

- Marketing and vendor blog posts as scientific evidence.
- Papers without a verifiable publication record or DOI unless a clearly identified preprint is needed for method screening.
- Papers that report only accuracy without usable class balance, baseline, split and label information.
- Papers whose labels or evaluation units cannot support the proposed comparison.
- Non-IEEE papers may be used as supplementary literature, but the main requested shortlist remains IEEE publications.

## Extraction fields

For every included paper, capture:
- full bibliographic citation, DOI, publication date, venue and version;
- threat model and target ecosystem;
- task/unit of analysis and class/label definitions;
- input data and features, static/dynamic collection method;
- graph representation, model, rules and verification components;
- dataset origin, source rights, sample counts and exclusions;
- split method, leakage grouping, chronology and cross-validation;
- baselines, metrics, denominators, thresholds and uncertainty;
- ablation, runtime/compute overhead and reproducibility artifacts;
- author-stated limitations, threats to validity and external validity;
- PDF link and precise redistribution licence/rights decision.

## Current screening result

Five IEEE papers have been shortlisted in IEEE_BASE_PAPER_SHORTLIST.md. PROFMAL is the provisional methodological anchor; the other four are complementary references for package detection, runtime telemetry, encrypted-flow analysis and Solidity verification.

This is a focused initial set, not evidence that the entire literature has been exhausted. The next review should prioritise cross-layer provenance and SOC alert triage, which currently have fewer directly matched IEEE candidates in this first set.

## Quality control

- Check author/title/DOI against IEEE Xplore and the publisher PDF before the manuscript bibliography is frozen.
- Distinguish early-access date, conference presentation date, and issue publication date.
- Never copy a paper's reported metric into Chain2Wire's results.
- Read data and PDF licences separately from article publication venue.
- Use the cited version's exact licence notice before any binary PDF is committed to Git.
- Record all searches, including zero-result searches and excluded candidates, to prevent cherry-picking.
