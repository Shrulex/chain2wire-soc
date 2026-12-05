# Test and Verification Plan

**Status:** Phase 0 baseline established; M1 tests being added.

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
- Fixtures define positive and negative paths.
- CPU/mock path runs without Docker, CUDA, Neo4j, Redpanda, or a local LLM.

## 3. M1 unit and contract tests

- Validate all ingestion event types and reject unsupported schema versions.
- Reject timezone-naive timestamps, invalid IP addresses, invalid ports, malformed SHA values, and unknown event fields.
- Verify transport and application protocols are independent.
- Verify the Zeek adapter does not infer DoH/HTTP3 from port 443 and uses deterministic event IDs.
- Validate all Chain2Wire-Bench fixture events, scenario IDs, event ID uniqueness, and cross-layer provenance links.
- Verify an event and its outbox row are committed atomically.
- Verify identical event replays are idempotent and reused IDs with changed payloads conflict.
- Verify publisher failure leaves the event pending for retry.
- Verify GitHub webhook HMAC, delivery retry idempotency, unsupported actions, and secret-disabled behavior.

## 4. M1 API and routing checks

- `GET /healthz` reports the local event store state.
- `POST /api/v1/events` validates the discriminated event union.
- PR, build, and Zeek events route to `pr.events`, `build.events`, and `zeek.flows`.
- CPU/mock mode persists events even when no publisher is configured.
- Webhook route rejects an invalid HMAC before storing any event.
- All listener ports in Compose bind to loopback on the host.

## 5. Compose and lab checks

- Parse every opt-in Compose profile with `docker compose config --quiet`.
- Keep full-lab services opt-in; default Compose starts nothing.
- No Docker socket or host secret mount appears in services.
- Ingestion waits for Redpanda health and persists SQLite data to a named volume.
- Zeek offline mode requires a declared PCAP file and never assumes docker0.
- Container startup/health and Zeek execution remain separate gates; configuration validation is not live integration proof.

## 6. Sandbox test matrix (M4)

- Worker starts with expected UID/capabilities and no host mounts.
- No Docker socket is present in worker.
- Network-disabled scenario cannot reach public addresses.
- Sinkhole scenario captures DNS/HTTP attempts and transfer evidence separately.
- CPU, memory, PID, disk, and wall-clock limits are enforced.
- Worker cleanup occurs on success, failure, and timeout.
- A package that only calls connect() is not automatically labelled as successful exfiltration.
- Solidity PoC must prove a declared invariant violation; compile failure and timeout produce harness-specific verdicts.

## 7. CI gates

- Unit and contract tests on pull requests.
- Compose profile configuration validation without starting services.
- CPU/mock service tests must remain small and must not download datasets or model weights.
- Container-start integration and expensive ML tests are manual/opt-in only, and may run only where included no-cost compute is available with overage disabled.
- Add formatting, static typing, dependency, and secret-scanning gates as service code grows.

## 8. Exit criteria

A milestone is complete only when acceptance tests pass, output artefacts are committed or attached to the release, and the research log records limitations and failures. A green unit test suite does not imply live infrastructure, sandbox security, or research validity.


## 9. M4 fixed-fixture verification coverage

- A denied external connect() attempt under network=none is recorded as an attempt, not as a successful connection.
- A successful sinkhole connection with zero application bytes is not labelled exfiltration.
- A synthetic HTTP upload is a positive exploit fixture only when sinkhole logs independently report a non-zero body byte count.
- Worker read-only root, non-root UID, capability drop, bounded tmpfs, CPU/memory/PID/file limits, timeout, and cleanup arguments are inspected by CPU tests.
- Foundry vulnerable and patched fixtures emit owner-balance before/after markers. Process failures and timeouts map to HARNESS_ERROR and TIMEOUT respectively.
- Real Docker and Foundry runtime smoke tests are separate manual-only workflows to avoid unexpected private-repository Actions compute use.
- These checks cover repository-owned synthetic fixtures only; they do not authorize execution of arbitrary hostile binaries in a shared-kernel container.

## 10. M5 provenance and dialectical SOC tests

- Records from the same scenario without shared provenance must not create a correlation edge.
- Explicit PR/commit/build/container identifiers or exact shared evidence references must create an edge with the matched key recorded.
- Sandbox verdicts must attach only through their explicit event/alert identifiers.
- Identical record replays are idempotent; same record ID with changed content is a conflict.
- Missing, timed-out, harness-error, inconclusive, and contradictory verifier outcomes must not be silently dismissed.
- Automatic escalation requires an explicit code-to-flow edge and positive deterministic verification; a positive sandbox verdict alone is insufficient.
- Automatic dismissal requires all available verifier results to be NO_EXPLOIT and every present detector score below the conservative configured thresholds.
- SARIF output must retain code/flow/verification evidence, incident IDs, correlation edge IDs, and final disposition.
- Optional LangGraph output must match the deterministic fallback policy; the default CPU workflow does not install LangGraph or call a hosted LLM.

- A sandbox verdict elsewhere in the same scenario must not affect automatic escalation/dismissal unless its event_id or alert_id explicitly links to a code/flow alert on the cross-layer edge.

## 11. M6 dashboard and synthetic ablation tests

- Dashboard incident-list and incident-detail projections expose the saved decision, record type, safe bounded details, timestamps, evidence refs and provenance identifiers.
- The dashboard build must pass strict TypeScript checking and a Next.js production build on Node 22.
- Same-origin route handlers proxy list, detail, triage and SARIF requests; no client-side direct connection to SQLite is permitted.
- The API health indicator must reflect the actual dashboard-to-SOC API connection state.
- The ablation runner must be deterministic for a fixed fixture and seed, record the fixture SHA-256, and write JSON/Markdown artifacts.
- The synthetic provenance experiment must distinguish correct explicit identifier links from scenario-only false links.
- The triage experiment must measure false escalation, false dismissal, exact disposition accuracy, human-review rate and confusion matrix against fixture oracle labels.
- The gated-TTA mechanism test must require analyst-confirmed-benign feedback and reject untrusted attack samples.
- All M6 results must be labelled synthetic; no public-dataset, production detection or analyst-study claim is permitted from these fixtures.



## 12. M6 validation result

The M6 PR CI run #69 passed with 149 tests passed, 8 optional integration/model tests skipped, and zero failures. Both Compose configuration validation steps passed. The synthetic ablation runner completed and uploaded its result artifact. The Next.js production build passed compilation, TypeScript checking and static page generation. The synthetic metrics and interpretation limits are recorded in `docs/research/results/M6_SYNTHETIC_ABLATIONS_SEED42.md`.
