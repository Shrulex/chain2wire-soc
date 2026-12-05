# Chain2Wire-SOC

**Cross-layer AI-assisted security operations for software supply-chain and DeFi threat detection.**

Chain2Wire-SOC investigates whether correlating pre-deployment code provenance with runtime encrypted-flow telemetry, then requiring deterministic verification before SOC disposition, can improve multi-stage attack detection and reduce false-positive triage.

## Research question

Does cross-layer provenance correlation combined with deterministic security verification (`forge test` and `strace`) improve multi-stage attack detection and reduce false-positive SOC decisions compared with isolated detectors and text-only multi-agent triage?

## Project status

- **Phase 0:** architecture baseline and CPU contract CI established.
- **M1 — Lab & Telemetry:** CPU/mock ingestion path merged; 39 tests and both Compose profile configurations passed. Live container integration remains unverified.
- **M2 — Code Graph & QLoRA:** CPU/parser foundation merged; model training and audited datasets remain pending.
- **M3 — Encrypted Flow & TTA:** CPU/parser/dataset/API/session-context graph foundation merged; real data, model training, and drift/TTA experiments remain pending.
- **M4 — Deterministic Verification:** fixed synthetic Docker/strace and Foundry verifier foundation implemented; real integration workflows are manual-only and have not been executed.
- **M5–M6:** provenance/Dialectical SOC, dashboard, and ablations remain pending.
- **Experimental results:** none. No detection-performance or end-to-end claims are made.

## Zero-purchase development strategy

The project must remain buildable without purchasing cloud compute or software:
- GitHub Actions runs short CPU tests and static Compose validation.
- SQLite and a durable outbox provide the default CPU/mock event path; Redpanda is an optional publisher.
- Colab/Kaggle free notebook sessions may be used for bounded model experiments when free resources are available. No continuous service is hosted there.
- The multi-container lab is opt-in. It is not started automatically in CI and must not be installed on the current laptop while storage is constrained.
- No paid VM, hosted database, managed queue, or paid GPU is a project dependency.

## Current development environment

Researcher-provided system: Windows 11, 16 GB RAM, Intel Core i5-1135G7, likely Intel Iris Xe integrated graphics, Docker Desktop not installed, and **1.96 GB free storage (latest researcher confirmation, 2026-12-05)**. An earlier PowerShell measurement recorded approximately 11.83 GiB free on C:. These figures conflict; use 1.96 GB as the conservative working limit until the exact drive and current free-space reading are rechecked. The GPU identification is still provisional; dedicated VRAM has not been established.

The separate 14.97 GB volume labelled `Image` is a hidden Windows Recovery partition. It is not project storage and must not be assigned, formatted, resized, or used. Do not modify `DELLSUPPORT` or `WINRETOOLS`.

Do not download datasets, container images, or large model weights to the laptop. Do not install Docker Desktop until adequate storage is available and the disk-space discrepancy is reconciled.

## CPU/mock quickstart

Requires Python 3.11 or later. These commands run without Docker, CUDA, Redpanda, Neo4j, or internet-facing services.

```powershell
py -3.11 -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev,service]"
python -m pytest -q
python -m lab.chain2wire_bench.validate
```

Run the local ingestion API on loopback only:

```powershell
uvicorn services.ingestion.main:app --host 127.0.0.1 --port 8001
```

The API exposes `/healthz`, `/api/v1/events`, `/api/v1/events/{event_id}`, and outbox status/flush endpoints. GitHub webhook intake at `/webhooks/github` is disabled until an `INGEST_WEBHOOK_SECRET` is configured; it verifies GitHub's HMAC-SHA256 signature and does not store the raw webhook body.

## M1 lab options

The Compose profiles are opt-in:
- `full-lab`: Redpanda, Neo4j, Anvil, and the ingestion API.
- `zeek-offline`: Zeek reads an explicitly supplied PCAP file; this is offline analysis, not live host capture.

To generate the tiny synthetic DNS PCAP, install the optional Scapy dependency with `python -m pip install -e ".[lab]"` and run `python -m lab.chain2wire_bench.generate_pcap`. The generated PCAP is ignored by Git. All example IPs are documentation ranges; no real traffic is sent.

The current laptop is not the target for the full container stack. The Compose files are configuration artefacts until a suitable no-cost execution slot is available. Do not run `make up` locally on this machine.

See [M1 implementation notes](docs/m1/IMPLEMENTATION.md) and [local/cloud execution strategy](docs/phase0/LOCAL_DEV_AND_CLOUD_EXECUTION.md).

## Documentation map

- `docs/phase0/SRS.md` — requirements and acceptance criteria.
- `docs/phase0/ARCHITECTURE_AND_API.md` — system components and event contracts.
- `docs/phase0/DATASET_PROTOCOL.md` — dataset governance and leakage prevention.
- `docs/phase0/THREAT_MODEL.md` — trust boundaries and sandbox requirements.
- `docs/phase0/TEST_PLAN.md` — testing strategy.
- `docs/phase0/RESEARCH_METHODOLOGY.md` — hypotheses, baselines, metrics, and ablations.
- `docs/phase0/DECISIONS.md` — architecture decision records.
- `docs/research/` — append-only research and experiment records.

## M2 code graph work

The optional Tree-sitter graph extractor supports JavaScript/TypeScript, Python, and Solidity. The graph IR has separate syntax, symbol, call, and hook node types; the optional PyG scorer uses relation-specific R-GCN and GATv2. The API exposes `/analyze/code`; `/score/code` remains unavailable until a trained model checkpoint exists. Static sink rules are candidates, not vulnerability labels.

Install only the lightweight parser/API extras for CPU work:

```powershell
python -m pip install -e ".[dev,graph,service]"
python -m pytest -q
uvicorn services.graph_ml.main:app --host 127.0.0.1 --port 8002
```

See [M2 implementation notes](docs/m2/IMPLEMENTATION.md). PyTorch/PyG and QLoRA dependencies are optional and must not be installed on the laptop; training is deferred until labeled data is approved and free GPU capacity is available.

## M3 encrypted-flow and TTA work

M3 adds metadata-only classic-PCAP extraction, deterministic packet windows, a causal TCN + session-context GraphSAGE detector, optional River KSWIN drift monitoring, and gated feature/TENT adaptation. Multi-window scoring builds one host graph across a shared session group; overlapping windows do not inflate unique-flow counts. UDP/443 is not automatically called QUIC; TCP/443 is not automatically called DoH. Both scoring endpoints fail closed until a trained checkpoint exists.

See [M3 implementation notes](docs/m3/IMPLEMENTATION.md) for extraction, dataset validation, API and training commands, limitations, and acceptance criteria. The CPU path requires no GPU, Docker, or paid service. PyTorch/PyG and River remain optional.

## Safety boundary

All attack fixtures are synthetic or explicitly authorized. M1 fixtures contain event metadata only; they do not execute package hooks, perform exploit attempts, or generate command-and-control traffic. Dynamic analysis is deferred until the dedicated sandbox controls and security tests exist.

## Development principles

1. Evidence before claims: every milestone requires tests and artifacts.
2. Reproducibility: record commit SHA, config, seed, dataset hashes, and environment.
3. Fail closed: unknown, timed-out, and harness-error states are not benign verdicts.
4. Data integrity: preserve source labels, licensing, and dataset provenance.
5. Resource awareness: CPU/mock mode is a first-class path, not a degraded fallback.


## M4 deterministic verification

M4 adds a fixed-fixture Docker worker with preinstalled strace, non-root execution, read-only root filesystem, bounded tmpfs/CPU/memory/PIDs/time, no host mounts or Docker socket, and a private internal-only HTTP sinkhole. The verifier distinguishes connection attempts, successful connections, and independently confirmed HTTP bytes. A successful connect() alone is not exfiltration.

The Foundry fixture pair demonstrates a reentrant withdrawal against a vulnerable vault and a patched checks-effects-interactions vault. The Python verifier reads the owner-balance invariant before/after and maps failures/timeouts to non-benign verdicts.

Read [M4 implementation notes](docs/m4/IMPLEMENTATION.md). The real Docker and Foundry workflows are manual-only to prevent unexpected Actions usage. No arbitrary malware or third-party package archive is executed; containers are not treated as a VM isolation boundary.

## M5 provenance and dialectical SOC

M5 adds an SQLite-backed CPU/mock incident store, explicit provenance correlation, deterministic Investigator → Challenger → Judge triage, and SARIF 2.1.0 export. It uses shared PR, commit, build, container, event, alert, and evidence identifiers. Scenario membership alone never creates a provenance edge.

The three triage roles are structured deterministic policy agents, not separate trained LLMs. Optional LangGraph executes the same node sequence without an external LLM API; the default CPU path runs without LangGraph or credentials. The policy escalates only when explicit code-to-flow provenance and a positive verifier result explicitly linked to that alert chain agree. Unlinked sandbox results remain audit evidence and force human review. Dismissal requires explicitly linked NO_EXPLOIT results and low detector scores; otherwise it requests human review. The confidence constants are uncalibrated policy values, not probabilities.

See [M5 implementation notes](docs/m5/IMPLEMENTATION.md). Neo4j, LLM providers, Shuffle, and public hosting remain optional and are not required for the CPU/mock path. No triage-accuracy or false-positive reduction result is claimed.

## M6 dashboard and synthetic ablations

M6 adds a local Next.js incident dashboard backed by the existing SQLite SOC API, plus a deterministic CPU-only synthetic ablation runner. The UI shows incident dispositions, cross-layer provenance, typed code/flow/sandbox evidence, the Investigator/Challenger/Judge reasoning, and SARIF export. The three M6 fixture experiments compare provenance matching, triage policies, and gated feature TTA. See [M6 implementation notes](docs/m6/IMPLEMENTATION.md).

The dashboard is a loopback-only research interface; it is not authenticated for public deployment. The synthetic ablation outputs are implementation-validation data, not real-world SOC benchmark results. No false-positive reduction or generalization claim is made.



### M6 synthetic validation snapshot

The initial CPU-only synthetic M6 run (16 versioned scenarios, seed 42) produced:
- E1 explicit provenance precision/recall/F1 1.000/1.000/1.000 versus scenario-only grouping 0.875/1.000/0.933.
- E2 disposition accuracy 0.500 for score-only, 0.625 for cross-layer without verifier, and 1.000 for the full deterministic triad on the fixture oracle labels.
- E3 controlled synthetic drift benign FPR 1.000 frozen versus 0.000 with gated TTA; attack recall remained 1.000 in both cases.

These are synthetic implementation/branch-coverage measurements only, not public-dataset or operational SOC performance. Exact fixture hash, confusion matrices, runner version and CI reference are in [the M6 result record](docs/research/results/M6_SYNTHETIC_ABLATIONS_SEED42.md).
