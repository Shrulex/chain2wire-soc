# Figures, screenshots, and reproducibility snapshots

Only original Chain2Wire diagrams, dashboard screenshots, and generated plots should be placed in this research branch. Do not copy screenshots or diagrams from IEEE papers. Cite and redraw from our own design.

## Planned paper figures

| Figure | Content | Source / capture condition | Current status |
|---|---|---|---|
| Fig. 1 | Original end-to-end system architecture: PR/commit -> code graph -> build/container -> encrypted-flow context -> deterministic verifier -> provenance SOC -> dashboard/SARIF. | Source: chain2wire_architecture.mmd; publication-ready SVG: fig1_chain2wire_architecture.svg. | Original SVG created; still label optional modules and demo boundary accurately. |
| Fig. 2 | Provenance graph example with explicit edge keys and an orphan verifier that fails to link. | Source: provenance_evidence_graph.mmd; publication-ready SVG: fig2_provenance_evidence.svg; use repository-owned synthetic M8 fixtures only. | Original SVG created; caption as an illustrative synthetic example. |
| Fig. 3 | Verification evidence ladder: attempted syscall, successful connection, independently recorded sinkhole bytes/digest, explicit PASS/NO_EXPLOIT/HARNESS_ERROR/TIMEOUT/INCONCLUSIVE. | Source: fig3_verification_evidence_ladder.mmd; based on M4 contract semantics. | Original Mermaid source added; publication-ready SVG and trace capture remain pending. |
| Fig. 4 | Dashboard overview and incident detail. | Browser screenshot from successfully deployed demo; only synthetic records; include build SHA and date in caption. | Pending live deployment. |
| Fig. 5 | Dataset governance and split diagram. | Source: dataset_admission_and_split.mmd; publication-ready SVG: fig5_dataset_admission.svg; provenance/license/label/hash/lineage gates before train/validation/test. | Original SVG created; no dataset result is implied. |
| Fig. 6 | Ablation and error analysis figures. | Raw predictions and metrics from a reviewed benchmark, not hand-entered values. | Not available until data admission and experiments. |
| Fig. 7 | Drift plots with chronological baseline/shift and per-feature detector signals. | Synthetic runner artifact first, later rights-cleared chronological capture. | Synthetic only for now. |

## Snapshot manifest

Each screenshot or plot destined for the paper must have a sidecar record with:
- filename and SHA-256;
- date/time and timezone;
- repository commit SHA;
- environment/runtime;
- data/fixture ID and dataset hash;
- whether it is synthetic, public-dataset, or live-system evidence;
- original source JSON/log artifact;
- plot code/version/seed;
- caption and exact metric denominator;
- any redactions and why they are necessary.

## Rules

1. No screenshot of a dashboard is a substitute for server health and mutation-boundary tests.
2. No synthetic M8 screenshot should be captioned as live malicious activity.
3. Do not expose environment variables, private hostnames, tokens, personal data, real IPs, or user source code.
4. Never edit a chart after seeing test results without preserving the raw source and chart-generation script.
5. Do not paste the copyrighted figures from the five selected IEEE papers; create our own conceptual figures with a citation in the caption.
