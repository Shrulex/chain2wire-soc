# Threat Model

**Status:** Draft v1.1; P0 control inventory reconciled 12 December 2026  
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


## 10. Implemented P0 operating controls (12 December 2026)

The following controls are now present in the repository and have test or CI evidence. Their scope is deliberately limited to the research/local-lab deployment model.

### Ingestion, transport and persistence

- The local Redpanda Kafka listeners use mutual TLS and distinct certificate principals for ingestion, relay, bootstrap/admin and runtime-test identities. Topic and consumer-group ACLs follow least privilege for the local Compose topology. Remote Kafka plaintext is rejected by the shared client helper.
- The relay validates topic payloads against typed shared records, persists to SOC before committing offsets, quarantines permanently invalid/poison messages only after successful quarantine publication, and retries transient SOC failures without advancing offsets. Delivery is at-least-once; idempotent SOC record insertion handles duplicate deliveries.
- The SOC and ingestion SQLite stores use explicit write transactions around idempotency check-and-insert. A bounded multi-connection test covers deterministic duplicate/conflict outcomes; this is not a distributed database guarantee.
- The full local lab can require SQLCipher for the SOC and ingestion databases with separate out-of-band keys. Migration and integrity-checked backup/restore tools exist. Backups are operator-triggered and are not automatically copied off-host.
- The live broker/runtime workflow uses ephemeral certificates and disposable volumes. The verified fault injection covers one SOC API stop/start with the single-node broker; it does not cover broker/quorum failure, multi-host failover, disk corruption, throughput saturation or an availability SLA.

### API access and abuse controls

- SOC write operations use `SOC_API_TOKEN`; data-returning SOC GET routes use `SOC_API_READ_TOKEN`, falling back to the write token when a separate read token is not configured. Ingestion event-detail and outbox-status reads require `INGEST_API_TOKEN`. Health endpoints remain public and return service status only.
- The hosted Render research demo is explicitly configured as read-only and can opt into public reads only with `SOC_PUBLIC_READ_ONLY=true`. That exception is intended only for the empty public demo; it must never contain private telemetry, customer evidence or secrets.
- Both FastAPI services apply a bounded in-process token bucket to mutation methods. Defaults are 120 requests per peer IP per minute, burst 30, maximum 4,096 client buckets and idle eviction. The implementation ignores caller-supplied forwarded-IP headers.
- These controls do not provide RBAC, per-user identity, multi-tenancy, token rotation, a managed secret store, WAF/DDoS defense or global distributed rate limits. Behind a reverse proxy, multiple clients may share the same direct peer address; remote deployments should use a trusted gateway and HTTPS.

### Residual security boundaries

- The local Redpanda PKI is self-signed and disposable; there is no enterprise CA, certificate revocation service or automatic rotation process. The Admin API is loopback-only and protected-mode constrained in the test lab; the local network namespace remains trusted.
- Render Free service storage remains ephemeral under `/tmp`. SQLCipher does not make that store durable; production evidence must not be directed there.
- The package worker remains a fixed-fixture, shared-kernel container, not a disposable VM/microVM. Do not run genuine malware, arbitrary third-party package archives, hostile tenant code or production secrets in it.
- API rate limiting and bearer tokens reduce straightforward exposure but do not constitute an audited production identity/access platform.

The relevant implementation and operational references are `docs/security/REDPANDA_MTLS_AND_ACLS.md`, `docs/operations/SQLITE_BACKUP_RESTORE.md`, `docs/operations/SQLITE_CONCURRENCY_AND_IDEMPOTENCY.md`, `docs/security/API_ACCESS_AND_RATE_LIMITS.md`, `docs/integration/INGESTION_TO_SOC_RELAY.md`, and `docs/research/ENGINEERING_EVIDENCE_LEDGER_2026-12-11.md`. The SOC and ingestion stores have separate encrypted manual backup/restore commands; no scheduled off-site copy or automated key custody is claimed.

## 11. Verifier-result ingestion trust boundary (12 December 2026)

A `SandboxVerdict` can directly influence Investigator–Challenger–Judge adjudication. It is therefore a higher-privilege input than ordinary telemetry. A general `SOC_API_TOKEN` holder must not be able to mint verifier results.

Implemented controls:
- Ordinary record ingestion requires `SOC_API_TOKEN` for non-loopback writes (or loopback-only development when unset).
- `record_type=sandbox_verdict` additionally requires `X-Chain2Wire-Verifier-Token` matching `SOC_VERIFIER_TOKEN`, using constant-time comparison.
- When the verifier token is absent, only loopback/local test clients may submit verifier results; remote peers fail closed with HTTP 503.
- The read-only public Render demo remains unable to accept writes.
- The ordinary SOC relay topic mapping intentionally excludes sandbox verdicts and does not carry the verifier credential.

Residual risks:
- A stolen or compromised verifier token can still submit forged verdicts. This change separates credentials but does not cryptographically attest the producer, runtime, binary, host or isolation boundary.
- A host-local attacker able to access a loopback-bound local API may use the local-development exception while `SOC_VERIFIER_TOKEN` is unset. Configure the dedicated token whenever local peers are not all trusted.
- A shared general SOC token remains a broad write credential for non-verifier record types; it is not user/tenant RBAC.
- No verdict received through this API should be described as signed or independently reproduced solely because the credential matched.
