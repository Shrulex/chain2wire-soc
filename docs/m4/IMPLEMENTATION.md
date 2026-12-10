# M4 Implementation — Deterministic Package and Solidity Verification

**Status:** fixed-fixture Docker/strace and Foundry integration checks have passed on ephemeral GitHub-hosted Linux runners. The evidence validates only the repository-owned fixtures described below; it is not a certification of arbitrary hostile-code isolation.  
**Execution policy:** no purchases, no paid VM, no local Docker installation on the researcher's Windows laptop, and no real malware or production assets.

## 1. Scope

M4 provides two deterministic verification paths:

1. **Package-hook fixture runner:** executes a small, repository-owned Python fixture inside a prebuilt non-root container, captures connect() syscall outcomes with strace, and compares those outcomes with independent bytes received by a controlled internal sinkhole.
2. **Solidity invariant verifier:** runs repository-owned Foundry tests against vulnerable and patched vault fixtures in Foundry's local EVM, then reads explicit before/after owner-balance invariant output.

Both paths produce the shared SandboxVerdict model. A successful process exit alone is never interpreted as proof of exploitability.

## 2. Zero-purchase execution boundary

- Unit/contract tests run in the existing lightweight GitHub Actions workflow.
- Actual Docker and Foundry integration tests are in separate opt-in workflows. They run on pushes to the dedicated `verification/m4-integration` branch and can also be manually dispatched; they do not run on every `main` push and do not gate the Render deployment.
- The current hosted results are recorded in [M4 integration evidence](../sandbox/M4_INTEGRATION_RESULTS.md): Docker/strace completed 20 tests across five fixtures; Foundry completed 10 tests across the vulnerable and patched local-EVM fixtures.
- GitHub Actions has included usage limits on Free accounts. Keep these bounded runs within included quota; do not add billing, a payment method, or an upgrade.
- Run those manual workflows only while the account has enough included Actions compute/storage allowance. GitHub documents included monthly compute and storage limits for Free accounts and may bill overage where billing is enabled:
  - https://docs.github.com/en/actions/reference/limits
  - https://docs.github.com/en/billing/concepts/product-billing/github-actions
- No long-running VM, paid database, managed queue, hosted GPU, or paid web service is part of M4.
- Do not install Docker Desktop or Foundry on the current Windows laptop for this milestone. The integration workflows use ephemeral Ubuntu runners.

## 3. Package worker image and runtime boundary

The worker image is built from lab/sandbox/Dockerfile.worker. It includes Python and strace before execution; no package manager is invoked inside a network-disabled worker.

The worker process:
- runs as UID/GID 10001:10001, not root;
- sees a read-only root filesystem and a small bounded /tmp tmpfs;
- has CPU, memory, PID, file-size, file-descriptor, and wall-clock limits;
- drops all Linux capabilities and adds only SYS_PTRACE for tracing its own child process;
- uses no-new-privileges;
- receives no host directory, repository, credential, Docker socket, SSH agent, or environment secret;
- runs one fixed fixture selected from an enum, not arbitrary user commands or uploaded archives.

The host-side controller invokes the Docker CLI on the ephemeral runner. The Docker daemon socket is **not mounted into the worker or sinkhole**. Container cleanup runs in a finally path and attempts to remove the worker, sinkhole, and temporary network.

This is a constrained container test harness, not a VM boundary. Docker documents that container isolation depends on kernel and daemon security; the project threat model therefore prohibits real hostile samples in this environment.

References:
- https://docs.docker.com/engine/security/
- https://docs.docker.com/engine/containers/resource_constraints/
- https://docs.docker.com/engine/network/drivers/none/
- https://docs.docker.com/engine/network/drivers/

## 4. Package fixtures and verdict semantics

| Fixed fixture | Network | Expected evidence | Verdict |
|---|---|---|---|
| benign | none | No network call; worker exits normally | NO_EXPLOIT |
| external_connect_attempt | none | strace records a denied connect attempt to documentation-only IP space | NO_EXPLOIT |
| sinkhole_connect_only | internal-only network | Connect succeeds to the sinkhole, but no application bytes are sent | NO_EXPLOIT |
| sinkhole_upload | internal-only network | Sinkhole independently records a synthetic HTTP body byte count and SHA-256 | PASS_EXPLOIT |
| timeout | none | Host deadline reached; worker is killed and cleaned up | TIMEOUT |

Three different observations remain distinct:
1. **Attempted connection:** a connect() syscall appears in strace.
2. **Successful connection:** the syscall returns zero.
3. **Confirmed transfer:** the internal sinkhole records request-body bytes and a SHA-256 digest.

A successful connect() with zero received application bytes is not called exfiltration. The sinkhole is attached to a Docker --internal network, has no published host port, and records only the request path, byte count, and digest—not the body itself.

### Sinkhole evidence validation and verdict rules

The controller accepts a marked sinkhole transfer record only when it is valid JSON, names the exact `/upload` path, contains an integer byte count within the sinkhole's 0–4096 byte bound, and carries a 64-character lowercase SHA-256 digest. A malformed marked record makes the run `HARNESS_ERROR`; it is not silently discarded as a benign result.

The fixed `sinkhole_upload` fixture must produce at least one valid positive-byte record. Missing or zero-byte evidence is `HARNESS_ERROR`, not `NO_EXPLOIT`, because the expected positive control did not execute as specified. Conversely, if the `sinkhole_connect_only` fixture unexpectedly produces valid positive-byte evidence, the verifier reports `PASS_EXPLOIT` rather than treating the observed transfer as benign. The digest is validated for format and retained as evidence; the body itself is not stored by the sinkhole.

The current strace policy records the connect syscall only. It does not claim to observe every file or process syscall. No public C2, external service, or real credential is contacted.

## 5. Solidity fixture and invariant semantics

The Foundry project is under lab/solidity/sandbox-verifier:
- VulnerableVault deliberately updates its balance after an external call.
- PatchedVault clears the user's balance before the external call.
- ReentrantActor attempts one recursive withdrawal.
- The tests emit one machine-readable marker containing the vault balance before and after the attack.

The Python verifier invokes only fixed test names with forge test, in the project directory. It does not broadcast transactions, configure a remote RPC, or deploy to a public chain.

Classification:
- owner balance decreases: PASS_EXPLOIT, invariant passed=false;
- owner balance is preserved: NO_EXPLOIT, invariant passed=true;
- compilation/test process fails: HARNESS_ERROR;
- deadline exceeded: TIMEOUT;
- Forge exits successfully but the expected unique invariant marker is missing/ambiguous: INCONCLUSIVE.

The test harness intentionally reports measured state rather than hard-coding an expected result in a Solidity assertion. This allows the Python verifier to distinguish exploit reproduction from a clean patched result.

## 6. Commands

Build and execute the fixed package fixtures on a compatible ephemeral Linux runner:

    python -m services.sandbox.cli build-package-image
    python -m services.sandbox.cli run-package --fixture sinkhole_upload --event-id m4-package-event --scenario-id m4-package-scenario --alert-id m4-package-alert

Run the local-EVM fixtures after Foundry v1.10.1 is installed:

    python -m services.sandbox.cli run-foundry --scenario vulnerable_vault --event-id m4-vault-event --scenario-id m4-vault-scenario --alert-id m4-vault-alert
    python -m services.sandbox.cli run-foundry --scenario patched_vault --event-id m4-patched-event --scenario-id m4-patched-scenario --alert-id m4-patched-alert

Evidence summaries and raw strace/Forge output are written under artifacts/sandbox/, ignored by Git. The manual GitHub workflows upload short-retention synthetic evidence artifacts for review.

## 7. Tests and acceptance boundary

The always-on CPU suite tests:
- strace parsing for IPv4, IPv6, failed and successful connection results;
- distinction between connect success and transferred bytes;
- Docker command construction, resource limits, no host mounts/socket, internal-only sinkhole configuration, and cleanup intent using a fake Docker adapter;
- package verdict mapping for benign, denied connection, connect-only, confirmed upload, and timeout;
- Foundry marker parsing and all five typed verdict paths using a fake Forge runner.

The two opt-in integration workflows run the real Docker worker and the real Foundry local-EVM fixtures on fresh hosted runners. The latest recorded Docker run passed 20 tests and exercised all five fixed package fixtures; the latest Foundry run passed 10 tests and exercised both vulnerable and patched local-EVM fixtures. Detailed outcomes and artifact digests are in [M4 integration evidence](../sandbox/M4_INTEGRATION_RESULTS.md).

The fixed-fixture integration acceptance criterion has been met for the recorded Docker/strace and Foundry runs. This milestone is complete only within that narrow fixture scope. The results do not certify the container as safe for arbitrary hostile malware.

## 8. Known limitations and next work

- No VM-based isolation is available under the no-purchase constraint. Never run real malware or untrusted third-party package archives in this container harness.
- The worker uses a container-shared host kernel and a small SYS_PTRACE capability for its own child process.
- The current controller uses fixed baked-in fixtures; a general uploaded-package installer/runner is deliberately not exposed.
- strace currently traces connect() only; broader syscall evidence requires separate review and tests.
- The sinkhole records HTTP POST body size and digest. It does not emulate DNS/DoH or arbitrary protocol servers.
- The Foundry fixtures demonstrate one reentrancy invariant; they do not constitute a general smart-contract verifier.
- No real package, malicious contract dataset, live traffic, public endpoint, or production secret is used.
- A full secure sandbox for arbitrary hostile code would require an isolation boundary beyond a shared-kernel container. Under this project's no-purchase constraint, that capability is explicitly out of scope.