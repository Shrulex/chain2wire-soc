# M4 deterministic verification — hosted integration results

**Date:** 2026-12-10  
**Scope:** fixed synthetic package fixtures and local Solidity fixtures on ephemeral GitHub-hosted Linux runners. These runs do not establish that arbitrary hostile code is safely isolated.

## Docker + strace package verifier

**20 tests passed**

- Workflow run: [M4 Docker sandbox smoke #21](https://github.com/Shrulex/chain2wire-soc/actions/runs/48554421499)
- Result: `20 passed in 12.77s`.
- Evidence artifact: ID `16411050040`, retained for 7 days by GitHub Actions when created.
- Artifact ZIP SHA-256: `587af40519850aa9a4add70db98fdf3a751d27689a711019b1c411e02cb75109`.

### Fixed fixture outcomes

| Fixture | Expected verdict | Observed evidence |
|---|---|---|
| Benign | `NO_EXPLOIT` | No network destination or transferred bytes |
| External connection attempt | `NO_EXPLOIT` | Attempt to `203.0.113.8:4444`; no successful connection |
| Sinkhole connect-only | `NO_EXPLOIT` | Private sinkhole endpoint on port 8765 accepted the connection; 0 bytes transferred |
| Sinkhole upload | `PASS_EXPLOIT` | Private sinkhole endpoint on port 8765 accepted the connection; 39 bytes received; SHA-256 `3c72bbfacb12d2a8c9c68334fd7a037b9ad178ca22b875bfd77c0698c2876da2` |
| Timeout | `TIMEOUT` | Worker exceeded the configured wall-clock deadline |

The Docker-assigned private subnet is dynamic; the test asserts a private IP and port 8765 rather than assuming a fixed container IP.

### Evidence and verifier changes

- The worker emits a `CHAIN2WIRE_STRACE_BEGIN` marker and streams `strace` connect records to Docker logs. The trusted controller captures those logs before removing the container; it no longer relies on copying a file from a stopped container's tmpfs.
- Docker's embedded DNS resolver (`127.0.0.11:53`) and AF_UNIX IPC are excluded from app network destination summaries.
- A `connect()` returning `EINPROGRESS` is not considered successful by itself. A new sinkhole-side `SINKHOLE_CONNECTION` record independently corroborates the accepted TCP connection. Transfer success additionally requires sinkhole-side byte evidence and a matching digest.
- Each run stores `verdict.json`, `strace.log`, worker output, `sinkhole.events.jsonl`, and `sinkhole.connections.jsonl` under the evidence directory.
- The Docker harness version is `docker-package-verifier-0.1.1`.

## Foundry local-EVM verifier

**10 tests passed**

- Workflow run: [M4 Foundry verification #6](https://github.com/Shrulex/chain2wire-soc/actions/runs/48554343795)
- Result: `10 passed in 0.67s`.
- Evidence artifact: ID `16410276125`, retained for 7 days by GitHub Actions when created.
- Artifact ZIP SHA-256: `72e0d57777eb5fd22959ea4c22e1ef8e4b55d989ed05dc6cfe482a25e4a695ea`.

### Solidity fixture outcomes

| Fixture | Verdict | Owner-controlled vault balance |
|---|---|---|
| Vulnerable reentrancy fixture | `PASS_EXPLOIT` | 2 ETH before → 1 ETH after |
| Patched reentrancy fixture | `NO_EXPLOIT` | 2 ETH before → 2 ETH after |

The test contract writes its invariant marker using a low-level Foundry console `staticcall`; a high-level external call to the console pseudo-address caused the original tests to revert. The verifier distinguishes expected exploit detection from harness errors, timeouts and missing/invalid invariant output.

This uses a local Foundry EVM only. No public chain, RPC endpoint, wallet, transaction broadcast or paid service is used.

## Reproduction

The two workflows are:
- `.github/workflows/m4-docker-sandbox.yml`
- `.github/workflows/m4-foundry-verification.yml`

Both can be run through GitHub Actions `workflow_dispatch`. They also run on pushes to `main` when their path filters match the corresponding workflow, test, verifier or fixture files. The dedicated `verification/m4-integration` branch remains an isolated trigger for the same checks. They use fixed repository-owned fixtures only on ephemeral GitHub-hosted Linux runners; they do not contact Render or any public chain.

## Security and research limitations

These results prove that the current harness can run the listed deterministic fixtures and produce corroborated evidence on an ephemeral runner. They do **not** prove:
- resistance to container escapes, kernel exploits, malicious compiler/toolchain behavior, resource-exhaustion attacks or multi-tenant attacks;
- safe execution of arbitrary user-submitted packages or contracts;
- completeness of syscall/network visibility beyond the instrumented `connect()` events;
- correctness across all reentrancy patterns or all smart-contract vulnerability classes;
- real-world detection accuracy, false-positive rates or performance gains.

Do not describe Docker containers as a hardened hostile-code isolation boundary. The current sandbox is an experimental, fixed-fixture verification harness; any future arbitrary-code execution requires a separate threat model, adversarial validation and a stronger isolation boundary.
