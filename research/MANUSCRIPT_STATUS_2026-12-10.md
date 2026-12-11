# Master Manuscript Status and Artifact Correction — 11 December 2026

## Deliverable

**Artifact status: working manuscript v0.1 exists.** The research branch now tracks **research/MASTER_MANUSCRIPT_V0.1.md**, a 10,617-word Markdown master with 13 numbered sections and 29 numbered references. It was created after the earlier repository audit. It is an evidence-bounded systems draft: quantitative findings are restricted to the repository's synthetic mechanism tests, and no public model or external-dataset detection result is claimed. The earlier statement that a 21-page Word master v0.2 existed remains unverified and is superseded. No Word/PDF/LaTeX export or publisher-formatted version has been produced; the exact page count must be measured only after a target venue and its current template are selected.

## Literature coverage

The current bibliography and expanded related-work matrix contain 29 peer-reviewed scientific works: 25 IEEE / IEEE-ACM publications, two ACM publications and two Elsevier journal articles. The matrix maps them to five themes: provenance/APT correlation; software-package and supply-chain analysis; encrypted traffic and concept drift; smart-contract analysis and dataset validity; and evidence-backed SOC triage. This is literature-dossier coverage, not proof that every source has received full-text critical review.

The updated bibliographic records include publisher or author/institution metadata for HERCULE [4], ContractScanner [14], the dataset-overlap study [16], RDD [19], meta-learning IDS [22], FIRCE [23], and DeepLocator [24]. ContractScanner appears online on 27 June 2025 but is indexed in volume 13 (2026); both dates are preserved in the bibliography/review notes. The earlier 26-work focused review matrix remains a separate screening snapshot; the current literature dossier uses the expanded 29-entry matrix and matching BibTeX file. Full-text critical reading across all 29 sources and backward/forward citation chaining are still required before a related-work section is submission-ready.

## Scientific claims and evidence boundary

- The paper frames the architecture and its hypotheses; it does not claim that the integrated multimodal detector is trained or validated on a public benchmark.
- The currently reported quantitative experiment is a researcher-designed synthetic provenance-correlation matrix: 2,400 pairs, 24 conditions and 19 passing tests. It is synthetic mechanism evidence, not operational SOC precision or real attack-detection performance.
- No external dataset is admitted or trained in the current project state. DIVE, Datadog, CESNET-QUIC22, SmartBugs and other candidate corpora remain under rights/label/overlap gates.
- The research branch retains the experiment protocol, exact machine-readable evidence and reproducibility log. The production branch contains typed edge-relation semantics from PR #46 and the Kafka-to-SOC relay from PR #48.
- Main includes PR #48 and PR #63; the latest merge commit is `9f5f38fdac0f5377b4d427fb0bc915ee768adcbb`. Post-merge main CI [run #223](https://github.com/Shrulex/chain2wire-soc/actions/runs/48737828424) and dependency-security [run #19](https://github.com/Shrulex/chain2wire-soc/actions/runs/48737828309) both passed.
- Both Render services are configured on `plan: free` and have live deploys of `9f5f38fdac0f5377b4d427fb0bc915ee768adcbb`: API deploy `dep-dcdqgvc9v7es73ade3j0`, dashboard deploy `dep-dcdqgvc9v7es73ade3ng`. Render logs show API `/healthz` responses returning HTTP 200. The last independent public-route verifier remains the earlier 16/16 run from 10 December; it has not been rerun after this deployment. This evidence supports deployment health, not enterprise isolation/authentication or real-world detection.

## Remaining submission gates

1. Complete full-text reading and evidence extraction for every cited source; verify venue-specific citation metadata.
2. Expand the related-work synthesis through backward/forward citation chaining and articulate the research gap against the most comparable works.
3. Complete full-text appraisal and publisher-metadata checks for all references; expand component-wise ablations; admit a rights-cleared dataset; then select a venue and apply its exact Word/LaTeX template. The current Markdown master has no final page count. Extend the passed local Redpanda runtime test with outage/recovery and multi-node cases. Extend the passing synthetic runtime test with SOC outage/recovery, multi-partition and multi-node resilience cases before making broader production-reliability claims.
4. Acquire only rights-cleared datasets, checksum immutable archives, audit licences and labels, and construct group-disjoint plus chronological splits.
5. Train/freeze the planned subsystem models where needed and report baselines, ablations, calibration, coverage, exclusions, failed runs and negative outcomes.
6. Complete the SOC decision ablation and evaluate the three-state policy on independently sourced event traces.
7. Conduct a human analyst study only if making claims about triage time, cognitive load or analyst decision quality.
8. Complete author, affiliation, funding, ethics, conflict-of-interest, data/code availability, copyright and authorship approvals.

## Literature verification note

On 11 December 2026, title/DOI/venue metadata was checked against publisher/IEEE records for 22 of the 25 IEEE/IEEE-ACM entries in the 29-reference bibliography. This is metadata verification only; full-text critical appraisal remains incomplete, and the remaining three IEEE/IEEE-ACM plus four non-IEEE entries still require final verification. The literature dossier is not a PRISMA systematic review.

## Publication formatting note

The current 10,617-word Markdown master is a content source, not a publisher layout. Its final page count is unknown until the venue and template are selected. The abstract, methodology, claims and reference list must be adapted to the final venue rather than scaling font or margins.
