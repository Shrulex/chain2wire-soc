# R1 publisher/custodian crosswalk request

**Purpose:** request the minimum source-native evidence needed to resolve SynthChain v4 step-event lineage and timestamp semantics. This is a prepared request, not evidence that it has been sent or answered.

## Suggested contact routing — prepared, not sent

The current record page for DOI `10.5281/zenodo.23884315` was not directly retrievable during this audit, so confirm its version-specific creator and contact metadata before sending. Public research pages identify the following likely first contacts for the SynthChain creator team:

- **Primary proposed contact:** Zhuoran Tan — public email `tzrzhuoran@outlook.com` on the author's public profile. The public contributor metadata for the SynthChain dataset family lists Zhuoran Tan among the contributors. Profile: https://wapiti08.github.io/about/ .
- **Secondary proposed contact / CC:** Wenbo Guo — public email `wenbo002@e.ntu.edu.sg` on his Nanyang Technological University research homepage; that page lists him as a co-author of *An Empirical Study of Observability Limits in Advanced Software Supply Chain Attacks*. Profile/publications: https://about.honywen.com/publications .
- **Custodian authority:** neither public profile proves that either person is the authorised custodian for this exact Zenodo version. Ask the recipient to confirm authority or redirect to the publisher-designated custodian. Prefer the current Zenodo record's Contact owner function where available.

**No message has been sent.** These are public contact routes for a request, not evidence of publisher response, source crosswalk, licensing confirmation, or custodian attestation.

### Ready-to-send cover message

**To:** `tzrzhuoran@outlook.com`  
**Cc:** `wenbo002@e.ntu.edu.sg`  
**Subject:** SynthChain v4 — request for source-native step-event lineage crosswalk and timestamp semantics

Dear Dr Tan and Dr Guo,

I am preparing an independent, reproducible research evaluation using the SynthChain v4 dataset (Zenodo version record DOI `10.5281/zenodo.23884315`). Our current audit can identify the published step-event rows and reproduce bounded timestamp-sensitivity counts, but it cannot verify exact event-to-source-record lineage because the required source-native locators and producer timestamp semantics are not present in the material we have.

Could you please provide, or direct me to the authorised dataset custodian who can provide, the versioned crosswalk and metadata described in the attached `R1_PUBLISHER_CROSSWALK_REQUEST.md`? In particular, we need exact archive-member and physical record/line or Parquet row locators, raw event IDs, original timestamp strings with timezone and precision semantics, producer/parser version and configuration, IOC-to-source mappings, component-level licence terms, and a SHA-256-bound custodian statement.

For reference, our pinned archive SHA-256 is `b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893`. We will preserve unknown, ambiguous, and unsupported mappings rather than infer benign labels or force a match. We will not use the data for confirmatory efficacy claims until the crosswalk and source rights have been independently reviewed.

If you are not the appropriate contact for the v4 record, I would appreciate a pointer to the dataset publisher/maintainer or institutional custodian.

Thank you for your time.

Best regards,  
[Your name]  
[Institution / programme]  
[Contact details]

## Dataset and frozen references

- Dataset: SynthChain v4 public release, [Zenodo record 23884315 / DOI 10.5281/zenodo.23884315](https://doi.org/10.5281/zenodo.23884315), latest-version record in the concept DOI lineage.
- Rights caveat: the record declares CC BY 4.0, but the archive root LICENSE and component-level terms govern reuse. Do not transfer the earlier v1 record's licence statement to the v4 artifact without file-level rights review.
- Pinned archive SHA-256: `b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893`.
- Scope: 82,094 step-event rows from SC1, SC2 and SC4.
- Protocol: `R1_SYNTHCHAIN_V4_BOUNDED_ABLATION_PROTOCOL.md`.
- Current admission: **NOT_ADMITTED** for supervised detection or graph-versus-tabular efficacy claims.

## Requested deliverables

Please provide a versioned, machine-readable crosswalk (CSV or Parquet plus schema and data dictionary) with one row per step-event reference and, where available, the exact source-record locator.

Required fields:

| Field | Requirement |
|---|---|
| `step_event_id` | Stable unique identifier for the step-event row; if absent, provide exact source row hash and row number. |
| `scenario_id` | Original scenario identifier (SC1–SC7). |
| `source_file_original` | Original publisher path, unchanged. |
| `archive_member_path` | Exact archive member path. |
| `raw_record_locator` | One-indexed physical line number, byte offset, Parquet row-group/row index, or another deterministic source-native locator. |
| `raw_record_id` | Stable native event/record ID where present. |
| `timestamp_original` | Exact serialized timestamp string, not a rounded/reformatted value. |
| `timestamp_timezone` | Explicit timezone or explicit statement that timezone is absent/naive. |
| `timestamp_precision` | Source serialization precision and any conversion applied. |
| `source_type` | Exact source-native telemetry type. |
| `link_method` | Publisher method/version used to derive the relationship. |
| `link_confidence_or_status` | Publisher-defined status only; do not create a new probabilistic score unless its semantics are documented. |

Please also provide:

1. The source code/version and configuration that generated step-event excerpts and normalized telemetry.
2. The timestamp interpretation for each source type, including whether naive timestamps are UTC, local time, or source-local and whether this differs by scenario.
3. The exact serialization and precision rules, including treatment of fractional seconds and daylight-saving transitions.
4. The meaning and provenance of all blank references, non-literal references and Parquet offsets.
5. The mapping from publisher IOC references to raw archive members and exact source records, including the one-indexed/zero-indexed convention.
6. Any known duplicate, reused, aggregated or derived records, and whether one raw record may legitimately support multiple step events.
7. Dataset licence/terms and the custodian or publisher contact authorised to attest to the crosswalk.

## Questions requiring explicit answers

- Are naive timestamps UTC? If yes, does that apply to every source type and all seven scenarios?
- Does the step-event generator preserve the raw source timestamp or transform it?
- Are source-file references intended to identify a file only, or a particular record within that file?
- Are the 82,094 step-event rows a complete list of events or selected excerpts?
- Can the publisher confirm the reported 2,919 unique positive IOC file-line references and their line-number semantics?
- What is the authoritative interpretation of the 78 Parquet offsets, four blank references and 685 literal nonmatches reported in earlier audits? (Use the latest pinned audit for the final counts; these categories must not be conflated.)

## Acceptance and integrity requirements

- Supply the crosswalk with a stable version identifier, creation date, schema, source provenance and SHA-256.
- Do not overwrite earlier versions; provide a changelog if corrected.
- Include an authorised custodian declaration confirming the source and generation process.
- Permit independent reviewers to inspect source bytes and proposed locators while blinded to model outputs.
- Preserve unresolved and ambiguous mappings; do not force every row to match.
- Do not provide or imply benign labels for rows absent from IOC ground truth.

## Existing reproducible audit boundary

The R1 protocol documents 2,623 conservative candidates under the naive-distinct timestamp policy and 28,910 candidates under the UTC-normalized sensitivity policy, with 5,144 ambiguous UTC candidates. The UTC policy adds 26,287 candidates and remains unverified because the publisher parser implementation is absent. A separate exact-field linkage audit previously found 2,619 unique SC4 Zeek links, while most Suricata rows did not match under strict precision. These are candidate links, not admitted ground truth.

The independent reviewer packet, reviewer-specific hashes, and acceptance protocol are already documented in `R1_SYNTHCHAIN_V4_BOUNDED_ABLATION_PROTOCOL.md`, `R1_EXTERNAL_REVIEWER_INSTRUCTIONS.md` and `EXTERNAL_VALIDATION_RUNBOOK.md`. The publisher response must be bound to those exact frozen hashes before admission is reconsidered.

## Reply format

Please respond with either:

- **SUPPORTED:** attach the requested crosswalk, schema, source-code/version references and signed/authenticated custodian statement; or
- **UNAVAILABLE:** identify each unavailable field and explain whether the publisher can supply a corrected release or a narrower authoritative crosswalk.

A partial response is useful, but all missing fields must remain explicitly unresolved.

**No response is assumed.** Until the requested evidence is received and independently checked, R1 remains NOT_ADMITTED and the paired graph/tabular experiment remains unrun.
