# Chain2Wire-SOC Project Charter

**Revision:** 1.0  
**Date:** 13 December 2026  
**Authority:** user-approved zero-purchase execution  
**Repository:** `Shrulex/chain2wire-soc`  
**Baseline commit:** `64fb55baa1f933d681799072f58a5f68121e5fc1`  
**Research baseline:** `deep-research-report.md` (uploaded Library source, 13 December 2026)

## 1. Mission

Build and evaluate a reproducible, evidence-centred Security Operations research framework that correlates software-supply-chain and network/security telemetry through explicit provenance references and deterministic verification.

The project is not intended to reproduce a general-purpose commercial SIEM/XDR. Its research contribution is the end-to-end relationship between source/build/container/runtime evidence, cross-layer provenance correlation, and evidence-backed SOC triage.

**Primary research question:** Does cross-layer provenance correlation combined with deterministic security verification improve multi-stage attack detection and reduce false-positive SOC decisions compared with isolated detectors and text-only alert triage?

The null result is valid. GNN/anomaly scores and Investigator–Challenger–Judge reasoning are supporting signals and must not replace deterministic evidence or become uncalibrated probability claims.

## 2. Operating architecture

One repository and shared processing core support two deliberately isolated runtime modes. Mode-specific API shells, configuration, credentials, storage identities and deployment overlays are permitted; the normalization, provenance, evidence graph and deterministic triage engine must have the same versioned contracts and semantics.

### Interactive DEMO — `SOC_MODE=demo`

- Intended for examiner walkthroughs and controlled lab evaluation.
- Accepts only inert, generated scenarios and authorised test fixtures.
- Uses DEMO-only credentials, database/schema, object buckets/prefixes, Kafka topics/ACL principal and dashboard proxy.
- Exposes the interactive scenario runner, event timeline, provenance view and DEMO-only reset.
- Reset may destroy DEMO data only. Stale DEMO messages must be fenced by an epoch or equivalent generation identifier.
- SOAR is always dry-run. No payload, exploit, malware or untrusted code is executed by a demo scenario.
- The existing public Render demo remains read-only until a separately validated, zero-cost deployment change is approved.

### Operational LIVE — `SOC_MODE=live`

- Intended for a controlled, self-hosted integration lab and authorised telemetry only.
- Uses LIVE-only credentials, database/schema, object buckets/prefixes, Kafka topics/ACL principal, JWT issuer/audience and operator permissions.
- Has no demo simulator, demo reset route, demo operator credential or demo fixture seeding.
- Requires durable storage, bounded ingestion, event validation, tenant pinning, audit evidence and explicit operator authentication.
- SOAR remains disabled for execution; plans are dry-run unless a separately reviewed adapter and approval process are implemented and tested.
- A single-host Compose profile is a lab topology, not high availability or a managed multi-customer service.

### Mandatory isolation invariant

A DEMO process must not resolve or inherit LIVE credentials, storage endpoints, topics, database URLs or JWT authority. A LIVE process must not resolve DEMO credentials, demo routes, simulator controls, reset operations or fixture data. Generic shared secrets and silent cross-mode fallback are prohibited. Cross-mode access attempts must fail closed and be covered by negative integration tests.

## 3. Scope and deliverables

1. **Unified SOC core:** typed event contracts, format normalization, explicit provenance correlation, evidence graph, deterministic triage and auditable incident state.
2. **DEMO experience:** inert attack/telemetry scenarios, progress timeline, examiner-facing dashboard and safe reset.
3. **LIVE lab data plane:** authenticated ingestion, PostgreSQL persistence, S3-compatible content-addressed evidence, Kafka/Redpanda consumer groups, quarantine/DLQ, retry and recovery.
4. **Security controls:** mode-scoped identity, role authorization, TLS/mTLS configuration, secret rotation, rate and body limits, audit integrity, retention and backup/restore procedures.
5. **Research protocol:** dataset manifest, licence and label admission, reproducible splits, baselines, ablations, metrics, failure analysis and publication artefacts.
6. **Operator documentation:** setup, run, verify, reset, backup, restore, troubleshoot, limitations and incident handling.
7. **Deployment profiles:** zero-cost public read-only showcase where the free tier permits; local/self-hosted DEMO and LIVE Compose profiles for the full integration path.

## 4. Explicit non-goals and claim boundaries

- Do not claim parity with Wazuh, Elastic, Splunk, Sentinel, Graylog or commercial XDR platforms.
- Do not claim enterprise throughput, 24×7 availability, HA, compliance certification or production SLA without measured and independently reviewed evidence.
- Do not treat one-node Redpanda, local MinIO, a single-host PostgreSQL instance or Docker Compose as HA.
- Do not treat a Docker container sharing the host kernel or a static ZIP/TAR metadata inspector as a hardened hostile-code sandbox.
- Do not execute arbitrary malware, third-party package hooks or untrusted binaries under this charter.
- Do not treat synthetic fixtures, positive-only threat feeds, weak labels, SmartBugs unannotated syntax or drift-only data as balanced ground truth.
- Do not infer causality from timestamps, scenario membership, shared IPs, host coincidence or model confidence alone.
- Do not autonomously block, isolate, delete, quarantine or otherwise affect production assets.
- Do not claim real-world precision, recall, F1, FPR, AUROC or detection latency until an approved labelled corpus and held-out evaluation exist.

## 5. Non-negotiable resource and privacy constraints

- Zero purchases and zero paid usage. No payment methods, plan upgrades, paid runners, paid APIs, paid datasets, paid storage or paid hosting.
- Do not provision infrastructure that can incur charges. Do not enable billing or paid overage to bypass a failed or unavailable test.
- Treat GitHub Actions included minutes as a finite hard budget. Prefer targeted checks, path-scoped workflows and one run per tested head. Do not rerun successful or unexplained failed jobs.
- Free notebook/runner availability is opportunistic, not a service-level guarantee. If free compute is unavailable, record the blocked test; do not substitute an unsupported claim.
- Do not place secrets in source control, public build variables, browser bundles, logs or chat. Ask the user only when an external credential, device action or approval is genuinely necessary.
- Do not upload private/customer telemetry or personal data to the public Render demo. Process only data with documented authority and a reviewed retention basis.
- Do not download large datasets to the user's constrained laptop. Dataset acquisition requires prior licence, size, label and storage review.

## 6. Acceptance principles

A feature is complete only when:
1. its intended behaviour and trust boundary are documented;
2. positive, negative, malformed-input and failure-path tests exist;
3. the exact tested commit and test output are retained;
4. deployment configuration is validated separately from runtime operation;
5. security, data rights, privacy and recovery implications are reviewed;
6. known limitations are visible to operators and examiners.

A passing unit test does not prove container isolation, production security, HA, dataset validity or real-world detection performance.

## 7. Governance

All application changes use a reviewable branch and pull request. No branch with failed or unknown required checks is merged. Do not weaken or delete a test solely to obtain a green status. Production-facing changes require explicit mode-isolation review and a deployment acceptance gate. Research results are immutable records: corrections are added as new dated entries rather than rewriting failed or null results.
