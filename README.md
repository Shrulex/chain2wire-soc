# Chain2Wire-SOC

## Current audited release snapshot — 30 December 2026

**Latest immutable prerelease:** [v1.0.0-rc.7](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.7).  
**Exact tag target:** `9cb2db493f14fdb93ff1a53d33a380693114c9b9`.  
**Annotated tag object:** `93ce571d352bfba5ab1efea069d11b327679f56d` (unsigned).  
**Release gate:** [#52756511654](https://github.com/Shrulex/chain2wire-soc/actions/runs/52756511654). All 15 mandatory workflows passed on the exact RC.7 target SHA. RC.7 is a research/lab prerelease, not production certification.

The canonical status report is [docs/FINAL_PROJECT_STATUS_AND_VERDICT.md](docs/FINAL_PROJECT_STATUS_AND_VERDICT.md); detailed release evidence and clean-clone reproduction steps are in [docs/release/V1.0.0_RC_NOTES.md](docs/release/V1.0.0_RC_NOTES.md).

## Research verdict

- R1 SynthChain event-level lineage and paired graph/tabular efficacy remain BLOCKED_EXTERNAL / NOT_ADMITTED. UNKNOWN labels are not benign.
- R2 independent execution groups and blinded adjudication remain BLOCKED_EXTERNAL / NOT_ADMITTED.
- R3 ICJ is a negative result: 0% calibrated coverage, with all 166 findings abstained; TF-IDF outperformed the LLM baselines.
- R4 TTA showed no detection lift and remains quarantined from LIVE scoring.
- GraphSAGE showed no transfer advantage over the edge-logistic baseline on the calibrated CESNET benign cohort.

The central cross-layer provenance hypothesis is not established. Production LIVE remains NO-GO pending independent security and operational acceptance.

## Quick start

```bash
git clone https://github.com/Shrulex/chain2wire-soc.git
cd chain2wire-soc
git checkout v1.0.0-rc.7
python -m pip install -r requirements/ci-py311-linux.lock
pytest -q
```

A clean-clone test does not acquire every external research dataset or rerun all research experiments. See `docs/research/` for dataset manifests and experiment-specific instructions.

## Project architecture and operations

The platform separates DEMO and LIVE operating modes and combines streaming telemetry ingestion, normalization, durable evidence persistence, correlation, deterministic verification, triage and read-only dashboard/API surfaces. See [the operator manual](docs/USER_OPERATOR_MANUAL.md), [architecture documentation](docs/architecture/) and [security documentation](docs/security/).

