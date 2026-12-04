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

## ADR-0005 — Resource-aware CPU/mock first development

- **Date:** 2026-12-04
- **Status:** Accepted
- **Context:** The current laptop has 16 GB RAM, likely integrated GPU, and only 1.96 GB free disk.
- **Decision:** Develop contracts and deterministic mock flows locally; move large datasets, container images, and GPU training to adequately provisioned storage or cloud resources.
- **Consequences:** No large downloads or Docker installation until storage is expanded and verified.
