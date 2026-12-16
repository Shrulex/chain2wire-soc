# WitFoo Precinct6 candidate audit — 16 December 2026

**Decision: candidate only; not admitted for Chain2Wire model training or detection-performance evaluation.** This is a promising real-production SOC/provenance dataset, but its labels are partly derived from the same vendor detection/correlation engine that produced its incidents. The source card explicitly says there is no independent, analyst-verified ground truth for the complete corpus. The dataset must not be used to claim independent detector accuracy or to validate Chain2Wire's source-to-build-to-runtime provenance hypothesis.

## Source and release

- Dataset: [WitFoo Precinct6 Cybersecurity](https://huggingface.co/datasets/witfoo/precinct6-cybersecurity)
- Publisher: WitFoo, Inc.; the card identifies the collection as production SOC data from five organisations, collected July–August 2024.
- Dataset card licence metadata: Apache-2.0. The card's licence section also states Apache License 2.0. Re-check the exact release/card commit and repository file inventory before acquisition; this screen is not a legal opinion.
- Dataset card describes approximately 2.1 million sanitised security events, 13,119 incident graphs, 35,133 graph nodes and 634,190 graph edges. It exposes signals, graph nodes, graph edges and incident configurations. A separate 114-million-event variant exists; it is not proposed for this project.
- The card reports 13,119 per-incident GraphML files totalling approximately 143 MB and a merged GraphML graph of approximately 477 MB. These are publisher-reported figures, not locally verified sizes or hashes.
- No dataset file was downloaded, no archive was retained, and no SHA-256 was computed for this screen.

## Label audit and admissible interpretation

The publisher documents three signal tiers:

- `malicious`: events included as leads in incidents produced by Precinct's automated incident-correlation engine.
- `suspicious`: events matching one or more of 261 lead-detection rules but not included in a confirmed incident.
- `benign`: events that did not match a lead rule and do not appear in an incident.

The card reports the following distribution for the 2M variant: 1,899,587 benign (90.4%), 155,520 malicious (7.4%) and 45,256 suspicious (2.2%). These are source-card counts; they have not been independently recomputed.

The card is unusually explicit about the label boundary:

- It states that all labels derive from the Precinct automated incident-correlation engine and that there is no independent, analyst-verified ground truth for the full dataset.
- For malicious records, it distinguishes analyst dispositions. `Disrupted` and `Resolved` are described as human-confirmed malicious; `Investigating` is medium-confidence; `Unprocessed` is automated and unreviewed; `Dismissed` and `False Positive` are negative dispositions.
- Benign and suspicious records have `Unprocessed` disposition because they have no incident association. Therefore the publisher's `benign` label is not independently confirmed safe ground truth.
- The card says `label_confidence` is deterministic corroboration, not the probability an event is malicious. It assigns benign a fixed 0.5 confidence.
- Some incidents may be unlabeled and some benign events may be incorrectly flagged.

Accordingly, do not collapse the three labels to a binary target. Do not call the entire malicious tier ground truth. A future exploratory audit could isolate analyst-confirmed dispositions and separately sample purported benign/suspicious events for independent review, but no such review has been performed here.

## Leakage and circularity controls required before any experiment

The dataset's labels and graph are produced by a vendor engine using 261 lead rules. It also exposes rule matches, suspicion scores, confidence, incident identifiers, attack reports and framework mappings. If the target is the publisher's label or incident membership, using any of those derived fields as model inputs would leak the target-generation process.

A future feature contract must exclude at minimum:

- `label_binary`, `label_confidence`, `suspicion_score`, `is_false_positive`, `disposition`, `disposition_category`;
- `matched_rules`, `incident_ids`, incident membership/lead flags, and the vendor-generated attack-report text;
- MITRE mappings, modus-operandi fields, lifecycle stages and role assignments where they are derived from incident classification.

Any retained input fields must be justified as pre-decision raw telemetry rather than vendor-derived verdicts. Compare rules-only, provenance-only and combined models without feeding the source vendor's answer back into the model.

Group all related rows by incident and stable entity/host identifiers before splitting. Preserve time ordering and do not let an incident graph, its leads and the corresponding flat signal rows cross splits. Organisation-level generalisation cannot be claimed unless organisation-disjoint splits are possible and the anonymised organisation field is present and stable. The publisher reports only five organisations and a July–August 2024 capture window, so external generalisation remains limited.

## Fit to Chain2Wire's research question

**Useful for:** testing multi-vendor SOC event ingestion/normalisation, graph schema mapping, incident/evidence navigation, analyst-workflow ergonomics, and a carefully labelled exploratory study of agreement with an existing SOC correlation engine.

**Not sufficient for:** validating source → build → container → runtime → network provenance across a software delivery pipeline. Its graph primarily models security events, hosts, credentials and network relationships; it does not provide a documented source-control/build-attestation/container-runtime chain. It also cannot establish independent detection performance when its labels are produced by the same upstream detection engine.

## Admission gates

1. Pin the exact Hugging Face dataset commit, card bytes, dataset configuration and file inventory.
2. Verify Apache-2.0 licence text for the exact pinned release and preserve publisher attribution/citation.
3. Acquire only a bounded, documented subset in a free hosted environment; record every selected file's byte size and SHA-256. Do not download the 114M variant to the researcher's laptop.
4. Audit schema, missingness, sanitisation, event-time semantics, organisation/host/incident identifiers, duplicates and cross-config join coverage.
5. Pre-register the feature exclusion list and incident/entity/time grouping strategy before examining model scores.
6. Obtain two genuinely independent reviewers for a sampled label audit, report inter-rater agreement and adjudication, and retain evidence references/digests. Do not invent reviewer identities or agreement statistics.
7. If the audit gates pass, admit only a clearly named subset and claim only what its label source supports. Keep vendor-oracle agreement separate from independently reviewed detection metrics.

## Sources

- [Publisher dataset card](https://huggingface.co/datasets/witfoo/precinct6-cybersecurity) — overview, schema, label distribution, label methodology, disposition caveats, sanitisation and licence.
- [Publisher research page](https://www.witfoo.com/research/precinct-6-dataset/) — publisher's dataset summary and Apache-2.0 statement.
- Dataset-card sections reviewed: Overview; Dataset Configurations; Data Provenance; Labeling Methodology; Ground Truth and Disposition; Scoring; Limitations; License.

**Final status:** promising candidate for an exploratory SOC/provenance integration track; not admitted for model training or performance evaluation. No dataset has been acquired, no reviewer audit has been completed, no model has been trained and no detection metric is claimed.
