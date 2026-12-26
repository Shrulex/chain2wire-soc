# R2 — Independent ground-truth admission gate for deterministic verifier ablation

**Status:** not closed. This document records the reproducible evidence boundary rather than manufacturing an accuracy estimate.

**Exact-current-main reproduction:** [workflow #51644718022](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718022), commit `197128b2e9f9bff670a29caa44ae54d32d87f34d`, artifact `17792008446`, ZIP SHA-256 `34a2ececfad41704607cc22a69ce2f7b843fd6a6ca04ff1b43a3de77330dd7dc`. This exact-main rerun confirms the same four-row mechanism limitation; it does not create independent labels or additional execution groups.

## Existing experiment

The current deterministic verifier/provenance experiment executes repository-owned Foundry and package fixtures and records raw evidence:

- Forge stdout/stderr contain the owner-balance invariant before/after values.
- The package verifier records sinkhole-side HTTP transfer bytes.
- Evidence files are hashed and the experiment checks the expected vulnerable/patched and upload/benign outcomes.
- The four current ablation rows reuse two base Forge executions and two base package executions.

The four rows are not four independent execution groups. They are paired synthetic controls built from the same two vulnerable/benign execution pairs. A group-bootstrap interval over those rows would be pseudo-replication and is deliberately not reported.

## Why the current oracle is not independent ground truth

The raw execution oracle is independent of the serialized `SandboxVerdict` field and does not read a hand-authored `ground_truth_attack` boolean. However, the verifier predictions and the derived label are both functions of the same Foundry invariant and sinkhole execution evidence. Therefore:

- verifier-only accuracy is circular/self-consistency, not independent detector accuracy;
- adding repeated executions of the same two fixtures would increase run count but not independent scenario diversity;
- bootstrapping those repeated runs as if they were independent attacks would overstate precision;
- synthetic fixture labels cannot establish real-world SOC false-positive reduction.

This is a protocol limitation, not a CI failure. It cannot be solved by renaming the fixture IDs or repeating the same commands.

## What can be done without paid infrastructure

The repository can continue to test the mechanics: event/evidence linkage, fail-closed verifier behaviour, replay/idempotency, raw evidence integrity, and explicit provenance mismatch controls. These tests are engineering acceptance, not research ground truth.

A defensible R2 effectiveness experiment requires all of the following before any group-bootstrap result is reported:

1. A pre-registered collection of genuinely distinct execution groups (different contracts/packages and exploit/benign mechanisms, not repeated IDs for the same fixture).
2. Labels adjudicated independently of the verifier output and model features, with a written labelling protocol and disagreement handling.
3. A group-disjoint split fixed before model evaluation.
4. Paired score-only, provenance-only, verifier-only and combined predictions on exactly the same held-out groups.
5. Group-level bootstrap intervals, class counts, FP/FN examples and per-group outcomes.
6. A public dataset/source licence audit or an explicitly documented, independently adjudicated repository-owned benchmark whose scope is limited to mechanism testing.

No current admitted dataset in the repository provides independent, labelled runtime execution groups for this exact paired cross-layer verifier task. Treating SmartBugs filename labels, THEIA process labels, or Bastet audit finding tags as runtime exploit ground truth would be a task mismatch.

## External human boundary

An independent security reviewer or dataset curator must supply/approve the ground-truth adjudication protocol and labels for a genuinely distinct execution corpus. This need not involve paid infrastructure, but it does require an independent human action. Until then, R2 remains open and the central provenance-plus-verifier superiority hypothesis remains unproven.

## Independent reviewer intake

The exact intake schema and pre-registration protocol are now available in [R2 independent adjudication protocol](R2_INDEPENDENT_ADJUDICATION_PROTOCOL.md) and [empty CSV template](R2_INDEPENDENT_ADJUDICATION_TEMPLATE.csv). The template is intentionally header-only; no independent reviewer labels have been fabricated or admitted. This reduces the setup work but does not close the human-adjudication gate.

## Evidence

- [Current ablation protocol and adverse result](DETERMINISTIC_VERIFICATION_ABLATION_2026-12-24.md)
- [Workflow evidence](https://github.com/Shrulex/chain2wire-soc/actions/workflows/deterministic-verification-ablation.yml)


## Public dataset screening — candidates not admitted for R2

The public-data search did not identify a dataset that supplies independent runtime execution groups for this exact paired cross-layer verifier task. The following candidates were reviewed and deliberately not promoted to R2 ground truth:

| Candidate | Public evidence | Why it is not admitted as R2 ground truth |
|---|---|---|
| [CVE Smart Contracts](https://zenodo.org/records/22172881), repository [smartbugs/CVE-Smart-Contracts](https://github.com/smartbugs/CVE-Smart-Contracts) | 491 non-refuted CVE-to-contract claims with source/deployed bytecode, taxonomy labels and function locations; original dataset/research metadata CC BY 4.0, but third-party artifacts retain their own terms. | The dataset authors explicitly state that the underlying CVE vulnerability claims are not independently verified. Artifact correspondence validation is not runtime exploit adjudication; no matching cross-layer build/worker/provenance trace is provided. |
| [SmartBugs Consolidated Ground Truth](https://github.com/smartbugs/smartbugs/blob/master/doc/datasets.md) | Described by SmartBugs as 20,455 manually checked positive/negative assessments across source, deployment and runtime contract corpora. | The available dataset description does not establish paired, independently adjudicated runtime execution groups for this verifier's Foundry/strace and package-sinkhole signals. Licence and full data lineage would also need a separate audit before admission. |
| [SolidiFI benchmark](https://github.com/DependableSystemsLab/SolidiFI-benchmark) | 9,369 injected bugs across seven types and 50 base contracts, with injection logs. | Useful for synthetic mechanism stress only. Injection-derived labels are not independent human adjudication or real SOC incident ground truth; repeated injected cases must be grouped by base contract to avoid pseudo-replication. |

These datasets may support separately scoped smart-contract analysis experiments. They do not justify relabelling the current verifier rows, computing group-bootstrap intervals over reused fixtures, or claiming real-world cross-layer provenance-plus-verifier lift. The independent reviewer intake and frozen protocol remain the required admission route.


## PR #296 exact candidate rerun — unchanged evidence boundary

**Candidate run:** [#51657365709](https://github.com/Shrulex/chain2wire-soc/actions/runs/51657365709), code head `f3b91c1951ee2ff070b9d46f16c5316b90d08a7a`.  
**Artifact:** `deterministic-verification-ablation`, artifact ID `17797830444`, ZIP SHA-256 `e47e9cbf7d8866820612a0dfa0b3778c5634b7e7d71e137fd632e1ed79a7daac`.

The rerun still contains four mechanism rows from two base Forge executions and two package executions. The verifier-only result is 2 TP, 2 TN, 0 FP, 0 FN on this constructed mechanism set, but its labels are derived from the same runtime evidence used by the verifier. It is therefore not independent accuracy. No independent execution-group bootstrap interval is estimable. R2 remains open; repeated execution of the same two fixture pairs is not an acceptable substitute for distinct scenario groups and independent ground-truth adjudication.


## v1.0.0-rc.3 exact-main reproduction

The deterministic verifier workflow [#51773580046](https://github.com/Shrulex/chain2wire-soc/actions/runs/51773580046) passed on `417b6b5f10d4bb021d9d71371b87e001aa024672`. It reproduces the four-row mechanism experiment, still based on two Forge and two package executions with labels derived from the verifier's own runtime evidence. This does not supply independent execution groups, non-circular labels, grouped bootstrap intervals or defensible FP/FN effectiveness. R2 remains open; independent human adjudication is the irreducible research input.
