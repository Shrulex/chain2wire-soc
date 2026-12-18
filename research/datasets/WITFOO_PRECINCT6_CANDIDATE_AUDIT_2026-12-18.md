# WitFoo Precinct6 Cybersecurity — refreshed candidate audit

**Audit date:** 18 December 2026  
**Decision:** candidate only; not admitted for Chain2Wire model training or primary detection-performance evaluation.

## Release and source reconciliation

- Publisher: WitFoo, Inc.
- Small companion: witfoo/precinct6-cybersecurity, version 2.1.0, DOI https://doi.org/10.57967/hf/12080, Hugging Face licence metadata Apache-2.0, page size 8.41 GB.
- Large companion: witfoo/precinct6-cybersecurity-100m, version 2.1.0, DOI https://doi.org/10.57967/hf/12079, publisher page size 13.4 GB.
- Current publisher research page: https://www.witfoo.com/research/precinct-6-dataset/
- The publisher identifies the large build as 114,421,340 live signal rows captured from five organisations between 26 July and 28 August 2024; 51,371 incident provenance graphs; 238,511 historical incident leads; a merged graph with 67,166 nodes and 101,328,727 edges. The page calls the release v2.1.0, built 22 September 2026.
- The smaller HF card describes 2,011,674 live signals from four organisations, 51,371 incident graphs, 238,511 embedded triggering signals and 47,585 nodes / 1,740,438 edges. The HF page lists 8.41 GB.
- These are publisher-declared release descriptions, not counts independently recomputed by Chain2Wire. The HF viewer/card snapshot, publisher page and the earlier 16 December note contain differing historical figures (including an obsolete 13,119-graph count and an older label table whose totals do not match the current publisher summary). Do not silently combine those figures or pin the old counts as current v2.1.0 ground truth. A reproducible acquisition still needs the exact full dataset revision, file inventory, per-file SHA-256 and the shipped signals/metadata.json and graph/metadata.json recomputed against selected files.
- The publisher states that v1 was withdrawn after a sanitisation review found some values escaping sanitisation in JSON-escaped Windows event text and a stream field. Any future acquisition must be v2.1.0 only; v1 results are not comparable and must be discarded.

## What the data contains

The signals table contains timestamps, message types, stream/pipeline names, source/destination IPs and ports, protocol, hosts, usernames, actions, severity, vendor code and sanitised source messages. The repository also exposes graph node/edge configurations, per-incident GraphML and incident reports. This is relevant for testing SOC signal ingestion and vendor-supplied incident/provenance navigation.

The publisher's large-corpus summary reports five organisations, but one contributed 99,556,527 rows (87.0%) and the smallest contributed 23. The live capture covers only 33 days in mid-2024. The large-corpus summary reports 7,728 malicious live-signal rows; the separate 238,511 historical incident leads are incident leads and must not be merged into the live-signal denominator without preserving their distinct time and label semantics. The label distribution is extremely imbalanced.

## Label provenance and leakage

The publisher documents three signal tiers:
- malicious: events included as leads in incidents produced by Precinct's incident-correlation process;
- suspicious: events matching one or more lead-detection rules but not included in a confirmed incident;
- benign: events which match no lead-detection rules and appear in no incident.

The publisher states that the labels are machine-derived from 261 lead-detection rules across 158 security products and explicitly says the complete dataset does not have independent analyst-adjudicated ground truth. This makes it useful for vendor-oracle agreement and integration analysis, not as an independent test oracle for a detector whose purpose is to improve SOC detection/correlation. A no-rule/no-incident row is not an independently verified benign negative.

Before any exploratory model work, exclude verdict-derived inputs from features at minimum:
- label_binary, label_confidence, suspicion_score, is_false_positive;
- disposition, disposition_category, status_name, incident_ids;
- matched_rules, vendor-generated attack reports, incident/lead membership;
- attack_techniques, attack_tactics, defense_techniques, modus-operandi and lifecycle fields;
- set_roles and graph-edge/node label attributes generated from incident classification.

Preserve these fields in a separate evidence/target sidecar for auditing only. Do not use them as model inputs when predicting the publisher's own label or incident membership. Keep incident IDs, host/entity identifiers, organisation and time windows together during splitting. A random row split would leak correlated event families and incidents.

## Relevance to Chain2Wire

**Suitable for:** a clearly-labelled exploratory SOC/provenance integration track; schema and parser tests; graph traversal and incident-navigation checks; analyst-workflow integration; and a vendor-oracle agreement study with explicit target-leakage controls.

**Not sufficient for:** validating Chain2Wire's central source-control → build → attestation → image → runtime/network provenance hypothesis. The graph describes vendor-derived SOC events and entity relationships, not a documented software supply-chain/runtime provenance chain. Nor can the same upstream vendor labels independently validate detection performance.

## Acquisition gate

1. Pin the exact v2.1.0 DOI/release and full HF revision; the short revision shown in the browsed file listing is not a substitute for a complete commit SHA.
2. Preserve the exact licence text, publisher attribution and citation.
3. Acquire a bounded subset only in a free hosted environment. Do not download the 8.41 GB or 13.4 GB corpus to the researcher's laptop.
4. Record each selected file's exact path, byte size, SHA-256 and matching metadata JSON; recompute counts and joins from selected files.
5. Audit timestamp semantics, organisation skew, identifiers, sanitisation, duplicates and event/graph crosswalk coverage.
6. Pre-register the feature exclusion and incident/entity/time grouping rules.
7. Obtain two genuinely independent label reviewers and report their sample, agreement and adjudication before any primary accuracy claim. No such audit currently exists.

**Final status:** no data acquired, no file hashes, no reviewer audit, no trained model and no metric. Apache-2.0 is declared by the publisher/HF release, but this does not resolve the dataset's methodological limitations or establish its labels as independent ground truth.
