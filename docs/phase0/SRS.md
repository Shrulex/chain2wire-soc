# System Requirements Specification (SRS)

**Status:** Draft; Phase 0 baseline established, M1 in progress  
**Project:** Chain2Wire-SOC  
**Version:** 0.1.0

## 1. Purpose and scope

Chain2Wire-SOC is a research prototype for correlating software supply-chain and Solidity code findings with runtime encrypted network-flow evidence, then grounding SOC triage in deterministic verification. It is not a production malware-analysis service. Untrusted artifacts must not be executed outside a disposable, security-tested lab.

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
- Paid cloud infrastructure as a prerequisite.

## 5. Functional requirements

| ID | Requirement | Acceptance evidence |
|---|---|---|
| FR-01 | Ingest PR/commit events and assign stable scenario and correlation identifiers. | Signed webhook/API fixtures, validation, and idempotency test. |
| FR-02 | Parse supported JavaScript/Python/Solidity inputs and produce typed graph/slice records. | Parser fixtures with expected node/edge counts. |
| FR-03 | Extract payload-free packet/flow features with separate transport and application protocol fields. | Feature-schema tests and labelled PCAP fixture. |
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
- **NFR-04 Resource awareness:** CPU/mock tests and API flows must run without GPU or persistent infrastructure.
- **NFR-05 Portability:** no hard-coded Linux interface such as docker0 as the only capture path.
- **NFR-06 Fault semantics:** timeouts and harness failures must never be interpreted as benign or exploit-confirmed.
- **NFR-07 Data governance:** dataset provenance, license, hashes, label semantics, and split strategy are documented.
- **NFR-08 Zero-purchase operation:** core development and repeatable mock demo must not require paid software, hardware, hosted databases, VMs, or GPU time.

## 7. Success criteria

The project is functionally complete only when all M1–M6 acceptance gates have test output and reviewable artefacts. Research claims require measured results; charter targets are goals, not results. A passing mock path is not evidence that full infrastructure or a sandbox is operational.

## 8. Constraints and assumptions

- Current laptop: Windows 11, 16 GB RAM, Intel i5-1135G7, likely Intel Iris Xe integrated graphics, no Docker Desktop.
- **Latest researcher confirmation (2026-12-05):** 1.96 GB free storage. An earlier PowerShell reading documented approximately 11.83 GiB free on C:. These observations conflict; use 1.96 GB as the conservative working limit until the exact drive and current free-space reading are rechecked.
- The 14.97 GB hidden `Image` volume is a Windows Recovery partition, not usable project storage. `DELLSUPPORT` and `WINRETOOLS` are also excluded.
- Dedicated GPU VRAM is unconfirmed. Local CUDA training and a full Docker stack are not assumed.
- No paid compute or managed services may be required.
- Use short GitHub Actions CPU checks and free notebook sessions when available; neither is assumed to provide a permanent SOC host.
- Full-lab containers remain opt-in; do not run them on the current laptop.

## 9. Open decisions

- Exact dataset releases, licenses, and hashes at acquisition time.
- Availability and quotas of free notebook accelerators at experiment time.
- Whether any one-off container integration test can fit within included GitHub Actions usage without overage.
- Whether the first always-repeatable demo should remain SQLite-only or later add NetworkX as the in-memory graph adapter.
