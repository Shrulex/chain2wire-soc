# Master Manuscript Status and Artifact Correction — 11 December 2026

## Deliverable

**Artifact status: not verified / not present in this branch snapshot.** A recursive audit of the research branch at commit `7e602058703396db02fc3524a87a149bbd14648d` found the outline, literature notes, methods, evidence and planning records, but no `.docx`, `.pdf`, `.tex`, or full manuscript Markdown source. The earlier statement that a 21-page Word master and matching Markdown source were prepared cannot be substantiated from the tracked repository and is superseded by this correction. A draft may exist outside the repository, but it has not been located or verified in this audit. Until the full source is added, the deliverable is a structured outline and research dossier—not a completed 21-page manuscript. The next manuscript task is to create and commit an evidence-bounded Markdown master on this branch, then render a Word copy from that source.

## Literature coverage

The current bibliography and expanded related-work matrix contain 29 peer-reviewed scientific works: 25 IEEE / IEEE-ACM publications, two ACM publications and two Elsevier journal articles. The matrix maps them to five themes: provenance/APT correlation; software-package and supply-chain analysis; encrypted traffic and concept drift; smart-contract analysis and dataset validity; and evidence-backed SOC triage. This is literature-dossier coverage, not proof that every source has received full-text critical review.

The updated bibliographic records include publisher or author/institution metadata for HERCULE [4], ContractScanner [14], the dataset-overlap study [16], RDD [19], meta-learning IDS [22], FIRCE [23], and DeepLocator [24]. ContractScanner appears online on 27 June 2025 but is indexed in volume 13 (2026); both dates are preserved in the bibliography/review notes. The earlier 26-work focused review matrix remains a separate screening snapshot; the current literature dossier uses the expanded 29-entry matrix and matching BibTeX file. Full-text critical reading across all 29 sources and backward/forward citation chaining are still required before a related-work section is submission-ready.

## Scientific claims and evidence boundary

- The paper frames the architecture and its hypotheses; it does not claim that the integrated multimodal detector is trained or validated on a public benchmark.
- The currently reported quantitative experiment is a researcher-designed synthetic provenance-correlation matrix: 2,400 pairs, 24 conditions and 19 passing tests. It is synthetic mechanism evidence, not operational SOC precision or real attack-detection performance.
- No external dataset is admitted or trained in the current project state. DIVE, Datadog, CESNET-QUIC22, SmartBugs and other candidate corpora remain under rights/label/overlap gates.
- The research branch retains the experiment protocol, exact machine-readable evidence and reproducibility log. The production branch contains typed edge-relation semantics from PR #46 and the Kafka-to-SOC relay from PR #48.
- Main includes PR #48 squash merge `b3f4b76c0c818b3bffb3f6502baa2555c19225dd`. Both PR validation run #201 and post-merge main run #202 passed **295 tests, 11 optional skips, zero failures**; the 8-case M8 demo and full-stack dashboard/API smoke steps also passed in CI.
- Both Render services are configured on `plan: free` and have live deploys of `b3f4b76c0c818b3bffb3f6502baa2555c19225dd`: API deploy `dep-dcdpnejtqb8s739i2jdg`, dashboard deploy `dep-dcdpnejtqb8s739i2jag`. Render logs show API startup and repeated `/healthz` HTTP 200 health checks; the Next.js dashboard reports Ready and live. The last independent public-route verifier remains the earlier 16/16 run from 10 December; it has not been rerun after this deployment. This evidence supports deployment health, not enterprise isolation/authentication or real-world detection.

## Remaining submission gates

1. Complete full-text reading and evidence extraction for every cited source; verify venue-specific citation metadata.
2. Expand the related-work synthesis through backward/forward citation chaining and articulate the research gap against the most comparable works.
3. Create and commit the full manuscript source; then identify a target venue and apply its exact Word/LaTeX template, reference style, page limit and supplementary-material rules. No manuscript page count is currently verified.
4. Acquire only rights-cleared datasets, checksum immutable archives, audit licences and labels, and construct group-disjoint plus chronological splits.
5. Train/freeze the planned subsystem models where needed and report baselines, ablations, calibration, coverage, exclusions, failed runs and negative outcomes.
6. Complete the SOC decision ablation and evaluate the three-state policy on independently sourced event traces.
7. Conduct a human analyst study only if making claims about triage time, cognitive load or analyst decision quality.
8. Complete author, affiliation, funding, ethics, conflict-of-interest, data/code availability, copyright and authorship approvals.

## Publication formatting note

A 21-page research master can be compressed into a short conference paper or retained as a longer journal-style paper, but the correct page count depends on the selected venue's current rules. A conference submission may require an 8–12-page target, while a full journal submission may permit a longer manuscript; no specific page limit is assumed here. The abstract, methodology, claims and reference list must be adapted to the final venue rather than simply scaling font or margins.
