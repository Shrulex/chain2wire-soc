# Threat Model

**Status:** Draft for Phase 0  
**Security posture:** Research lab only; hostile inputs are expected.

## 1. Assets

- Developer workstation and host filesystem.
- GitHub credentials, webhook secrets, and repository metadata.
- Dataset integrity and labels.
- Build/container artifacts and synthetic secrets.
- Sandbox host, worker images, and logs.
- Provenance graph and investigation ledger.
- Model weights, prompts, and decision records.

## 2. Adversaries and untrusted inputs

- Malicious or compromised npm/PyPI package hooks.
- Malicious pull requests and Solidity contracts.
- Crafted PCAPs, malformed telemetry, and spoofed correlation metadata.
- Prompt injection in README files, source comments, package metadata, HTTP headers, and log content.
- Poisoned or mislabeled datasets.
- Faulty model output, tool errors, and compromised dependencies.

## 3. Trust boundaries

1. GitHub / external dataset → ingestion.
2. Ingestion → parsers and ML services.
3. Orchestrator → LLM and tool adapters.
4. Sandbox API → disposable execution worker.
5. Worker → controlled sinkhole and host.
6. Evidence store → dashboard and exported SARIF.

All imported code, metadata, and telemetry are untrusted data, never instructions.

## 4. Mandatory sandbox controls

- No Docker socket exposed to the untrusted workload or general sandbox API.
- Prefer a separate rootless worker/VM boundary; disposable containers alone are not a complete hostile-code isolation boundary.
- Prebuilt, pinned images with instrumentation already installed.
- Non-root UID, dropped Linux capabilities, seccomp/AppArmor where available, read-only base filesystem, bounded writable scratch space, CPU/memory/PID limits, and strict wall-clock timeout.
- No host secrets, SSH agent, home directory, or repository write token mounted into workers.
- Default-deny network. Where network behavior must be observed, use a controlled sinkhole network with mock DNS/HTTP endpoints and no public egress.
- Capture attempted connection, successful connection, and transferred bytes as separate evidence states.
- Destroy workers and scratch data after each run; retain only approved evidence artifacts.

## 5. Solidity verification

- Use local Anvil fixtures, not production keys or live mainnet transactions.
- Pin compiler and Foundry versions.
- Require explicit invariant assertions and baseline state snapshots.
- A test harness error, timeout, compile failure, or inconclusive result cannot be mapped to NO_EXPLOIT.

## 6. Agent and prompt-injection controls

- Treat source text, README content, package metadata, and logs as quoted untrusted artifacts.
- Tool permissions are allowlisted and typed; agents cannot construct arbitrary shell commands or unrestricted URLs.
- Challenger context must not inherit Investigator confidence or hidden chain-of-thought; it receives evidence and a defined question.
- Judge decisions must cite evidence IDs and deterministic tool results.
- Require human review for uncertain, contradictory, or high-impact dispositions.
- Store prompts, model IDs, tool calls, and structured outputs for audit, subject to privacy and data minimization.

## 7. Abuse cases and mitigations

| Abuse case | Required mitigation |
|---|---|
| Package reads host secrets | No secrets mounted; isolated worker; synthetic decoy only. |
| Package attempts public C2 | Default-deny egress; controlled sinkhole; record attempt separately. |
| Malformed PCAP exhausts resources | File size limits, parser timeouts, process isolation. |
| Correlation ID spoofing | Signed/validated ingestion context; linkage provenance; uniqueness checks. |
| Prompt injection changes agent behavior | Untrusted-data delimiters, tool allowlists, schema validation, deterministic gate. |
| Sandbox timeout misread as clean | TIMEOUT/HARNESS_ERROR are distinct non-benign states. |
| Dataset contamination | Hashes, source provenance, grouped splits, audit trail. |

## 8. Residual risks

Container isolation shares the host kernel; for genuinely hostile binaries, use a disposable VM or remote isolated worker. ML detections remain probabilistic and can be evaded. Correlation can be wrong when IP/container mappings are stale. The system is a research prototype and must not autonomously contain production assets.


## 9. Implemented M4 fixture boundary

The current M4 worker accepts only a small enum of baked-in synthetic fixtures. It does not accept uploaded packages, user-provided shell commands, repository worktrees, host paths, or Docker control socket mounts. The host-side controller is outside the worker and runs only on a fresh hosted CI runner for the optional manual smoke workflow.

The worker uses a non-root UID, read-only root, bounded tmpfs, resource limits, dropped capabilities except SYS_PTRACE for its own child process, and a network selected by the fixed fixture. The sinkhole uses an internal-only Docker network, has no published host port, and logs only request path, byte count, and body digest.

**Residual boundary:** this is not a hardened VM or microVM. It is not approved for genuine malware, arbitrary third-party package archives, hostile tenant code, production assets, or secrets. Under the no-purchase constraint M4 deliberately verifies repository-owned synthetic behaviors only. A future arbitrary-sample sandbox would require a separate isolation and budget decision.
