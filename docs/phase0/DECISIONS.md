# Architecture Decision Records

## ADR-0001 — Make cross-layer correlation and verification the central research contribution

- **Date:** 2026-12-04
- **Status:** Accepted
- **Context:** The project combines multiple complex components; claiming every module as a separate novel contribution would make the research question unfocused.
- **Decision:** The primary hypothesis is that cross-layer provenance correlation plus deterministic verification improves multi-stage detection and reduces false-positive SOC decisions. GNN, traffic TTA, and dialectical agents are supporting methods evaluated through ablations.
- **Consequences:** All architecture and evaluation work must support the central question; null results are valid.

## ADR-0002 — Separate transport and application protocol fields

- **Date:** 2026-12-04
- **Status:** Accepted
- **Context:** QUIC is a transport protocol; DoH is an application-level behavior and may use HTTP/2 or HTTP/3.
- **Decision:** Store `transport_protocol` and `application_protocol` separately.
- **Consequences:** Feature extraction, labels, and reports must not treat DoH and QUIC as mutually exclusive categories.

## ADR-0003 — Use explicit verification verdicts

- **Date:** 2026-12-04
- **Status:** Accepted
- **Context:** A boolean `exploitable` cannot represent tool failure, timeout, or uncertainty.
- **Decision:** Use PASS_EXPLOIT, NO_EXPLOIT, HARNESS_ERROR, TIMEOUT, and INCONCLUSIVE.
- **Consequences:** SOC logic must not map harness errors or timeouts to benign verdicts.

## ADR-0004 — Remove Docker socket from untrusted sandbox boundary

- **Date:** 2026-12-04
- **Status:** Accepted
- **Context:** The starter Compose mounts the Docker socket into sandbox-runner.
- **Decision:** No untrusted workload or sandbox execution service receives the host Docker socket. Use a separate rootless/VM/remote worker boundary with constrained control plane.
- **Consequences:** M4 design and tests must validate isolation and lifecycle.

## ADR-0005 — CPU/mock-first development

- **Date:** 2026-12-04
- **Status:** Accepted
- **Context:** The laptop has 16 GB RAM, integrated graphics, and limited free storage.
- **Decision:** Develop contracts and deterministic mock flows locally; avoid large downloads and local Docker until storage and resources are adequate.
- **Consequences:** CPU/mock mode is first class; model training is not assumed local.

## ADR-0006 — Zero-purchase execution plan

- **Date:** 2026-12-05
- **Status:** Accepted
- **Context:** The researcher requires the project to be completed without purchasing compute, storage, software, or managed services.
- **Decision:** The default path is Python + SQLite + deterministic fixtures + GitHub Actions CPU CI. Colab/Kaggle are optional, bounded notebook sessions only when free capacity is available. No always-on cloud host, paid database, paid queue, paid GPU, or paid web service is a project dependency.
- **Consequences:** A permanent full-lab service cannot be assumed. If a free ephemeral runner is unavailable, the CPU/mock route remains the repeatable end-to-end demo and any missing full-lab evidence is reported honestly.

## ADR-0007 — Persist first, publish through an outbox

- **Date:** 2026-12-05
- **Status:** Accepted
- **Context:** A direct broker publish can lose events if the broker is unavailable or publish errors occur after event receipt.
- **Decision:** SQLite event and outbox rows are inserted in one transaction. Redpanda publication is optional and retries pending outbox records. Stable event IDs provide idempotency at the ingestion boundary.
- **Consequences:** M1 can be tested without a broker; Redpanda remains an interchangeable event transport for full-lab use.
