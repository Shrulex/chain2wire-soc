# R2 external dataset screening — 30 December 2026

## Purpose

R2 requires independent execution groups for the deterministic-verifier ablation, with non-circular labels, two blinded reviewers, adjudication and custodian attestation. This note records public benchmark alternatives screened before treating any dataset as an R2 substitute.

## Screened sources

| Source | What it provides | Why it does not close R2 |
|---|---|---|
| [Datadog Malicious Software Packages Dataset](https://github.com/DataDog/malicious-software-packages-dataset) | 29,847 (and growing) manually triaged malicious package samples across npm, PyPI, IDE extensions and AI skills; Apache-2.0 dataset license. | Positive-only. The project states that absence from the manifest is inconclusive, and warns that samples contain active malware and must not be run on a normal machine. The corpus is selection-biased toward GuardDog discovery. It is useful for static evidence screening, not as a balanced runtime execution-group cohort. |
| [Backstabber's Knife Collection](https://github.com/cybertier/Backstabbers-Knife-Collection) | Historically curated malicious packages from npm, PyPI and RubyGems; the associated study reports 174 obtainable packages from 2015–2019. | Old, positive-only, and access to the collection is granted on justified request. It has no paired benign execution cohort or current source/runtime trace manifest. |
| [SmartBugs Curated](https://github.com/smartbugs/smartbugs-curated) | 143 Solidity contracts with tagged vulnerability locations/taxonomies; designed for evaluating automated analyzers. | Vulnerable-source annotations, not paired benign/malicious runtime execution groups. The repository notes that source contracts retain their original licenses. |
| [SmartBugs Consolidated Ground Truth (CGT)](https://github.com/gsalzer/cgt) | A consolidated benchmark with 20,455 manually checked positive and negative assessments across multiple smart-contract datasets. | The labels are source/bytecode weakness-property assessments. They are promising for a separately scoped static weakness-verifier experiment, but do not supply the independent Foundry/strace execution groups required by the current R2 protocol. |
| [HORUS](https://github.com/christoftorres/Horus) and *The Eye of Horus* | A graph/logic framework and historical Ethereum attack analysis; the paper reports 1,888 attacked contracts and 8,095 adversarial transactions. | Reproduction requires historical transaction replay through a fully synced Ethereum archive node. This is not a ready-to-use, paired Foundry/host-execution corpus and is outside the current zero-purchase, bounded R2 scope. |

## Admission decision

**None of the screened sources is admitted as a substitute for R2.** Datadog and Backstabber provide manually triaged malicious package identities but no matched benign execution groups; SmartBugs Curated is positive-only; CGT provides stronger independent source-level labels but not runtime execution traces; HORUS requires a different historical-chain replay methodology.

The CGT corpus may support a future, separately registered source-level verifier comparison. If pursued, it must be labelled as a distinct task and must not be merged into R2's runtime-verifier claims.

## Required R2 handoff

To close the current R2 protocol, obtain:
1. Distinct, independently sourced execution groups for both malicious and benign cases, with group IDs and source/license/hash provenance.
2. Evidence not produced by the verifier under test for the ground-truth labels.
3. Two blinded reviewers' independent decisions and a third adjudicator for disagreements.
4. A custodian attestation and a frozen split/power plan before test scoring.

The class-stratified paired group bootstrap is implemented in `eval/score_r2_verifier_ablation.py`; it improves uncertainty estimation but does not create independent groups or labels.
