# Master Manuscript Status — 10 December 2026

## Deliverable

A long-form Chain2Wire-SOC manuscript draft has been prepared as a 21-page, single-column Word master document with a corresponding Markdown source. It is intended to be reformatted and selectively compressed for a target IEEE conference, IEEE journal or Elsevier journal template after the venue is selected.

## Literature coverage

The current v0.2 manuscript master cites 29 peer-reviewed scientific works: 25 IEEE / IEEE-ACM publications, two ACM publications and two Elsevier journal articles. The expanded related-work matrix maps these works to five themes: provenance/APT correlation; software-package and supply-chain analysis; encrypted traffic and concept drift; smart-contract analysis and dataset validity; and evidence-backed SOC triage.

The updated bibliographic records include publisher or author/institution metadata for HERCULE [4], ContractScanner [14], the dataset-overlap study [16], RDD [19], meta-learning IDS [22], FIRCE [23], and DeepLocator [24]. ContractScanner appears online on 27 June 2025 but is indexed in volume 13 (2026); the manuscript preserves both dates. The earlier 26-work focused review matrix remains a separate screening snapshot; the current master uses the expanded 29-entry matrix and matching BibTeX file. Full-text critical reading across all 29 sources and backward/forward citation chaining are still required before submission.

## Scientific claims and evidence boundary

- The paper frames the architecture and its hypotheses; it does not claim that the integrated multimodal detector is trained or validated on a public benchmark.
- The currently reported quantitative experiment is a researcher-designed synthetic provenance-correlation matrix: 2,400 pairs, 24 conditions and 19 passing tests. It is synthetic mechanism evidence, not operational SOC precision or real attack-detection performance.
- No external dataset is admitted or trained in the current project state. DIVE, Datadog, CESNET-QUIC22, SmartBugs and other candidate corpora remain under rights/label/overlap gates.
- The research branch retains the experiment protocol, exact machine-readable evidence and reproducibility log; the production branch contains the typed edge-relation field merged through PR #46.
- Main commit `48c4aae0ec5a4b912c5671199841810593a0ea07` adds backward-compatible `relation_type` values (`source_lineage`, `execution_lineage`, `evidence_reference`, `verifier_binding`) without changing the existing correlation rule.
- Post-merge main CI passed 277 tests (11 skipped); both existing Free Render services are live on the merged commit; the public read-only verification passed 17/17 checks. This establishes the tested application behavior and seeded demo routes, not enterprise isolation/authentication or real-world detection.

## Remaining submission gates

1. Complete full-text reading and evidence extraction for every cited source; verify venue-specific citation metadata.
2. Expand the related-work synthesis through backward/forward citation chaining and articulate the research gap against the most comparable works.
3. Identify a target venue and apply its exact Word/LaTeX template, reference style, page limit and supplementary-material rules. The current 21-page count is not a guarantee that a particular venue will accept 21 pages.
4. Acquire only rights-cleared datasets, checksum immutable archives, audit licences and labels, and construct group-disjoint plus chronological splits.
5. Train/freeze the planned subsystem models where needed and report baselines, ablations, calibration, coverage, exclusions, failed runs and negative outcomes.
6. Complete the SOC decision ablation and evaluate the three-state policy on independently sourced event traces.
7. Conduct a human analyst study only if making claims about triage time, cognitive load or analyst decision quality.
8. Complete author, affiliation, funding, ethics, conflict-of-interest, data/code availability, copyright and authorship approvals.

## Publication formatting note

A 21-page research master can be compressed into a short conference paper or retained as a longer journal-style paper, but the correct page count depends on the selected venue's current rules. A conference submission may require an 8–12-page target, while a full journal submission may permit a longer manuscript; no specific page limit is assumed here. The abstract, methodology, claims and reference list must be adapted to the final venue rather than simply scaling font or margins.
