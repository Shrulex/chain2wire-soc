# Chain2Wire-SOC Research Log

> Append entries chronologically. Do not rewrite earlier observations to make outcomes appear successful. Corrections should be new dated entries.

## 2026-12-04 — Project initialization and Phase 0

- **Project:** Chain2Wire-SOC.
- **Research question:** Does cross-layer provenance correlation combined with deterministic security verification (`forge test` + `strace`) improve multi-stage attack detection and reduce false-positive SOC decisions versus isolated detectors and text-only multi-agent triage?
- **Repository:** `Shrulex/chain2wire-soc`, private, default branch `main`; repository access verified. Initial repository size was reported as zero and root contents returned “repository is empty”.
- **Environment supplied by researcher:** Windows 11; 16 GB RAM; Intel Core i5-1135G7; likely Intel Iris Xe integrated graphics; 1.96 GB free storage as initially reported; Docker Desktop not installed.
- **Constraint:** local Docker and dataset/model acquisition are blocked by low free storage. Local CUDA training is not assumed. Use CPU/mock development and optional remote GPU only after recording the runtime.
- **Source documents consulted:** Chain2Wire-SOC Project Charter, GitHub Roadmap v2.0, and Implementation Blueprint in the user's Library.
- **Critical protocol decisions:** cross-layer correlation is the central contribution; GNN, TTA, and agents are supporting components. Dataset provenance and leakage prevention are mandatory. DoH and QUIC are separate application/transport dimensions. Zeek conn.log alone does not provide required packet sequences. Sandbox failures/timeouts are not benign verdicts. No Docker socket mount into the sandbox.
- **Initial repository action:** Phase 0 documentation baseline being committed. Commit SHA to be appended after GitHub confirms it.
- **Experiments:** none run. No model performance or end-to-end functionality is claimed.

- **Phase 0 repository baseline commit chain:** first commit `c1df6e76a6c88d43c7b5b5b0371de7ce907c0760`; subsequent files were added as individual commits on `main`. Current implementation baseline commit at the time of this entry: `3cc87274a32bafe7d242457a2c2a54e5def9de72`.
- **Repository verification:** root, Phase 0 documents, research records, shared schema, and CI workflow paths were read back from GitHub after writes.
- **Validation status at that time:** GitHub Actions workflow was added, but no workflow run was yet visible at the time of verification. Tests had not been executed locally.

## 2026-12-05 — Environment correction and Phase 0 CI validation

- **Storage correction:** the initial 1.96 GB free-space figure was superseded by the researcher's PowerShell output. C: had 12,699,545,600 bytes free (about 11.83 GiB). The 14.97 GB volume labelled `Image` was identified as hidden GPT partition type `Recovery`; it is not project storage and must not be modified or repurposed. Dell support and Windows recovery partitions are also excluded.
- **Existing main-branch CI:** run `47283264797` at commit `33b12261ec41d3bbedaa106e4377db1567f627a7` completed successfully. Python 3.11 installed the package and development dependencies; all 9 then-existing schema tests passed in 0.12 seconds.
- **Compose defect identified:** the Neo4j health check mixed `NEO4J_AUTH` with a separate/unset `NEO4J_PASSWORD` and used incorrect dollar escaping. This could cause the health check to authenticate with a value different from the server's configured password.
- **PR #1 changes:** a single `NEO4J_PASSWORD` now supplies both `NEO4J_AUTH` and the health-check shell environment. `.env.example` documents that variable. Added YAML-level tests for opt-in profiles, health-check credential consistency, and absence of a host Docker-socket mount. CI now runs all pytest tests and `docker compose config --quiet`.
- **PR #1 CI:** run `47472087313` on tested head commit `eea5526f1fd5ef58ea456bbdbe0b9b52de85f2cc` completed successfully. All 12 tests passed in 0.11 seconds; `docker compose config --quiet` also completed successfully. This validates parsing and Compose interpolation on the hosted runner without starting containers.
- **Cloud execution decision:** GitHub Actions is used for CPU CI; Colab/Kaggle are reserved for temporary notebook-based model experiments; a dedicated controlled Linux host is needed for persistent multi-service integration and disposable security workers; Render or a similar web host is reserved for a later dashboard/API demonstration.
- **Limitations:** no Docker containers were started; Redpanda and Neo4j startup/health, Zeek capture, Anvil/Foundry, strace instrumentation, worker isolation, and end-to-end event flow remain untested. No model training or performance experiment has been run. These results do not mark Phase 0 complete.
