# Submission Plan

**Status:** Planning draft. University formatting instructions have not yet been supplied; project implementation proceeds independently.

## 1. Required deliverables

- Working end-to-end prototype with reproducible CPU/mock demo.
- Full-lab deployment profile where hardware permits.
- Technical report documenting architecture, implementation, threat model, datasets, evaluation, limitations, and future work.
- Research paper based on the preregistered hypotheses and actual measured results.
- Reproducible experiment artifacts, figures, tables, and dataset manifest.
- Presentation deck and timed demonstration script.
- Viva preparation: problem framing, design decisions, algorithms, threat model, metrics, ablations, limitations, and failure analysis.

## 2. Paper structure

1. Abstract — written after results exist.
2. Introduction and problem motivation.
3. Related work and gap analysis, with verified references.
4. System model and threat model.
5. Architecture and implementation.
6. Dataset governance and experimental protocol.
7. Results — only measured values, with baselines and uncertainty.
8. Ablation and error analysis.
9. Limitations, ethics, and responsible disclosure.
10. Conclusion and reproducibility statement.

## 3. Figures and tables to produce

- End-to-end architecture and trust-boundary diagram.
- Event/provenance schema and correlation graph.
- Dataset composition and split table.
- Code-graph and encrypted-flow pipeline diagrams.
- Sandbox lifecycle and verdict state machine.
- Ablation comparison tables and PR/ROC curves.
- Error taxonomy and case-study timelines.

## 4. Demo acceptance

The demo must be repeatable from a clean checkout using documented commands. Include at least one benign scenario, one code-only suspicious scenario, one network-only suspicious scenario, one linked multi-stage scenario, and one harness-error/timeout case. The UI must display evidence and typed verdicts rather than only a red/green alert.

## 5. Viva evidence

For each major design choice, maintain:
- problem it addresses;
- alternatives considered;
- selected approach and rationale;
- test evidence;
- trade-offs and limitations;
- likely examiner question and concise evidence-backed answer.

## 6. University guidelines

Formatting, page count, citation style, and submission template are pending. Do not block implementation on these unknowns; adapt the final report after receiving the official guidelines.
