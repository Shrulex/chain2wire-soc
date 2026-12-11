# Manuscript Submission and Venue Strategy

**Status:** planning guidance; no complete manuscript artifact is currently verified in the research branch, no venue has been selected and no submission has been made.  
**Checked:** 10 December 2026.

## 1. Build a master manuscript before venue conversion

The research branch currently contains a structured outline, 29-reference literature dossier, research questions, experiment plans, machine-readable synthetic evidence, claim/evidence ledger and submission-readiness records. A recursive branch-tree audit on 11 December 2026 did not locate a complete Word (`.docx`), LaTeX (`.tex`), PDF, or full Markdown manuscript source. A prior note describing a 21-page master draft is therefore not verified and must not be used as the current deliverable status.

The next step is to create one editable Markdown master in this research branch, with every quantitative statement tied to the claim/evidence ledger and all synthetic results visibly separated from public-dataset/model performance. Export a Word copy only after the source draft is complete and validated. It must then be transferred to the selected venue's current template; margins, columns, font size and spacing must never be manipulated to meet a page cap.

## 2. Page limits vary by publication and article type

The official publisher guidance illustrates why page limits cannot be generalized:

- **IEEE Systems Journal:** its instructions list regular papers up to 12 pages at every review stage; the stated final published page allowance and overlength rules are separate. The 12-page cap applies to that specific journal and must not be generalized to all IEEE journals. [Official instructions](https://ieeesystemscouncil.org/publication/ieee-systems-journal/instructions-for-authors)
- **Proceedings of the IEEE:** its guidance says regular papers are typically 20–25 pages in the standard IEEE Transactions template, with no fixed page limit in that guidance and a recommendation not to exceed 35 pages. This is a specific review/proceedings venue, not an IEEE conference-paper rule. [Official guidance](https://proceedingsoftheieee.ieee.org/resources/preparing-your-regular-paper/)
- **IEEE conferences:** publication instructions and permitted page counts vary by organizer/event. Use the target conference's call for papers and submission system, together with the IEEE conference template. [IEEE conference author information](https://events.ieee.org/planning-basics/ieee-conference-publications/publishing-information-for-ieee-conference-authors/)
- **Elsevier journals:** Elsevier's general manuscript-preparation guidance directs authors to the specific journal's Guide for Authors for structure, formatting and word limits; it explicitly says article length varies by journal and article type. ScienceDirect is the hosting/discovery platform, not one universal paper template. [Elsevier manuscript preparation](https://www.elsevier.com/en-in/publishing/publish-in-a-journal/manuscript-preparation)
- **Elsevier submission files:** individual journals can set specific requirements; the Editorial Manager help page says always start with the chosen journal's Guide for Authors. [Elsevier file-preparation guidance](https://www.elsevier.support/publishing/answer/how-do-i-prepare-my-files-for-submission-in-editorial-manager)

## 3. Conversion plan

Do not shorten by reducing font or margins. Tailor the content to the paper type and the target venue's required technical contribution.

### Short conference version (illustrative 8–12-page target only when the event allows it)

Keep:
1. Abstract and specific research question.
2. One concise cross-layer architecture and evidence-semantics figure.
3. One primary hypothesis and the minimum research gap supported by closely related literature.
4. Complete method and dataset/provenance definitions.
5. Primary quantitative evaluation, baselines, ablations and uncertainty.
6. Limitations, reproducibility and references.

Move to an appendix or supplementary artefact only where the venue permits it: extended literature table, secondary ablations, implementation details, full schema listings, additional figures and extensive negative-control results. Do not hide critical methodological details or adverse results in supplementary material.

### Full journal / transactions version

Retain the longer literature synthesis, design rationale, threat model, formal edge semantics, dataset admission/label audit, full ablations, calibration and uncertainty analyses, failure cases, reproducibility package and limitations. The additional space must be justified by additional validated results, not simply a longer description of the same prototype.

### IEEE Systems Journal / 12-page path

If this venue is selected, plan an approximately 12-page double-column version because the current published instructions specify a 12-page review-stage limit for regular papers. Confirm the latest rules and exact reference/biography counting before submission. There is no approval yet to incur page charges or other fees; the zero-purchase constraint remains binding.

### Proceedings of the IEEE / 20–25-page path

This is an example of a venue whose regular papers can legitimately be longer. Its current author guidance describes typical 20–25-page papers in the standard Transactions template. However, its broad review/survey expectations and editorial fit must be evaluated separately; Chain2Wire-SOC is presently an original systems/research prototype, not a complete field survey.

## 4. Research readiness is independent of page count

A properly formatted paper is not necessarily publishable. Before submission, Chain2Wire-SOC still needs:
- Full-text critical reading and backward/forward citation chaining for the literature set.
- Authenticated producer contracts and lifecycle definitions for PR/commit/build/container/evidence IDs.
- Rights-cleared, immutably pinned datasets with audited labels and leakage-group splits.
- Model training/evaluation and pre-registered baselines/ablations on valid datasets.
- Cross-layer replay tests with independent labels and measured uncertainty.
- A human analyst study only if claiming analyst time, workload or decision-quality improvements.
- Complete author/affiliation, funding, ethics, conflict-of-interest, copyright, data/code availability and AI-assistance disclosures consistent with the chosen venue's rules.

The existing 2,400-pair correlation experiment is synthetic mechanism evidence. It is valuable for testing edge-policy failure modes but cannot be the paper's only quantitative basis for claims of real SOC detection or false-positive reduction. The 16-scenario M6 ablation is also synthetic oracle evidence and is too small/separable to support population-level generalisation or significance claims.

## 5. Submission and cost gate

No submission, author portal registration, APC, page charge, paid editing service, paid dataset, or paid tool is authorized by this document. Before considering any submission route, check the selected venue's article processing charge, mandatory overlength fees, optional open-access fees, and institutional waiver status against the zero-purchase constraint. Prefer no-fee routes or institutional coverage only where verified; do not enter billing details or commit to a charge.

## 6. Decision record

- Current deliverable: outline, literature dossier and experimental evidence records; no complete manuscript file or page count is verified in the research branch. The bibliography contains 29 peer-reviewed references (25 IEEE/IEEE-ACM, two ACM, two Elsevier).
- Candidate short-paper target: venue-dependent; 8–12 pages is an illustrative editing target, not an assumed rule.
- Candidate longer-paper target: a 20-page or longer journal/review format only where the venue explicitly fits.
- Target venue: not selected.
- Submission status: not submitted.
