# M4-E2 deterministic verification/provenance ablation — 24 December 2026

**Workflow:** [Run #51513619317](https://github.com/Shrulex/chain2wire-soc/actions/runs/51513619317)  
**Source commit:** `fffbdb4618bc7352562e224ef961f264ea17163a`  
**Artifact:** `deterministic-verification-ablation`, SHA-256 `e25a25716a7c41a2aa78fc3e717f284e8183aefcadc28fc41f5583037f00ae56`.

## Protocol correction

The previous runner embedded a boolean attack label in each scenario. This revision removes those flags. For each controlled scenario it derives the label from two raw runtime evidence streams:

1. Foundry's raw invariant marker (before/after unauthorized-owner balance).
2. Sinkhole HTTP event JSONL recording the bytes actually received.

The runner records SHA-256 hashes for Foundry stdout, stderr and sinkhole event files. It does not read `SandboxVerdict` or a scenario `attack` field to assign the label. Tests exercise positive and negative execution-oracle cases.

## Results

Four scenario rows are evaluated from two base Foundry executions (vulnerable/patched) and two base package executions (upload/benign):

| Condition | Accuracy | F1 | Recall | FPR | Notes |
|---|---:|---:|---:|---:|---|
| Score only | 0.75 | 0.80 | 1.00 | 0.50 | One benign false positive |
| Provenance + score | 0.75 | 0.667 | 0.50 | 0.00 | Misses attack with provenance mismatch |
| Deterministic verifier only | 1.00 | 1.00 | 1.00 | 0.00 | Circular: raw execution oracle uses the same underlying verifier executions |
| Provenance + deterministic verifier | 0.75 | 0.667 | 0.50 | 0.00 | Same result as provenance + score in this four-row fixture |

This does not show incremental deterministic-verification lift when provenance is already required. The verifier-only perfect score is a self-consistency check against a runtime oracle built from the same Foundry/sinkhole executions, not independent detection performance.

## Uncertainty and claim boundary

No group-bootstrap interval is reported. Four scenario rows reuse only two base Forge executions and two package executions; treating the rows as independent groups would be pseudo-replication. The test set is four hand-constructed cases and is not an independent public incident dataset or analyst-labelled SOC evaluation.

**Conclusion:** this is a better controlled integration/mechanism test and removes hand-authored attack flags. It does **not** complete the research ablation. R2 remains open pending independent labels, substantially more independent execution groups, a defensible grouped uncertainty analysis, and a real-data paired ablation. The central cross-layer provenance plus deterministic-verification hypothesis remains unproven.
