# Phase 0 Exit Review — 2026-12-05

**Repository:** `Shrulex/chain2wire-soc`  
**Reviewed branch:** `main`  
**Reviewed HEAD:** `bcfe925423e62237cdcc7cb5a35e8e68a5606459`  
**Review status:** READY FOR FINAL ARCHITECTURE SIGN-OFF; not yet declared complete.

## 1. Repository and baseline verification

- Private repository access was verified through the connected GitHub account.
- The connected account reports admin, maintain, push, and pull permissions.
- The default branch is `main`.
- The repository contains the Phase 0 specifications, shared Pydantic contracts, tests, CPU/mock services, and opt-in Compose configuration.
- Main-branch GitHub Actions run [#55](https://github.com/Shrulex/chain2wire-soc/actions/runs/47479277932) completed successfully at the reviewed HEAD.
- The M4 pull-request validation recorded 116 passed and 7 skipped tests, with both Compose profile configurations validated. Skips are optional heavyweight/runtime and manual integration tests; they are not passing runtime evidence.
- No Docker containers were started by this review. No local tests were run on the researcher's laptop.

## 2. Phase 0 artefacts found

The following baseline documents exist:

- `docs/phase0/SRS.md`
- `docs/phase0/ARCHITECTURE_AND_API.md`
- `docs/phase0/DATASET_PROTOCOL.md`
- `docs/phase0/THREAT_MODEL.md`
- `docs/phase0/TEST_PLAN.md`
- `docs/phase0/RESEARCH_METHODOLOGY.md`
- `docs/phase0/DECISIONS.md`
- `docs/phase0/SUBMISSION_PLAN.md`
- `docs/phase0/LOCAL_DEV_AND_CLOUD_EXECUTION.md`

Research tracking exists under `docs/research/`, including the research log, experiment log, dataset manifest, and failure analysis.

## 3. Contract and architecture checks

- The shared `EventEnvelope` carries event, schema, scenario, timestamp, evidence, PR, commit, build, container, and alert identifiers.
- Verification verdicts are typed as `PASS_EXPLOIT`, `NO_EXPLOIT`, `HARNESS_ERROR`, `TIMEOUT`, and `INCONCLUSIVE`.
- Transport protocol and application protocol are separate fields; this prevents treating QUIC and DoH as mutually exclusive protocol labels.
- The architecture distinguishes Zeek connection metadata from packet-level features required by the encrypted-flow model.
- The threat model prohibits Docker socket exposure to untrusted workloads and explicitly states that shared-kernel containers are not a VM boundary.
- Dataset protocol documentation preserves original labels and requires group/session-aware splits to prevent overlapping-window leakage.

## 4. Resource and execution constraints

- Researcher reports Windows 11, 16 GB RAM, Intel Core i5-1135G7, likely Intel Iris Xe integrated graphics, Docker Desktop not installed, and 1.96 GB free storage.
- An earlier PowerShell observation recorded approximately 11.83 GiB free on C:. These storage readings conflict. Until the exact drive and current measurement are rechecked, 1.96 GB is the conservative planning limit.
- Docker Desktop installation, container-image pulls, dataset downloads, and model-weight downloads are deferred. The laptop must not be used for the full multi-container lab in its current storage state.
- Phase 0 documentation and CPU/mock contract work can proceed without Docker. The CPU/mock path remains the default local development target.
- Dedicated GPU VRAM has not been established; no GPU capability is assumed.

## 5. Open items before Phase 0 can be frozen

1. Reconcile the 1.96 GB versus 11.83 GiB free-space observations by measuring the intended project drive again.
2. Complete a final consistency pass across the SRS, architecture/API, dataset protocol, threat model, test plan, research methodology, and decision records.
3. Confirm the researcher accepts the frozen research question, system boundaries, three experiment families, and no-arbitrary-malware sandbox boundary.
4. Record final Phase 0 sign-off and the exact commit SHA in the research log.

## 6. Explicit non-claims

- A green CPU CI run does not prove live Redpanda, Neo4j, Anvil, Zeek, Docker, or Foundry integration.
- Optional tests skipped because heavyweight dependencies are absent are not validated.
- No approved real dataset, trained model, detection metric, drift/TTA gain, or end-to-end research result is claimed.
- M4 synthetic verification fixtures do not establish safe isolation for arbitrary malware.

## 7. Recommended next execution order

1. Finish the Phase 0 cross-document consistency review and sign-off.
2. Keep M1–M4 CPU/mock contracts as the stable baseline; investigate failures on later feature branches separately.
3. Continue M5 only after checking its current pull-request CI and preserving the main-branch baseline.
4. Defer Docker Desktop until storage is reconciled and sufficient free space is available; use hosted no-cost/manual workflows only when their usage is understood and no overage is possible.
