# Experiment Log

No experiments have been executed yet. Add one section per run; never insert estimated or illustrative metrics as results.

## Required run template

### EXP-YYYYMMDD-NNN — short title

- Hypothesis:
- Ablation family: A1 / A2 / A3 / exploratory
- Git commit SHA:
- Dataset manifest version:
- Dataset and split hashes:
- Scenario IDs:
- Model / baseline:
- Configuration hash:
- Seed:
- Environment (OS, CPU, GPU, RAM, runtime, library versions):
- Start/end time:
- Command:
- Raw artifact paths:
- Metrics:
- Confidence intervals / repeated seeds:
- Errors, exclusions, and deviations:
- Interpretation:
- Follow-up:
- Status: planned / running / completed / failed / invalidated


## M2 planned runs (not yet executed)

### Planned GNN run — R-GCN + relation-specific GATv2
- Hypothesis: typed AST/CFG/DFG/hook/SSA edges and attention-guided slices improve sink localization over isolated lexical rules.
- Split unit: package/repository or contract identity; no shared group ID across train/validation/test.
- Primary metric: PR-AUC on a held-out group-disjoint test set; secondary: per-class precision/recall, top-k sink recall, calibration, parsing latency.
- Training code: `services/graph_ml/train_gnn.py`.
- Dataset format: JSONL rows with `group_id`, `split`, `dataset_id`, serialized `graph`, and binary syntax-node `labels`.
- Current status: **planned**. No dataset has been admitted and no model has been trained.

### Planned QLoRA run — Qwen2.5-Coder-7B-Instruct
- Hypothesis: supplying attention-guided code slices instead of full source reduces prompt tokens while retaining evidence-grounded JSON findings.
- Split unit: package/repository or contract identity; no group leakage.
- Output schema: hypothesis, severity, confidence, evidence ranges, optional Foundry PoC template, limitations.
- Training code: `services/graph_ml/train_qlora.py`; inference: `services/graph_ml/audit.py`.
- Current status: **planned**. No base model has been downloaded, no adapter trained, and no token-reduction result measured.
