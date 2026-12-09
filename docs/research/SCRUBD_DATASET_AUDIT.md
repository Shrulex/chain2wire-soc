# SCRUBD v6.0 — Reentrancy Function Dataset Audit

**Decision: promising independent function-level evaluation candidate; not admitted until source rights are clarified.** No SCRUBD archive or Solidity file has been copied into Chain2Wire-SOC.

## Pinned source and release

- Repository: https://github.com/sujeetc/SCRUBD
- Inspected branch: `main`; V6.0 release tag, published 2026-03-05.
- Repository root has no `LICENSE`, `LICENSE.md`, `LICENCE`, or other license/copying file in the complete, non-truncated 27,261-entry tree. GitHub repository metadata also has no recognized license.
- The V6.0 tree contains 469 Solidity files under `SCRUBD-CD/data/solidity_codes/` (9,409,926 bytes) and 16 Solidity files under `SCRUBD-SD/data/solidity_codes/` (52,054 bytes). The latter provide 242 function-level examples; these file counts describe the pinned Git tree, not an independently hashed archive.

## Labels and task scope

| Subset | RE functions | Vulnerable | Non-vulnerable | Source files |
|---|---:|---:|---:|---:|
| SCRUBD-CD, crowdsourced real-world | 746 | 227 | 519 | 469 |
| SCRUBD-SD, synthesized scenarios | 242 | 151 | 91 | 16 |

The V6.0 README reports that the CD labels were updated to correct errors. Earlier versions recorded 244/502 in V5.0 and 245/501 in V4.0. The current V6.0 label file is the version to use for any future reproducibility work; older counts must not be mixed into it.

The authors describe a crowdsourced review process involving 63 students and an experienced smart-contract programmer, with an experienced author reviewing/reconciling submissions. The CD set is function-level and is drawn from functions flagged by at least one existing analyser (Conkas, Mythril, Sailfish, Slither or Solhint). It is therefore a reviewed, tool-filtered challenge population—not a random sample of deployed contracts and not a prevalence estimate.

The `is_student` flag has 566 rows marked 1 and 180 marked 0. The 180 direct expert-annotated rows and student-assisted rows should be reported separately as a potential annotation-source sensitivity analysis. Do not treat blank values as safe: the current CD RE field has 227 positives and 519 explicit negatives, while other label columns can be blank. The synthesized SD subset is a separate controlled stress-test set; do not combine it with real-world CD for a single representative test estimate.

## Suitability

SCRUBD is useful as a **function-level external validation candidate** for a model trained on a separate, licence-cleared contract corpus. It offers explicit function names, binary RE decisions and human-written rationale comments. It is not a substitute for a contract-level primary training benchmark and should not be treated as 988 independent contracts: functions cluster within 469 CD contracts and 16 SD source files.

A future evaluation must:
1. group all functions from one contract/source file together;
2. join exact-source duplicates and reviewed project/proxy/library lineage into transitive groups;
3. keep the whole group in one split, with at least two independent groups per class per split;
4. freeze the holdout before tuning;
5. report CD and SD separately, and report student-assisted vs expert-labelled CD strata separately;
6. preserve comments and adjudication provenance for manual review without using the comments as model inputs unless a separate experiment explicitly studies that information.

## Rights and source reuse

The inspected repository tree has no root licence. The readme's statement that sources are included does not by itself grant redistribution or derivative-use rights. Source code is collected from real projects and may be subject to each original copyright holder's terms. Consequently no blanket Apache/MIT/public-domain assumption is made.

Before using or staging any Solidity file, obtain a written dataset-level permission or independently review each source's origin, SPDX header, copyright notice, explorer metadata and source-specific terms. Exclude sources with missing, ambiguous, non-commercial, or otherwise incompatible terms unless a clear legal basis or permission is documented. Do not redistribute source text, graph payloads retaining source snippets, or derived files until that review passes.

## Admission decision

| Gate | Current status |
|---|---|
| V6.0 label counts and source tree inventoried | Documented |
| Function-level label rationale available | Yes, per upstream README |
| Representative population sample | No; CD is tool-filtered, SD is synthesized |
| Contract-grouped split generated | No |
| Root dataset/source licence identified | No |
| Per-file source reuse reviewed | No |
| Suitable independent function-level holdout | Candidate only |
| Approved for Chain2Wire training/evaluation | No |

Use SCRUBD as a **future independent function-level validation candidate only**, after permission and a reproducible per-source ledger. No licence or label verification flags may be set by this audit.
