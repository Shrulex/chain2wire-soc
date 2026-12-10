# Proposed IEEE manuscript outline

**Working title:** Chain2Wire-SOC: Provenance-Conditioned Cross-Layer Evidence and Deterministic Verification for Supply-Chain Threat Triage

The title is provisional and must be aligned with the final evaluated scope. Avoid claiming "AI-driven autonomous detection" if the experiment only evaluates deterministic policy and optional untrained model foundations.

## 1. Abstract
Problem; gap; method; data/experimental design; quantitative findings only after completion; limitations.

## 2. Introduction
Software supply-chain and smart-contract risk; why code-only and flow-only alerts are insufficient; problem of causality and false SOC conclusions; central research question and contributions.

## 3. Background and Related Work
3.1 Multi-source host/network provenance correlation and attack reconstruction (CrossHound; Deepro; additional SIEM and provenance work).  
3.2 Malicious package detection and static/dynamic fusion (PROFMAL, DySec; MalPacDetector as a supplementary comparator).  
3.3 Encrypted-flow and unknown traffic detection (HyperVision).  
3.4 Graph-based smart-contract analysis and rule/invariant verification (Liu et al.; later add ContractScanner/VulDet).  
3.5 Explicit-identifier provenance and deterministic verification compared with tuple/time-window correlation and anomaly-based path reconstruction.  
A formal search protocol and inclusion/exclusion matrix must be recorded before the final literature section.

## 4. Problem Formulation and Threat Model
Entities, evidence types, trust boundaries, attacker capabilities, non-goals, assumptions. Formalize explicit edge creation and verifier-linked disposition. State that timestamps do not prove causality.

## 5. Chain2Wire-SOC Design
5.1 Shared event envelope and provenance identifiers.  
5.2 Code graph and optional GNN scoring.  
5.3 Payload-free encrypted-flow features and drift observations.  
5.4 Deterministic package and Solidity verification.  
5.5 Provenance graph / Investigator / Challenger / Judge.  
5.6 Read-only dashboard / SARIF outputs and privacy boundary.

## 6. Experimental Methodology
Datasets and rights; label semantics; leakage groups; chronological splits; baselines; thresholds; metrics; confidence intervals; reproducibility environment and resource constraints.

## 7. Results
Only measured results from admitted data. Separate engineering tests from detection metrics. Report sample exclusions, coverage, failed verification, false alerts and uncertainty.

## 8. Ablation and Error Analysis
Isolated versus cross-layer; no-verifier versus verifier-gated; score-only versus deterministic policy; graph/runtime components; chronological drift; false positive/negative root causes.

## 9. Discussion
Operational cost, model limitations, portability, free-tier/deployment constraints, dataset bias, coverage gaps, human review, sandbox isolation boundaries.

## 10. Threats to Validity
Construct, internal, external, conclusion, leakage, label quality, execution environment, and survivorship/filtering biases.

## 11. Responsible Disclosure / Ethics
No real malware is executed by the public demo; dataset/contract rights; private and sensitive data handling; no production containment; human review.

## 12. Conclusion
Answer the hypothesis without overstating evidence; describe future validation.

## Required appendices
A. Full dataset/license/label manifest.  
B. Exact split groups and SHA-256 values.  
C. Hyperparameters, seed, commit, environment.  
D. Full metric definitions/confusion matrices.  
E. Reproduction commands and safe-demo instructions.
