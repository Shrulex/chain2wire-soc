# Test and Verification Plan

**Status:** Draft for Phase 0.

## 1. Test pyramid

1. **Unit:** schema validation, protocol normalization, parser output, feature extraction, metrics, verdict mapping.
2. **Contract:** service request/response compatibility against shared Pydantic models and versioned JSON fixtures.
3. **Integration:** ingestion → event transport → detector → provenance graph → sandbox verdict → SOC decision.
4. **Security:** sandbox boundary, resource limits, network egress, path traversal, prompt injection, malformed input, and secret exposure.
5. **Research evaluation:** fixed splits, baselines, ablations, repeated seeds, and raw prediction retention.

## 2. Phase 0 gates

- SRS and architecture reviewed and internally consistent.
- Dataset protocol and threat model approved before downloading/executing untrusted artifacts.
- Event envelope and typed verdict semantics frozen before M1 parallel service development.
- Test fixtures define both positive and negative paths.
- CPU/mock test profile does not require Docker, CUDA, Neo4j, Redpanda, or a local LLM.

## 3. Mandatory schema tests

- Valid payloads parse and serialize deterministically.
- Missing required identifiers are rejected.
- Invalid score ranges and malformed timestamps are rejected.
- Unknown schema versions fail with a clear compatibility error.
- Event IDs are unique and idempotency behavior is tested.
- `HARNESS_ERROR`, `TIMEOUT`, and `INCONCLUSIVE` never collapse to `NO_EXPLOIT`.

## 4. Sandbox test matrix

- Worker starts with expected UID/capabilities and no host mounts.
- No Docker socket is present in worker.
- Network-disabled scenario cannot reach public addresses.
- Sinkhole scenario captures DNS/HTTP attempts and transfer evidence separately.
- CPU, memory, PID, disk, and wall-clock limits are enforced.
- Worker cleanup occurs on success, failure, and timeout.
- A package that only calls connect() is not automatically labelled as successful exfiltration.
- Solidity PoC must prove a declared invariant violation; compile failure and timeout produce harness-specific verdicts.

## 5. CI gates

- Format/lint and static type checks.
- Unit and contract tests on every pull request.
- Security checks for dependencies and secret scanning.
- CPU/mock integration test.
- Compose configuration validation when Compose files are introduced.
- Full lab and expensive ML tests run on explicitly labelled runners or scheduled workflows, not on every small documentation change.

## 6. Exit criteria

A milestone is complete only when its acceptance tests pass, output artifacts are committed or attached to the release, and the research log records limitations and failures. A green unit test suite does not imply sandbox security or research validity.
