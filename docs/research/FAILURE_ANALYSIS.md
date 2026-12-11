# Failure and Contradiction Register

Record issues as they are discovered. Include severity, impact, evidence, resolution, and regression test. Do not delete resolved entries; mark them resolved.

## FA-001 — Local storage insufficient for full stack

- **Date:** 2026-12-04
- **Severity:** High / execution blocker
- **Evidence:** Researcher reports 1.96 GB free storage.
- **Impact:** Docker Desktop, container images, datasets, and model checkpoints cannot safely be installed or downloaded to the current drive at this capacity.
- **Mitigation:** Phase 0 docs and CPU/mock development first; free or add storage before Docker and data acquisition. Keep large artifacts off Git.
- **Status:** Open.

## FA-002 — Original blueprint assumes incompatible hardware

- **Date:** 2026-12-04
- **Severity:** High
- **Evidence:** Roadmap resource table assumes 1–2 consumer GPUs with 12–24 GB VRAM; current reported system has likely integrated Iris Xe and 16 GB system RAM.
- **Impact:** Qwen2.5-Coder-7B QLoRA, full local model serving, and full GPU traffic training are not realistic local assumptions.
- **Mitigation:** CPU/mock profile; lightweight graph/traffic models; cloud GPU for experiments if available; record costs and versions.
- **Status:** Open.

## FA-003 — Docker socket mounted into sandbox service in starter blueprint

- **Date:** 2026-12-04
- **Severity:** Critical
- **Evidence:** Starter Compose maps `/var/run/docker.sock` into `sandbox-runner`.
- **Impact:** A compromised sandbox service can gain broad control over the Docker host.
- **Mitigation:** Remove socket mount from any untrusted execution boundary; use isolated rootless worker/VM or remote sandbox controller with narrow authenticated API.
- **Status:** Resolved for the fixed-fixture harness; arbitrary-code isolation remains unapproved.

## FA-004 — strace installed at runtime while network disabled

- **Date:** 2026-12-04
- **Severity:** High
- **Evidence:** Starter runner runs `apk add strace` in a `--network=none` container.
- **Impact:** Package installation cannot fetch dependencies when network is disabled; instrumentation may not be available.
- **Mitigation:** Build and pin worker image with strace preinstalled; test image hash and tool version.
- **Status:** Resolved for the tested pre-provisioned worker image.

## FA-005 — Connection attempt incorrectly equated with exfiltration

- **Date:** 2026-12-04
- **Severity:** High
- **Evidence:** Starter code treats any `connect()` call as exploitable.
- **Impact:** Overstates malicious behavior and produces false positives.
- **Mitigation:** Separate attempted connection, successful connection, and observed transfer to controlled sinkhole; use typed evidence.
- **Status:** Resolved for the fixed-fixture verifier; not a real-world exfiltration claim.

## FA-006 — Incomplete verification verdict semantics

- **Date:** 2026-12-04
- **Severity:** High
- **Evidence:** Starter schema uses a boolean `exploitable`; timeout and harness failures are not first-class.
- **Impact:** Tool failure can be misreported as benign or exploit-confirmed.
- **Mitigation:** Typed verdicts PASS_EXPLOIT, NO_EXPLOIT, HARNESS_ERROR, TIMEOUT, INCONCLUSIVE.
- **Status:** Resolved in the typed verification schema and fixed-fixture verifier.

## FA-007 — Heterogeneous graph claim exceeds starter implementation

- **Date:** 2026-12-04
- **Severity:** Medium
- **Evidence:** Starter GNN passes one feature matrix and edge_index into homogeneous RGCN/GAT modules; AST/CFG/DFG node and edge types are not represented as PyG HeteroData relations.
- **Impact:** Implementation would not substantiate the heterogeneous graph architecture described in the charter.
- **Mitigation:** Implement typed HeteroData with relation-specific message passing or revise the claim before evaluation.
- **Status:** Implementation correction made; public-data evaluation remains open.

## FA-008 — Drift detector import/API mismatch

- **Date:** 2026-12-04
- **Severity:** Medium
- **Evidence:** Starter imports `KSWin`; expected River detector name is `KSWIN` and API/version must be pinned and tested.
- **Impact:** Wire detector may fail at import/runtime.
- **Mitigation:** Pin River version and add import/API unit test.
- **Status:** Resolved at import/API level; real-data detector evaluation remains open.

## FA-009 — Ablation runner is a placeholder, not an experiment

- **Date:** 2026-12-04
- **Severity:** High
- **Evidence:** Starter runner writes an `ablations_ready` manifest without loading predictions or computing experiment outputs.
- **Impact:** False impression that paper ablations have been executed.
- **Mitigation:** Implement data-driven runner that validates input files, computes metrics, stores raw predictions/configuration, and fails if evidence is missing.
- **Status:** Resolved for synthetic M6 mechanism tests; public-data experiments remain open.

## FA-010 — Compose/Makefile destructive cleanup and host assumptions

- **Date:** 2026-12-04
- **Severity:** Medium
- **Evidence:** Starter `make down` runs `docker compose down -v`; Zeek command assumes Linux `docker0`; Ollama Compose reserves NVIDIA GPU.
- **Impact:** Accidental data loss, Windows portability issues, and startup failure on CPU-only hardware.
- **Mitigation:** Separate non-destructive stop from explicit volume deletion; configurable capture interface; CPU profile without GPU reservation.
- **Status:** Partially resolved; destructive cleanup is explicit, but host capture interface/permissions remain deployment-specific.

## 2026-12-09 — Public label admission failure: CGT eThor

- The CGT eThor/reentrancy/SWC-107 subset was initially identified as a candidate from its CSV counts.
- CGT's own paper reports 166 problematic/incorrect classifications in this eThor weakness category.
- The raw source labels are quarantined; do not use them as primary ground truth or train a model against them.
- See \`docs/research/CGT_EVALUATION_PROTOCOL.md\` and \`docs/research/DECISION_RECORDS/ADR-012-dataset-label-admission.md\`.
- This is a dataset-admission failure before training, not a model failure. No model results were generated.
