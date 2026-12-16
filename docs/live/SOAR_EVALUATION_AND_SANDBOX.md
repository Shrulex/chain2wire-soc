# LIVE SOAR, static artifact inspection and real-telemetry evaluation

This is a constrained Phase 2 implementation. It adds policy and measurement primitives; it does **not** switch on autonomous response or claim measured results from a real customer dataset.

## SOAR policy boundary

The policy engine is in `services/live/soar.py`, with default rules in `config/live-soar-playbooks.json`.

- Planning is explicitly tenant-pinned to LIVE. Plans are immutable snapshots held by the active engine, and callers cannot alter targets after approval.
- Each playbook has its own enable switch, minimum role, maximum target count and per-hour plan/execution limit.
- The policy engine's internal roles are `viewer`, `analyst`, `incident_commander` and `security_admin`. The current HTTP planning route accepts JWT roles `Analyst` and `Admin` only; `Admin` maps to the internal `security_admin` role. `Read-Only` and `Ingestor` tokens cannot create plans.
- All plans are `DRY_RUN`; their actions are marked `NOT_EXECUTED`.
- Containment and indicator-blocking playbooks ship disabled; the global enforcement switch ships false.
- A plan cannot be created without a durable audit sink and a PostgreSQL rolling-hour rate-limit consumer. `build_live_soar_engine(repository)` binds those to the LIVE repository.
- A high-impact action requires two distinct approval references. The caller must inject an `approval_verifier` backed by a real identity/approval authority. Merely supplying two strings is not enough.
- Enforcement also requires a reviewed action adapter. No production adapter or approval authority is registered by this repository. The engine therefore refuses enforcement by default even if someone changes a config flag.
- When an adapter is eventually introduced, the approved intent is appended to the audit hash chain before invoking the external action. Success or failure is then recorded. Only a result status and digest are stored, not the adapter's raw output.

A dry-run-only API is available at `POST /v1/soar/plans`. It accepts `playbook_id`, an existing `incident_id`, and explicit `targets`. This route requires `SOC_AUTH_MODE=jwt` and uses the same LIVE JWT validation as the rest of the API; there are no separate `LIVE_SOAR_ANALYST_TOKEN` or `LIVE_SOAR_COMMANDER_TOKEN` settings. Configure `SOC_JWT_SIGNING_KEYS` as a JSON `kid -> secret` mapping (each secret at least 32 bytes), plus `SOC_JWT_ISSUER` and `SOC_JWT_AUDIENCE`, as shown in `.env.live.example`. The Bearer token must have a recognised `kid` and HS256 signature, matching `iss`/`aud`, `tenant_id=LIVE`, a `role` of `Analyst` or `Admin`, non-empty `sub` and `jti`, numeric `iat`/`nbf`/`exp` claims, and a lifetime no longer than one hour. The current verifier uses configured shared HMAC keys; JWKS discovery, a production identity provider and key-rotation/revocation lifecycle still require separate integration testing. The route verifies the incident exists in the LIVE database, writes the plan to the hash-chained audit ledger and returns a DRY_RUN plan with `execution_performed=false`. It has no approval or execution HTTP route; `POST /v1/soar/execute` is not implemented. Leave JWT mode/keys/issuer/audience unconfigured and LIVE startup/planning fails closed.

No clickable SOAR execution control is provided in the LIVE dashboard. The policy engine remains a backend dry-run feature until a real RBAC identity provider, approval service, per-vendor adapter, rollback plan and operator test harness exist. A future adapter must be idempotent, scoped to one tenant, narrowly targeted and tested against a non-production lab.

## Bounded static artifact inspection

The static metadata scanner is in `lab/artifact-sandbox/scan_artifact.py`, invoked through `services/live/artifact_sandbox.py`. It accepts bytes on stdin only and limits input to 16 MiB. For ZIP and TAR it inspects path names, declared sizes, symlinks/special entries, entry counts and compression ratios. It never extracts an archive, invokes package managers, imports supplied code, launches subprocesses from an artifact, or executes a file. Unknown formats are marked `requires_review`, not clean.

Example local build (replace the base tag with a verified immutable digest before building):

```bash
docker build \
  --build-arg PYTHON_BASE_IMAGE='python:3.11-slim-bookworm@sha256:<verified-base-image-digest>' \
  -t chain2wire-static-scan:local \
  lab/artifact-sandbox

docker image inspect --format '{{.Id}}' chain2wire-static-scan:local
```

Pass the final local image ID in the `image` argument to `LiveArtifactScanner`, or use a registry reference in `name@sha256:<digest>` format. The runner uses `--network none`, read-only root filesystem, no Linux capabilities, non-root UID, CPU/memory/PID/file-size limits, no-exec tmpfs and a strict timeout. The artifact is delivered via stdin; the invocation contains no host bind mounts, Docker socket or arbitrary user command.

This is **static inspection only**. It is not a full malware scanner, it does not prove an artifact is benign, and its output must not be treated as a sandbox execution verdict. The current Docker implementation still shares the host kernel. It is not a safe boundary for running hostile binaries or customer-supplied package hooks.

### Production hostile-code isolation requirement

Before any untrusted code is executed, move the execution plane to isolated disposable microVMs (e.g. a reviewed Firecracker/Kata-class design) or an equivalently hardened, independently assessed runtime. Require default-deny egress enforced outside the guest, immutable base snapshots, per-job ephemeral disks, no host/control-plane mounts, hardware virtualisation boundaries, strict CPU/memory/process/deadline limits, signed image provenance, operator-controlled kill switches, adversarial escape testing and independent security review. Docker flags in this repository are defense in depth, not a substitute for those controls.

### YARA signature scanning — bounded starter bundle

The static scanner compiles the repository-owned `lab/artifact-sandbox/rules/chain2wire.yar` bundle with the pinned `yara-python==4.5.4` engine inside the digest-pinned scanner image. It scans opaque file bytes directly and regular ZIP/TAR members in memory. It never writes archive members to disk, extracts them, executes them or imports supplied content.

The initial bundle contains:
- A **test-only synthetic marker** used to prove that the engine, rule bundle, raw-byte path and ZIP-member path work end to end. It is not a malware indicator.
- A **low-confidence PowerShell encoding heuristic** that requires multiple co-occurring strings. It is context for analyst review, not a maliciousness verdict.

Resource controls cap input at 16 MiB, each scanned member at 4 MiB, total scanned bytes at 16 MiB, archive entries at 1,000, scanned files at 64, YARA's per-member timeout at one second, and the total content-scan budget at six seconds. The Docker wrapper additionally pins the image by digest or local image ID, passes bytes only on stdin, disables network access, uses a read-only root filesystem, drops capabilities and runs as UID 65532.

The scanner fails closed if YARA is missing, rules fail to compile, the scan times out, or content is skipped because a resource limit is reached. Its positive no-match status is `no_signature_match`, never `clean` or `benign`. Matched strings, offsets and raw file contents are not returned in the report.

The workflow `.github/workflows/live-yara-artifact-smoke.yml` builds the digest-pinned scanner image and verifies a synthetic marker in both a plain buffer and a ZIP member, plus the low-confidence heuristic. This is integration evidence for the scanner engine, not proof of malware-family coverage, an antivirus product, or hostile-code isolation. Additions to the production rule bundle require provenance, licence review, rule-quality assessment, false-positive measurement, and controlled regression fixtures.

## Real-telemetry evaluation gate

The evaluation CLI is `python -m eval.real_telemetry`. It reuses the group-disjoint training/validation/test benchmark and requires manifest schema 2.0.0:

1. The manifest must set `dataset_kind=real_telemetry`, `authorised_use=true`, `license_verified=true` and `labels_verified=true`.
2. The generic `license_review` must match the declared licence, record approval basis/reference, reviewer and timezone-aware review time, name HTTPS evidence plus its SHA-256, and explicitly permit `evaluation`.
3. The separate real-telemetry `authorisation_review` must name the basis, approval reference, reviewer and timezone-aware review timestamp.
4. `label_provenance` must identify the label source, annotation protocol, adjudication policy, review reference, two distinct independent reviewers, the named agreement metric, measured agreement and its predeclared threshold, explicit positive/negative definitions, unknown-label policy, review time, HTTPS evidence reference and evidence SHA-256.
5. The data file SHA-256 must match the reviewed manifest. The validator checks recorded structure and digest syntax; it does not fetch/hash the evidence artifacts, independently authenticate reviewers or decide legal rights.
6. Every prediction must have a timezone-aware timestamp and measured non-negative `inference_latency_ms`.
7. Train, validation and test timestamp windows must be strictly chronological and non-overlapping. Groups must remain disjoint; the threshold is selected only on validation, then held-out test precision, recall, false-positive rate and group-bootstrap confidence intervals are reported.
8. Latency coverage, mean and nearest-rank p50/p95/p99/max are reported for held-out test predictions.

Run only after the data owner and institutional/legal reviewer have authorised the exact purpose and retention:

```bash
python -m eval.real_telemetry \
  --manifest /secure/path/dataset-manifest.json \
  --dataset /secure/path/authorised-telemetry.jsonl \
  --predictions /secure/path/model-predictions.jsonl \
  --source-commit <40-character-git-sha> \
  --output artifacts/real-telemetry/benchmark.json
```

The gate validates the submitted manifest and files; it cannot independently certify that the licence grants the claimed rights, that the authorisation is genuine, or that labels are objectively correct. Those remain external review responsibilities. The current test fixtures are deliberately tiny software tests and are **not** a real-world benchmark corpus. No customer dataset or independently approved real labels were supplied, so this repository currently reports no real-production precision/recall/FPR/latency results.

## Still required for production

- External identity and approval authority; actual vendor-specific SOAR adapters; two-person approval evidence; signed/idempotent actions and tested rollback.
- Independent microVM sandbox design and escape tests before executing untrusted code.
- A genuinely authorised, licensed and independently labelled real telemetry corpus; time-ordered held-out test data; reviewed data retention policy and reproducible prediction export.
- Production managed database/broker/object-store services, secret rotation, monitoring, tested restore and failover. The free hosted DEMO is not the LIVE runtime.

See [LIVE operations](OPERATIONS.md) and the [production readiness gates](PRODUCTION_READINESS.md).
