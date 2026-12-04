# Chain2Wire-SOC

**Cross-layer AI-assisted security operations for software supply-chain and DeFi threat detection.**

Chain2Wire-SOC investigates whether correlating pre-deployment code provenance with runtime encrypted-flow telemetry, then requiring deterministic verification before SOC disposition, can improve multi-stage attack detection and reduce false-positive triage.

## Research question

Does cross-layer provenance correlation combined with deterministic security verification (`forge test` and `strace`) improve multi-stage attack detection and reduce false-positive SOC decisions compared with isolated detectors and text-only multi-agent triage?

## Project status

- **Phase 0 — Architecture and protocol freeze:** in progress.
- **Implementation milestones M1–M6:** not started / not yet evidenced in this repository.
- **Experimental results:** none recorded yet. No performance claims should be treated as achieved results.

## Hardware-aware development

The current development machine is Windows 11, 16 GB RAM, Intel Core i5-1135G7 with likely integrated Intel Iris Xe graphics, and only 1.96 GB reported free storage. Docker Desktop is not installed. The local machine is therefore not the assumed 1–2 CUDA GPU training environment in the original charter.

Development will use:
- CPU-compatible unit tests and mock services locally;
- small models and bounded fixtures on the laptop;
- optional cloud GPU sessions for model training, with environment, cost, artifact, and reproducibility records;
- external or secondary storage for datasets, container images, and checkpoints.

Do not download datasets or large model weights to the laptop until adequate storage is available.

## Documentation map

- `docs/phase0/SRS.md` — requirements and acceptance criteria.
- `docs/phase0/ARCHITECTURE_AND_API.md` — components, event flow, and shared contract requirements.
- `docs/phase0/DATASET_PROTOCOL.md` — dataset governance and leakage prevention.
- `docs/phase0/THREAT_MODEL.md` — trust boundaries and sandbox requirements.
- `docs/phase0/TEST_PLAN.md` — test strategy and gates.
- `docs/phase0/RESEARCH_METHODOLOGY.md` — hypotheses, baselines, metrics, and ablations.
- `docs/phase0/SUBMISSION_PLAN.md` — report, paper, demo, and viva evidence.
- `docs/research/` — append-only research and experiment records.

## Safety boundary

All attack fixtures are synthetic or explicitly authorized datasets, run only in disposable isolated lab environments. Never use real credentials, production systems, public targets, or uncontrolled malware samples.

## Development principles

1. Evidence before claims: every milestone requires tests and artifacts.
2. Reproducibility: record commit SHA, configuration, seeds, dataset hashes, and environment for experiments.
3. Fail closed: unknown, timed-out, or harness-error verification is not equivalent to a clean verdict.
4. Data integrity: preserve source labels and licensing; do not infer malicious ground truth from unlabeled collections.
5. Resource-aware implementation: CPU/mock mode is a first-class path, not a broken fallback.
