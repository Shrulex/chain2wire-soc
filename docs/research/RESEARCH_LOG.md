# Chain2Wire-SOC Research Log

> Append entries chronologically. Do not rewrite earlier observations to make outcomes appear successful. Corrections should be new dated entries.

## 2026-12-04 — Project initialization and Phase 0

- **Project:** Chain2Wire-SOC.
- **Research question:** Does cross-layer provenance correlation combined with deterministic security verification (`forge test` + `strace`) improve multi-stage attack detection and reduce false-positive SOC decisions versus isolated detectors and text-only multi-agent triage?
- **Repository:** `Shrulex/chain2wire-soc`, private, default branch `main`; repository access verified. Initial repository size was reported as zero and root contents returned “repository is empty”.
- **Environment supplied by researcher:** Windows 11; 16 GB RAM; Intel Core i5-1135G7; likely Intel Iris Xe integrated graphics; 1.96 GB free storage; Docker Desktop not installed.
- **Constraint:** local Docker and dataset/model acquisition are blocked by low free storage. Local CUDA training is not assumed. Use CPU/mock development and optional remote GPU only after recording the runtime.
- **Source documents consulted:** Chain2Wire-SOC Project Charter, GitHub Roadmap v2.0, and Implementation Blueprint in the user's Library.
- **Critical protocol decisions:** cross-layer correlation is the central contribution; GNN, TTA, and agents are supporting components. Dataset provenance and leakage prevention are mandatory. DoH and QUIC are separate application/transport dimensions. Zeek conn.log alone does not provide required packet sequences. Sandbox failures/timeouts are not benign verdicts. No Docker socket mount into the sandbox.
- **Initial repository action:** Phase 0 documentation baseline being committed. Commit SHA to be appended after GitHub confirms it.
- **Experiments:** none run. No model performance or end-to-end functionality is claimed.
