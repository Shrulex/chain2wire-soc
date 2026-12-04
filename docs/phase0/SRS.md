# System Requirements Specification (SRS)

**Status:** Draft for Phase 0 freeze  
**Project:** Chain2Wire-SOC  
**Version:** 0.1.0

## 1. Purpose and scope

Chain2Wire-SOC is a research prototype for correlating software supply-chain and Solidity code findings with runtime encrypted network-flow evidence, then grounding SOC triage in deterministic verification. The system is not a production malware-analysis service and must not execute untrusted artifacts outside a disposable lab.

## 2. Research question

Does cross-layer provenance correlation combined with deterministic security verification (`forge test` and `strace`) improve multi-stage attack detection and reduce false-positive SOC decisions compared with isolated detectors and text-only multi-agent triage?

## 3. In-scope scenarios

- Pull-request and commit metadata ingestion.
- npm/PyPI package and Solidity source analysis.
- Code-graph extraction and suspicious-slice scoring.
- Payload-free DoH/QUIC flow feature extraction and drift monitoring.
- Controlled package-hook and Solidity exploit verification.
- Cross-layer provenance correlation.
- Evidence-grounded Investigator / Challenger / Judge workflow.
- SARIF findings, human-review disposition, and reproducible evaluation.

## 4. Out of scope

- Production deployment to protect real CI/CD pipelines.
- Unrestricted execution of arbitrary malware.
- Real credential collection or exfiltration.
- Autonomous destructive containment of real systems.
- Claims of universal detection or production-grade throughput.
- Training a 7B model on the local laptop.

## 5. Functional requirements

| ID | Requirement | Acceptance evidence |
|---|---|---|
| FR-01 | Ingest a PR/commit event and assign stable scenario and correlation identifiers. | Validated event fixture and idempotency test. |
| FR-02 | Parse supported JavaScript/Python/Solidity inputs and produce typed graph/slice records. | Parser fixtures with expected node/edge counts. |
| FR-03 | Extract payload-free packet/flow features while keeping transport and application protocol separate. | Feature schema tests and labelled PCAP fixture. |
| FR-04 | Emit code and flow alerts using the versioned shared event envelope. | Schema validation and compatibility tests. |
| FR-05 | Correlate PR → code/package/contract → build container → network flow. | Deterministic graph-query integration test. |
| FR-06 | Execute package and Solidity verification only in hardened disposable sandboxes. | Security tests and sandbox audit evidence. |
| FR-07 | Represent PASS_EXPLOIT, NO_EXPLOIT, HARNESS_ERROR, TIMEOUT, and INCONCLUSIVE distinctly. | Verdict mapping and negative-path tests. |
| FR-08 | Run Investigator, isolated Challenger, and Judge with evidence references and tool outcomes. | End-to-end scenario test; no unsupported disposition. |
| FR-09 | Produce SARIF 2.1.0 and machine-readable incident records. | SARIF schema validation. |
| FR-10 | Run three preregistered ablation families on fixed splits. | Result registry containing raw predictions and metrics. |

## 6. Non-functional requirements

- **NFR-01 Reproducibility:** each run records commit SHA, config hash, random seed, dataset version/hash, environment, and timestamp.
- **NFR-02 Traceability:** every alert and decision has stable IDs and evidence references.
- **NFR-03 Security:** no Docker socket mounted into an untrusted workload; no secrets in fixtures; least privilege and resource limits.
- **NFR-04 Resource awareness:** CPU/mock profile must run schema, API, and orchestration tests without GPU.
- **NFR-05 Portability:** no hard-coded Linux interface name such as docker0 as the only capture path.
- **NFR-06 Fault semantics:** timeouts and harness failures must never be interpreted as benign or exploitable.
- **NFR-07 Data governance:** dataset provenance, license, hashes, label semantics, and split strategy are documented.

## 7. Success criteria

The project is considered functionally complete only when all M1–M6 acceptance gates in the roadmap have corresponding automated test output and reviewable artifacts. Research claims require measured results; targets in the original charter (for example PR-AUC, F1 retention, or latency) are goals, not results.

## 8. Constraints and assumptions

- Current laptop: Windows 11, 16 GB RAM, Intel i5-1135G7, likely integrated Iris Xe, 1.96 GB free storage, no Docker Desktop.
- Local CUDA training is not assumed.
- Docker-based integration tests are blocked until storage is increased and Docker/WSL prerequisites are verified.
- The system must support CPU/mock development and optional cloud GPU experiments.
- The current repo is private and initially empty; Phase 0 documentation establishes the first commit.

## 9. Open decisions

- Exact available disk capacity and target drive for Docker/WSL data.
- Confirmed GPU model from Windows Device Manager / Task Manager.
- Whether cloud GPU is available and which provider/account limits apply.
- Exact dataset versions, licenses, and checksums at acquisition time.
- Whether the first runnable demo uses NetworkX + SQLite before Neo4j.
