# Chain2Wire-SOC Research Log

> Append entries chronologically. Do not rewrite earlier observations to make outcomes appear successful. Corrections should be new dated entries.

## 2026-12-04 — Project initialization and Phase 0

- **Project:** Chain2Wire-SOC.
- **Research question:** Does cross-layer provenance correlation combined with deterministic security verification (`forge test` + `strace`) improve multi-stage attack detection and reduce false-positive SOC decisions versus isolated detectors and text-only multi-agent triage?
- **Repository:** `Shrulex/chain2wire-soc`, private, default branch `main`; repository access verified. Initial repository size was reported as zero and root contents returned “repository is empty”.
- **Environment supplied by researcher:** Windows 11; 16 GB RAM; Intel Core i5-1135G7; likely Intel Iris Xe integrated graphics; 1.96 GB free storage as initially reported; Docker Desktop not installed.
- **Constraint:** local Docker and dataset/model acquisition are blocked by low free storage. Local CUDA training is not assumed. Use CPU/mock development and optional remote GPU only after recording the runtime.
- **Source documents consulted:** Chain2Wire-SOC Project Charter, GitHub Roadmap v2.0, and Implementation Blueprint in the user's Library.
- **Critical protocol decisions:** cross-layer correlation is the central contribution; GNN, TTA, and agents are supporting components. Dataset provenance and leakage prevention are mandatory. DoH and QUIC are separate application/transport dimensions. Zeek conn.log alone does not provide required packet sequences. Sandbox failures/timeouts are not benign verdicts. No Docker socket mount into the sandbox.
- **Experiments:** none run. No model performance or end-to-end functionality is claimed.

## 2026-12-05 — Environment correction and Phase 0 CI validation

- **Storage correction:** the initial 1.96 GB free-space figure was superseded by the researcher's PowerShell output. C: had 12,699,545,600 bytes free (approximately 11.83 GiB). The 14.97 GB volume labelled `Image` was identified as hidden GPT partition type `Recovery`; it is not project storage and must not be modified or repurposed. Dell support and Windows recovery partitions are also excluded.
- **Existing main-branch CI:** run `47283264797` at commit `33b12261ec41d3bbedaa106e4377db1567f627a7` completed successfully. Python 3.11 installed the package and development dependencies; all 9 then-existing schema tests passed in 0.12 seconds.
- **Compose defect identified:** the Neo4j health check mixed `NEO4J_AUTH` with a separate/unset `NEO4J_PASSWORD` and used incorrect dollar escaping.
- **PR #1:** fixed Neo4j credentials, added Compose configuration tests, expanded CI and recorded the zero-cost execution strategy. PR merged as `cd7c6dd3d2ec60286c537b4b2c09370496913d9b`.
- **PR #1 CI:** run `47472153345` passed 12 tests in 0.18 seconds and passed `docker compose config --quiet` without starting containers.
- **Limitations:** no Docker containers were started; live Redpanda/Neo4j health, Zeek capture, Anvil/Foundry, strace instrumentation, worker isolation, and end-to-end flow remain untested. No model training or performance experiment has run.

## 2026-12-05 — M1 implementation work (branch: feat/m1-lab-telemetry)

- **Execution decision:** no purchases or paid cloud dependencies. Use short CI, SQLite CPU/mock event flows, and optional free notebook sessions. Do not use the hidden Recovery partition or run the full Docker stack on the current laptop.
- **Shared ingestion contracts added:** PullRequestEvent, BuildScenarioEvent, and ZeekConnectionEvent in schema version 0.1.0. IngestionEvent is a discriminated union. Unsupported schema versions are rejected.
- **Ingestion service added:** FastAPI routes for health, typed event intake, event retrieval, and outbox status/flush. SQLite persists each event and its outbox row atomically. A Kafka-compatible publisher is optional; missing broker leaves events in the durable outbox.
- **GitHub webhook support added:** HMAC-SHA256 signature validation, delivery-key-based event IDs, supported PR action mapping, 1 MiB body limit, unsupported event/action ignoring, and no raw webhook body persistence. The route is disabled until a webhook secret is explicitly configured. No GitHub webhook has been registered and no token has been created or shared.
- **Zeek ingestion adapter added:** converts JSON conn.log records to typed connection events, maps transport and application protocol separately, and deliberately does not infer DoH/HTTP3 from port 443. Packet-size/IAT sequence extraction remains a separate M3 concern.
- **Chain2Wire-Bench metadata fixtures added:** six synthetic scenario definitions (benign, code-only, network-only, cross-layer, harness-error metadata, and timeout metadata). These fixtures do not execute package hooks, exploit contracts, or generate malicious traffic.
- **Optional lab scaffolding added:** pinned optional images for Redpanda, Neo4j, Anvil, and Zeek offline PCAP analysis; ingestion API Dockerfile runs as non-root. Compose profiles are opt-in and host ports bind to loopback. Zeek profile performs offline PCAP analysis only.
- **Safety:** no Docker socket is mounted. `make down` preserves volumes; `make clean-volumes` is the separate destructive target.
- **Validation status at log time:** M1 branch tests and Compose profiles have not yet run in GitHub Actions. These commits are implementation work, not a passing integration result. No containers have been started and no full M1 acceptance claim is made.


## 2026-12-05 — M1 CI validation and idempotency correction

- **First M1 PR CI attempt:** run `47473499903` at commit `d326152f002311e609ecab2dfeeb569811c95412` failed with 32 passed and 2 failed. Both failures exposed the same defect: API requests that omitted `timestamp` received a new server-generated timestamp on retry, causing identical event IDs to be treated as conflicting payloads.
- **Correction:** canonical identity hashing now excludes `timestamp` only when it was not supplied by the caller. The first accepted timestamp remains stored. An explicitly supplied timestamp remains part of identity; a different timestamp under the same event ID still conflicts. Regression coverage includes both default and explicit timestamp cases.
- **Intermediate validation:** run `47473581335` at commit `30e559bedc0584d244fb0a5171931b1cb0b01420` passed 35 tests and both Compose profile configuration checks.
- **Latest M1 validation:** run `47473677791` at commit `b6726616a7b8a5511cf17dd5de419d695f1ba434` completed successfully. All 38 tests passed in 0.49 seconds. The `full-lab` and `zeek-offline` Compose profiles both passed `docker compose config --quiet`.
- **Additional coverage:** PR/build/Zeek topic routing, publisher-outage outbox retention, GitHub webhook signature validation, webhook delivery retry, and explicit timestamp conflict semantics.
- **Warnings:** the successful test job reported two upstream dependency deprecation warnings (OpenTelemetry logging API and Starlette's httpx TestClient integration). They did not fail tests; dependency pinning/replacement will be reviewed before these dependencies become a long-term API test stack.
- **Validation boundary:** Compose configuration was parsed only. No images were pulled and no containers were started. Live Redpanda/Neo4j/Anvil health, Zeek PCAP processing, and broker delivery remain unverified. No datasets, models, or paid resources were acquired.


## 2026-12-05 — M1 webhook resource-limit hardening and final PR validation

- **Webhook hardening:** the 1 MiB request-body limit is now enforced while streaming the request, before the complete payload is buffered or parsed. An oversized-body regression test was added.
- **Latest validation:** GitHub Actions run `47473808625` on commit `1a48ef19c29fa61f8b88e664445cdbda883de135` completed successfully. All 39 tests passed in 0.68 seconds. Both `docker compose --profile full-lab config --quiet` and `docker compose --profile zeek-offline config --quiet` passed.
- **What this proves:** schema, API/mock, SQLite outbox, retry/idempotency, signed webhook, benchmark metadata, Zeek parsing, and Compose configuration tests pass on the hosted runner.
- **What it does not prove:** no Docker image pull or container startup occurred. Redpanda/Neo4j/Anvil health, Zeek execution against a PCAP, live network capture, and broker-to-ingestion end-to-end delivery remain untested.


## 2026-12-05 — M2 code-graph and QLoRA implementation work

- **Branch:** `feat/m2-graph-ml`, created from merged M1 main commit `c5708620d8538f1dbb2dc187d798420fb5fb06e3`.
- **Tree-sitter extraction:** added a parser-based graph extractor for JavaScript/JSX, TypeScript/TSX, Python, and Solidity. The framework-neutral graph IR stores syntax, symbol, call, and hook node types with stable file/source-scoped identifiers.
- **Graph semantics:** Tree-sitter AST parent/child edges are parser-derived. `cfg_next` currently represents sequential sibling statements inside blocks only; it does not reconstruct branch joins, loops, exception edges, or interprocedural control flow. `data_dep` is a last-definition-per-name within-file approximation and does not resolve lexical scopes, aliases, or interprocedural flow. These limitations are exposed in graph warnings and documentation.
- **Install-hook metadata:** added non-executing npm lifecycle script extraction and Python `setup.py` lexical indicators. No package or setup script is imported or executed.
- **Slither bridge:** added an optional Python-API adapter that transforms normalized Slither IR read/write operands into explicit SSA graph relations. The bridge has unit coverage for the normalized record format; no actual Slither/solc run has been performed.
- **Heterogeneous GNN:** added a PyG HeteroData adapter with distinct syntax/symbol/call/hook stores and typed relations; the model applies R-GCN relation IDs followed by separate GATv2 attention modules per edge type. PyG is an optional dependency and the forward-pass test is skipped unless the optional stack exists.
- **Slices and API:** added k-hop source-slice extraction, conservative static sink candidate rules, `POST /analyze/code`, and a fail-closed `POST /score/code` that requires a trained checkpoint. Rule candidates are not promoted into numeric GNN scores.
- **Training scaffolding:** added group-disjoint graph-label JSONL validation, class-weighted BCE GNN training with validation average precision and a held-out test evaluation, structured QLoRA audit-output validation, and an optional 4-bit QLoRA training/inference path for Qwen2.5-Coder-7B-Instruct.
- **Dataset status:** no SmartBugs/npm/PyPI/Solidity corpus has been acquired, hashed, licensed, labeled, or approved for M2 training. No model weights were downloaded. No GNN or QLoRA training run has been performed; all charter accuracy/token/VRAM numbers remain targets, not results.
- **Resource policy:** CPU graph extraction and parser tests use the free path. PyTorch/PyG and 7B QLoRA dependencies remain optional and must not be installed on the constrained laptop. Any future training must use an available free notebook session and record runtime quotas, interruptions, commit SHA, dataset hash, split identity, seeds, and artifact hashes.
- **Validation:** the M2 branch CI run is pending at the time of this entry. No M2 acceptance claim is made until tests pass. No paid compute, Docker image pulls, or live services were used.


## 2026-12-05 — M2 CPU validation and attention-slice correction

- **Initial CPU/parser validation:** run `47474856957` at commit `3c6667ba598398b76299ccf7d1bd3466e1c1c86a` passed 61 tests and skipped the optional PyG forward test because PyTorch was not installed.
- **Attention-slice integration defect:** the first attention integration imported the relation-key helper from the PyG model module at CPU API import time. This pulled in PyTorch even when no model checkpoint was configured. CI run `47474966714` caught the error during test collection. The helper was moved into the dependency-light attention module so the CPU API has no top-level PyTorch/PyG import.
- **Corrected latest validation:** run `47474986996` at commit `f142f1c8ecd0768ec59e89b8780a678736ae5f6a` completed successfully. It reports 63 passed, 1 skipped, and 2 warnings in 1.97 seconds. The skipped test is the optional R-GCN/GATv2 forward test because Torch is intentionally absent from CI. Both full-lab and Zeek-offline Compose profile configuration checks passed.
- **Attention-guided slices:** the scorer's relation-specific GATv2 weights are now mapped back to graph node IDs and used to rank each k-hop expansion; the generic k-hop utility remains a fallback when no attention relation is returned.
- **Warnings:** FastAPI telemetry imports the deprecated OpenTelemetry logging API; Starlette warns that the current `httpx` TestClient integration is deprecated. They do not fail tests. Dependency cleanup remains pending.
- **Remaining M2 validation:** optional PyG model forward/backprop, real Slither/solc run, approved labeled dataset, trained GNN checkpoint, held-out PR-AUC, QLoRA adapter, JSON output quality, token reduction, and VRAM usage have not been measured. No M2 model result is claimed.


## 2026-12-05 — M2 scoring-label alignment and latest CI

- **Scoring alignment review:** the GNN training dataset labels syntax-node IDs. Code review found the initial API draft attempted to read logits from the call-node head, which was not trained by the syntax labels. This could have returned an untrained score. The classifier is now a syntax-node sink head only.
- **Correction:** the /score/code route maps each heuristic call-site candidate through the graph's contains_call edge to its enclosing syntax node, then reads the trained syntax probability. A new scoring helper validates probability bounds and explicit mapping. The PyG model test asserts that no call-node logits are emitted.
- **Earlier check:** run 47475108175 on commit 393510abcb24747c7c427d3f61fecfe2e70f9009 failed because the new syntax-scoring code was not yet in sync with the PyG test/model interface. The subsequent syntax-head and mapping change resolved this.
- **Latest CI:** run 47475127948 on commit 4b935e71b4e9adc3e1e041354387e5d7247fa701 completed successfully. It reports 65 passed, 1 skipped, and 2 dependency deprecation warnings in 2.05 seconds. Both full-lab and Zeek-offline Compose profile configuration checks passed.
- **Skipped test:** the optional PyG forward test remains skipped because CI intentionally does not install PyTorch/PyG. No claim of successful model forward/backprop is made.
- **Remaining M2 evidence:** no approved graph-label dataset, trained GNN checkpoint, held-out PR-AUC, actual Slither/solc extraction, QLoRA adapter, model JSON quality, prompt-token reduction, or GPU-memory measurement exists. No model or dataset was downloaded. The project remains zero-purchase.


## 2026-12-05 — M3 encrypted-flow and guarded TTA implementation work

- **Branch:** feat/m3-encrypted-flow-tta, created from merged M2 main.
- **PCAP parser:** added a standard-library classic-PCAP reader for Ethernet IPv4/IPv6 TCP/UDP headers, VLAN tags, and common IPv6 extension headers. It emits timestamps, endpoint tuples, transport metadata, and IP packet lengths only. Payload bytes are not stored or decoded. PCAP-NG and non-Ethernet link types are explicitly rejected; fragmented datagrams are skipped.
- **Flow feature extractor:** groups bidirectional flows, creates deterministic fixed-length masked windows, and emits signed log packet-size, log inter-arrival, direction, and summary channels.
- **Protocol semantics:** transport and application protocols stay separate. UDP/443 does not become QUIC and TCP/443 does not become DoH without explicit trusted annotations. Original source labels and separately mapped binary targets are retained.
- **Dataset guard:** added JSONL loader with explicit train/validation/test splits and rejection of capture/session group leakage.
- **Model implementation:** added causal dilated TCN sequence encoder and GraphSAGE host-interaction topology encoder, fused in a binary anomaly head; added an optional training runner with validation AP selection, held-out test evaluation, checkpoint hashes, and raw test predictions.
- **Drift/TTA:** added River KSWIN adapter (uppercase class name), bounded feature-stat adapter, and optional BatchNorm-only entropy-minimization TENT adapter. Adaptation requires drift, low anomaly score, and analyst-confirmed benign feedback; model/optimizer/gate state is rolled back on non-finite adaptation.
- **API:** added /analyze/window and fail-closed /score/window returning shared EncryptedFlowAlert only when a trained checkpoint is loaded.
- **Research status:** no traffic datasets were downloaded; no binary labels were created; no TCN/GraphSAGE model was trained; no detection metrics, drift results, TTA gains, or false-positive reductions are claimed.
- **Validation at log time:** M3 branch tests are pending. Optional PyTorch/PyG/River tests are not run in CPU CI. No container, dataset, model weight, or paid compute was used.



## 2026-12-05 — M3 parser hardening and session-context graph integration

- **First M3 CI finding:** run `47476963784` on the initial M3 head failed with 82 passed, 1 failed, 4 skipped. The failing PCAP test showed that fragmented IPv4 packets were counted as generic non-IP skips. The PCAP reader was changed to return explicit skip reasons and now records separate fragment, malformed, non-IP, and unsupported-transport counters.
- **Second M3 CI finding:** run `47477088512` failed with 84 passed, 1 failed, 4 skipped. The malformed-packet test demonstrated that a truncated record could be accepted when the IP-declared packet length exceeded the original PCAP frame length. The reader now compares IPv4 and IPv6 declared lengths against the record's original frame length and validates transport-header lengths.
- **TENT rollback hardening:** model review identified that the feature adapter's trusted-benign baseline was mutated before the TENT update completed. TENT now snapshots the gate before adaptation and restores it together with model and optimizer state on failure. BatchNorm running-stat buffers are frozen during affine-only adaptation. Regression tests assert buffers are unchanged and rollback restores model/gate state. These tests are optional and were not executed by CPU CI because Torch is absent.
- **CI after PCAP fixes:** run `47477158398` at commit `46b55f661407d4aa99d30b8991eb6ebef1080feb` passed 85 tests, skipped 4 optional Torch/River tests, and successfully validated both the full-lab and Zeek-offline Compose configurations. This run predates the session-context graph integration below.
- **Topology review and correction:** the initial trainer and scorer constructed a graph from one flow window at a time. That meant GraphSAGE only saw a two-endpoint edge and did not use multi-flow session context. The training runner now batches all flow windows sharing a group_id, builds a graph across unique flow IDs, and maps each temporal window back to its flow endpoints. Overlapping windows remain samples but do not double-count host flow/byte aggregates. The API now includes `POST /score/windows` for session-batch scoring; `/score/window` is documented as pairwise context only.
- **Additional contract hardening:** PCAP declared-length checks, strict finite traffic features, direction/mask consistency, packet-count equality, IP address parsing, batch sequence shape and group checks, and a fail-closed session-batch scoring route now have regression coverage.
- **Current validation status:** CI is pending for the session-context graph changes and new batch API tests. The last observed passing run (#31) does not include these later commits.
- **Research status:** no traffic corpus has been acquired or label-audited, no GNN checkpoint exists, no Torch/PyG forward/training run has been performed in a free GPU session, and no detection, drift, or TTA metric is available. M3 remains in progress.



## 2026-12-05 — M3 session-context validation and strict input contracts

- **Session-context CI:** run `47477538277` at commit `62d7fd3a39c6ac6d034f01f83e4659ef60d67c71` passed 90 tests, skipped 4 optional Torch/PyG/River tests, and validated both Compose profiles. This included the multi-flow session graph, session-batch API, topology deduplication, and dataset grouping changes.
- **Strict feature-contract CI:** run `47477628211` at commit `c515c4d320f9af6ac6bd544407022ac3237f93a7` passed 90 tests, skipped 4 optional tests, and validated both Compose profiles. API validation now rejects invalid IP addresses, non-finite values, inconsistent packet counts, mismatched signed packet-size/direction channels, non-zero padding, and negative inter-arrival values.
- **Dataset loader validation:** dataset admission now applies the same finite-value, IP, packet-count, direction, mask, sign, and padding invariants before a sample enters training. The first new corruption test run (`47477691553`) failed because the test fixture accidentally shortened one sequence channel, so the parser correctly rejected channel-length mismatch before reaching the intended sign check. The fixture was corrected to alter only one value while preserving its original window length.
- **Latest M3 CPU CI:** run `47477760303` at commit `a3dc7ddd2951c815d0499acde748f113f02d1592` passed 95 tests, skipped 4 optional Torch/PyG/River tests, and validated both Compose configurations.
- **Verified coverage:** parser skip/error counters, original-length checks, deterministic flow-window extraction, annotation preservation, group-disjoint splits, session grouping, unique-flow graph aggregation, batch API contracts, fail-closed scoring without a checkpoint, feature numeric/sign/mask validation, and all pre-existing CPU/mock and Tree-sitter regressions.
- **Still unverified:** PyTorch/PyG forward and backprop, River KSWIN runtime, TENT runtime/rollback tests, approved real traffic data, model training, locked test metrics, drift detection, and adaptation gains. The four skips are intentional on the minimal runner; no heavyweight packages were installed and no paid compute was used.
- **Current status:** M3 implementation foundation is ready for review/merge, but M3 research acceptance remains open until the optional runtime and data/experiment gates above are satisfied.



## 2026-12-05 — M3 review candidate CI confirmation

- **CI run:** GitHub Actions run `47477832690` (#49) at commit `72c6f04839a8e48e763952ee49c8e7a390e5936f` completed successfully.
- **Outcome:** 95 passed, 4 skipped (PyTorch/PyG and River optional tests absent on the lightweight runner), 2 non-blocking warnings. Both `docker compose --profile full-lab config --quiet` and `docker compose --profile zeek-offline config --quiet` passed.
- **Interpretation:** The tested CPU/parser/dataset/API/Tree-sitter/Compose contracts are green. This does not validate live services, the PyTorch/PyG model path, River/TENT runtime, a real capture corpus, model quality, or research claims.


## 2026-12-05 — M4 synthetic verification foundation

- **Scope implemented:** fixed-fixture Docker package verifier, minimal connect() strace parser, controlled internal-only HTTP sinkhole, and local Foundry vulnerable/patched vault fixtures with a measured before/after owner-balance invariant.
- **Worker boundary:** prebuilt Python/strace image, non-root UID/GID 10001, read-only root, bounded tmpfs, CPU/memory/PID/file/time limits, dropped capabilities except SYS_PTRACE for tracing the fixture's own child, no host mounts, and no Docker socket in worker or sinkhole.
- **Evidence semantics:** attempted connect(), successful connect(), and sinkhole-observed HTTP request bytes are kept separate. A successful connect() without transferred application bytes is NO_EXPLOIT. Only the fixed upload fixture with non-zero sinkhole-recorded bytes may yield PASS_EXPLOIT.
- **Foundry semantics:** fixed test names only, local EVM only, no remote RPC or transaction broadcast. A decrease in the declared owner-balance invariant is PASS_EXPLOIT; an unchanged balance is NO_EXPLOIT. Missing/ambiguous/unexpected invariant evidence is INCONCLUSIVE. Compile/tool errors and timeout remain distinct.
- **Cost control:** the normal CI remains CPU-only and runs fake-runtime/fake-Forge tests. The actual Docker and Foundry smoke workflows are workflow_dispatch-only to avoid unexpected private-repository Actions compute usage. No user laptop software installation or paid cloud resource was used.
- **Limitations:** actual Docker and Foundry integration workflows have not been manually dispatched; their results are pending. The worker is a shared-kernel container and must never be used for arbitrary real malware or untrusted package archives. No general-purpose package install/execute API is exposed. The Foundry fixtures cover one synthetic reentrancy invariant only.
- **Research status:** M4 remains in progress until the manual-only synthetic integration workflows are executed at no cost and their uploaded artifacts reviewed. Even after those checks, the container is not a hardened isolation boundary for arbitrary hostile code.



## 2026-12-05 — M4 CPU CI findings and correction

- **First M4 PR CI:** run `47479064504` (#52) failed with 111 passed, 7 skipped, and 5 failed. Four sinkhole scenarios exposed that the fake Docker runtime lacked the `require()` adapter used by the controller. The IPv6 trace test exposed that the parser expected a shorter `inet_pton()` spelling and did not allow the `&sin6_addr` argument used by the fixture.
- **Corrections:** the fake runtime now implements the same fail-on-nonzero `require()` contract as the production Docker adapter. The IPv6 parser now matches the address literal without assuming the closing-parenthesis position. The synthetic sinkhole byte count assertion was corrected to the fixture's 39-byte body. The sinkhole evidence retrieval failure is now a HARNESS_ERROR, and a regression test asserts cleanup of the internal network.
- **Foundry marker hardening:** the verifier accepts only the expected `unauthorized_owner_balance` invariant ID and rejects a zero baseline or unexpected balance increases as INCONCLUSIVE. A regression test covers an unexpected invariant marker.
- **Latest M4 PR CI:** run `47479144674` (#53) on commit `b07f0f4406af868f3744e240ac3aa1b217b4b665` completed successfully: **116 passed, 7 skipped**, with both full-lab and Zeek-offline Compose configuration checks passing. Skips are optional Torch/PyG/River runtime tests and the manual-only real Docker/Foundry integration tests.
- **Interpretation and limitations:** the green run validates the CPU fake-runtime/fake-Forge contracts and Compose syntax only. The actual Docker worker and Foundry local-EVM workflows have not been dispatched; the manual-only workflows and their evidence artifacts remain pending. No real malware, untrusted package archive, production target, paid VM, or paid service was used. The container worker remains a synthetic shared-kernel test harness, not a VM isolation boundary.


## 2026-12-05 — Phase 0 environment reconciliation and exit review

- **Repository access:** verified private repository `Shrulex/chain2wire-soc`, default branch `main`. Connected GitHub account reports admin, maintain, push, and pull permissions.
- **Current repository head at review start:** `bcfe925423e62237cdcc7cb5a35e8e68a5606459`.
- **Environment confirmation from researcher:** Windows 11, 16 GB RAM, Intel Core i5-1135G7, Intel Iris Xe (likely), 1.96 GB free storage, private repository, and Docker Desktop not installed. Dedicated GPU VRAM is not confirmed.
- **Storage discrepancy:** an earlier PowerShell measurement in the existing record reported approximately 11.83 GiB free on C:, which conflicts with the latest 1.96 GB confirmation. The latest value is used as the conservative planning constraint. The intended drive and current free-space measurement still need to be reconciled. No recovery or support partition is to be modified or repurposed.
- **Resource decision:** keep the laptop on source control, editing, and lightweight CPU/mock work. Do not install Docker Desktop, pull container images, download datasets, or download model weights until the storage discrepancy is resolved and adequate space is available.
- **Repository audit:** verified the Phase 0 SRS, architecture/API contract, dataset protocol, threat model, test plan, research methodology, decision records, submission plan, and local/cloud execution plan. Shared contracts include the event correlation envelope and five explicit verification verdicts. Dataset rules preserve original labels and require group/session-aware splits. Research methodology defines three ablation families and explicitly requires null/negative results to be reported.
- **Main-branch CI evidence:** GitHub Actions run `47479277932` (#55) completed successfully at reviewed HEAD `bcfe925423e62237cdcc7cb5a35e8e68a5606459`. This is hosted CPU CI and configuration validation, not live container integration.
- **M4 CI evidence carried forward:** PR run `47479144674` reported 116 passed and 7 skipped. Optional ML/runtime and manual integration paths remain unverified; actual Docker worker and Foundry workflows have not been dispatched.
- **Documentation updates:** README and SRS were corrected to reflect the latest 1.96 GB report and provisional GPU identification, while retaining the contradictory earlier disk observation rather than silently overwriting it. Added `docs/phase0/PHASE0_EXIT_REVIEW.md` with the artefact inventory, CI evidence, non-claims, and remaining sign-off items.
- **Documentation commits:** README environment correction `7a2fedd531c90a2a3ff9cf0d65a13ba03208e619`; SRS environment reconciliation `4013d4cf15d174bf7e2286a49ba17cd94defecb9`; Phase 0 exit review `d97c561c5960b5a768c507361f2b831ab92912de`.
- **Phase 0 disposition:** documentation and baseline contracts are present and the main CPU CI is green. Phase 0 is **not yet frozen or signed off**: reconcile the storage measurement, perform final cross-document review, and obtain researcher acceptance of the research question, experiment families, and sandbox boundary.
- **Experiments and datasets:** no dataset acquisition, model training, performance experiment, or live infrastructure test was performed during this review. No experimental result is claimed.

## 2026-12-05 — M5 provenance and dialectical SOC foundation

- **Implementation scope:** added typed SOC record validation, SQLite CPU/mock persistence, explicit-identifier provenance correlator, deterministic Investigator/Challenger/Judge functions, optional LangGraph StateGraph orchestration, FastAPI endpoints, and SARIF 2.1.0 export.
- **Provenance rule:** scenario membership alone and timestamp proximity never create a causal edge. Supported keys are PR, commit, build, container, exact shared evidence reference, and explicit SandboxVerdict event/alert links.
- **Producer updates:** M2 code analysis and M3 flow scoring requests carry optional PR/commit/build/container/alert identifiers into their shared alert envelope so the correlator can join independently produced evidence.
- **Triage policy:** escalation requires explicit code-to-flow provenance plus positive deterministic verification and no challenger concerns. Dismissal requires all verifier outcomes to be NO_EXPLOIT and all present detector scores to be below the provisional policy thresholds. Missing or ambiguous evidence, high scores, failed/timed-out verification, and contradictory verdicts require human review.
- **Agent implementation:** the three roles are deterministic structured-evidence functions. Optional LangGraph orchestrates the same functions; no hosted LLM API or token is required. Confidence constants are explicitly uncalibrated policy values.
- **Persistence:** SQLite stores canonical JSON and a content digest by record ID; identical replay is idempotent and same ID with changed content is a conflict. SQLite is the default free CPU/mock backend; Neo4j remains optional.
- **Research status:** M5 tests and CI are pending. No false-positive reduction, triage accuracy, edge precision/recall, or latency result has been measured. No external LLM or Shuffle integration has been configured.



## 2026-12-05 — M5 CI findings and fail-closed evidence-link correction

- **Initial PR CI:** run `47480136050` (#59) on commit `1e34a305ed18343dab5c3083446733b60467915e` failed after **137 passed, 8 skipped, 3 failed**. Two failures were SARIF serialization using `.value` on shared Pydantic enum fields configured with `use_enum_values=True`, and API replay idempotency hashing the normalized record including a newly generated timestamp.
- **Corrections applied to the latest M5 branch:** SARIF now serializes the verdict as a string; record idempotency hashes the original validated request payload (not the generated timestamp); record type is included in the digest to avoid cross-type ID ambiguity. The API passes the original payload to the store.
- **Additional policy hardening:** the Investigator counts a sandbox verdict only when its explicit event/alert identifier links to a code/flow alert that participates in the explicit cross-layer edge. Unlinked sandbox verdicts remain preserved for audit, generate Challenger findings, and force `NEEDS_HUMAN`; they cannot produce automatic escalation or dismissal.
- **Regression coverage added:** two tests cover orphan positive and orphan NO_EXPLOIT verdicts; a store test covers record-type collisions; existing API test covers repeated requests with omitted default timestamps.
- **Validation status:** these corrections are committed on `feat/m5-dialectical-soc`, but the prior CI run did not include them. A fresh PR-open event will be used to run the current head. Until that run passes, M5 is not considered CI-verified or ready to merge.
- **Research claims:** no M5 triage accuracy, false-positive reduction, provenance precision/recall, or latency improvement has been measured.


## 2026-12-05 — M5 clean-branch CI acceptance

- **Clean review branch:** `feat/m5-dialectical-soc-clean`, based on main commit `b5569393b62a12ad4b908c84604f4e1ad06bb949` (zero commits behind main).
- **GitHub Actions run:** #64, run ID `47488560843`, tested head `6736a72f72a34fef65fbee11805816387c2ba7d5`.
- **Outcome:** workflow completed successfully: **143 passed, 8 skipped, 0 failed**. The skipped tests require optional PyTorch/PyG, River, LangGraph, or the manual-only real Docker/Foundry integrations.
- **Compose validation:** `docker compose --profile full-lab config --quiet` passed, and `docker compose --profile zeek-offline config --quiet` passed. No services were started.
- **Interpretation:** this validates the CPU/mock SOC API, SQLite storage, provenance correlation, triage rules, SARIF output, existing M1–M4 contracts, and Compose configuration. It does not validate external LLM behavior, optional neural model execution, real Docker/Foundry runtime, or research-performance claims.
- **M5 status:** implementation foundation is ready to merge. Research ablations remain planned and unexecuted; no false-positive reduction, decision accuracy, edge precision/recall, or triage latency result is claimed.

## 2026-12-05 — M6 dashboard and synthetic ablation implementation started

- Added a Next.js dashboard package with an incident overview, detail/evidence timeline, explicit provenance edge view, decision panel, re-triage action and SARIF export. The dashboard consumes same-origin proxy routes to the existing SOC API; it does not read SQLite directly.
- Extended SOC incident detail/list projections with bounded type-specific record summaries and saved decisions. Added API tests for code, encrypted-flow, sandbox and decision projection.
- Added a fixed synthetic M6 scenario fixture and CPU-only ablation runner for E1 provenance link comparisons, E2 triage policy comparisons, and E3 gated feature-TTA mechanism comparison. The fixture contains explicit oracle labels, orphan verifier records, missing-verifier cases and contradictory verifier cases.
- The E3 drift flag is controlled/injected by the experiment to isolate the adaptation mechanism; it does not evaluate River KSWIN drift detection delay. Attack samples are explicitly marked untrusted and are not permitted to update the baseline.
- CI has been extended to run the M6 ablation runner, upload its JSON/Markdown artifacts, and perform a strict Node 22 Next.js production build. Validation has not yet completed; no numerical experiment result is claimed at this point.
- Dashboard is documented as loopback-only and unauthenticated. It must not be exposed publicly without an explicit security/authentication layer.



## 2026-12-05 — M6 dashboard and synthetic ablation CI acceptance

- **CI run:** GitHub Actions run #69 / ID `47489680610`, tested source commit `bb77d1cd464841fe29c287897fe17d6628a6c0c3`.
- **Outcome:** `149 passed, 8 skipped, 0 failed`; 2 warnings. Both full-lab and Zeek-offline Compose config checks passed. The deterministic M6 ablation runner completed and uploaded its JSON/Markdown artifact. The Next.js dashboard production build passed compilation, TypeScript checking and static-page generation.
- **Dashboard API correction:** initial M6 runs failed because the shared `SandboxVerdict` contract has no timestamp and no PR/commit/build/container fields. The M6 typed projection now uses nullable timestamp and optional provenance identifiers; no synthetic values are inserted. The final CI run passes the existing M5 SARIF API test and the new dashboard detail tests.
- **E1 provenance:** on 16 synthetic scenarios, explicit identifier matching achieved precision/recall/F1 1.000/1.000/1.000 (14 TP, 0 FP, 0 FN, 2 TN). Scenario-only grouping achieved 0.875/1.000/0.933 (14 TP, 2 FP, 0 FN, 0 TN).
- **E2 triage:** score-only accuracy 0.500, cross-layer without verifier 0.625, full deterministic M5 triad 1.000; full triad had zero false escalations/dismissals and routed the eight intentionally ambiguous cases to human review (50% review rate).
- **E3 TTA:** controlled synthetic shift: frozen benign FPR 1.000; gated TTA benign FPR 0.000; attack recall 1.000 both; 40 analyst-confirmed benign updates accepted; all 10 untrusted attack updates rejected. This uses an injected drift signal, not River KSWIN.
- **Evidence:** fixture version `m6-soc-synthetic-v1`, SHA-256 `bb156146a07d443cb68ceaf2c299750c9a14582d5d1cf746242031c4b078c8de`, runner `m6-synthetic-ablation-runner-0.1.0`, Python 3.11.18, seed 42. Full summary at `docs/research/results/M6_SYNTHETIC_ABLATIONS_SEED42.md`; raw artifact ID `15920370335` (ZIP digest `55e8f8ab09a72b9a171f0adb941ec55f70f1ccf70e269582530cf43d246b7db3`).
- **Critical limitation:** these are small, deterministic synthetic oracle fixtures. They do not demonstrate operational false-positive reduction, generalization, malware detection accuracy, KSWIN drift delay, or analyst productivity. Public/controlled data evaluation remains necessary.

## 2026-12-09 — M7 public-dataset evaluation tooling

- **Starting main commit:** aeea33310387aa75b087ec27251ed0ae629f6b11. Work is isolated on branch feat/m7-research-evaluation.
- **Repository state verified:** PR #9 merged M6 dashboard and synthetic ablation work; post-merge main CI run #73 completed successfully. PR #9 validation run #69 recorded 149 passed, 8 skipped, 0 failed; dashboard production build and synthetic ablation artifact upload succeeded.
- **No public benchmark results exist:** all public corpora remain unacquired. M6 values remain synthetic mechanism tests only.
- **Benchmark tooling added:** eval/benchmark.py checks the reviewed dataset manifest, unique sample IDs, model consistency, score range, binary labels, all three splits, and group disjointness. Threshold is selected on validation only at a target recall, then fixed on held-out test. Metrics include confusion counts, precision, recall, F1, specificity, FPR, balanced accuracy, average precision and ROC-AUC; uncertainty is estimated with group-level bootstrap resampling.
- **Metric review:** average precision groups tied scores at each threshold to avoid order-dependent ranking results. Seeded bootstrap and a tied-score regression test were added.
- **SmartBugs importer added:** eval/import_smartbugs_curated.py reads a local clone, verifies source paths remain beneath the clone root, computes per-contract SHA-256, maps annotated vulnerable lines to narrow/deep Tree-sitter syntax nodes, and splits by exact source hash. It emits local JSONL and a sidecar manifest only; it does not download or execute data.
- **Dataset interpretation:** SmartBugs Curated has 143 vulnerable contracts with annotations. The upstream repository says source contract files retain their original licenses. The importer is for weakly supervised source-line localization, not secure-vs-vulnerable contract classification; all non-annotated syntax nodes are weak negatives only.
- **Traffic data fit:** CESNET-QUIC22 documents 153M QUIC flows over four weeks and about 89 GB uncompressed (a listed archive is 21 GB). It is unsuitable for wholesale acquisition under the zero-purchase/laptop-storage constraint. QUIC background classes are not malicious-exfiltration labels.
- **Documentation updated:** M7 evaluation and SmartBugs protocols, dataset manifest notes, README milestone status, and M6 CI status.
- **Pending:** execute new tests in GitHub Actions; inspect annotation mapping and full-corpus split counts only after a dataset source is cloned in a free environment; perform manual per-file license audit; do not claim model performance yet.

## 2026-12-09 — Dataset label audit blocked CGT eThor

- The CGT eThor/reentrancy/SWC-107 subset was initially counted at 702 assessment rows and 596 normalized source groups (172 positive, 424 negative).
- A later review of the CGT paper identified 166 problematic/incorrect classifications for this eThor weakness category. The raw label file is not an acceptable primary ground-truth source without correcting and independently tracing those records.
- The eThor importer path is being removed; the contract-level graph head/trainer is retained as a dataset-agnostic capability. ReentrancyStudy-Data and CVE Smart Contracts remain unapproved candidates pending label and license audits.
- No dataset was imported into the project workspace and no model was trained from these labels.

## 2026-12-09 — Reentrancy candidate reconciliation and inventory tooling

- Corrected the DSN companion README drift using the final IEEE DSN 2026 publication: 432 real-world contracts and 143 handcrafted RSD examples; these match the pinned source-tree counts. The earlier audit incorrectly framed README drift as missing source files.
- Audited the separate Ca' Foscari handcrafted mechanism corpus at commit `9225b59`: 365 dataset Solidity files (0.4: 119; 0.5: 121; 0.8: 125), with 167 filename-`ree` and 198 filename-`safe` labels. The 0.4/0.5 variants are generated from 0.8 by regex rewrite scripts and must not be counted as independent observations.
- Found a per-file licensing warning: a sampled Solidity source declares GPL-3.0 although the repository root has an MIT licence. No contract source was copied into Chain2Wire-SOC.
- Added `eval.audit_solidity_corpus`, a standard-library-only SHA-256/SPDX inventory and deterministic group-split utility. It joins path-matched version variants and exact-source duplicates and always emits `license_verified=false` and `labels_verified=false`.
- Added synthetic tests for version grouping, suffix-based labels, SPDX capture, duplicate-label conflict, deterministic splits, minimum independent group counts, and candidate-only output.
- No external corpus was downloaded, no model was trained, and no performance result is claimed. Next gate: PR CI, then a bounded 0.8-only inventory in an already-available free research environment after licence handling is agreed.

## 2026-12-09 — Import and auxiliary-source provenance audit

- Extended the Solidity corpus audit to inventory every Solidity file under selected compiler-version folders, separating filename-labelled samples from unlabelled auxiliary/helper sources.
- Added comment-aware lexical import scanning that ignores comment-only and string-literal lookalikes. Relative imports are resolved only inside the selected compiler root; local targets contribute their exact SHA-256, byte size, and SPDX declarations to the referencing sample.
- External/base-path imports are recorded as `NOT_FETCHED`; missing relative imports and path escapes are explicit. No package install, dependency fetch, archive download, or source copy was performed.
- Added distinct SPDX declaration statuses for undeclared, single-declaration-needs-review, and multiple-distinct-declarations-needs-review. None is treated as legal approval.
- Auxiliary sources get their own JSONL inventory and are never assigned binary labels or included as split samples. Shared local dependencies are exposed for later leakage-group review but are not automatically merged into split groups.
- Added synthetic regressions for local resolution, external imports, missing imports, comment/string lookalikes, multiple SPDX declarations, and auxiliary inventory output.
- Dataset admission remains blocked: source licences and labels remain unverified, no graph records were generated, and no model was trained.

## 2026-12-09 — Reviewed lineage-aware leakage groups

- Added an optional schema-versioned lineage manifest to the Solidity corpus inventory so investigators can keep separately named samples with shared source ancestry or shared local dependencies in one train/validation/test group.
- The manifest is bound to the exact dataset ID, validates source paths against the labelled sample inventory, rejects duplicate IDs/paths and malformed entries, and is SHA-256 recorded in both the audit summary and split manifest.
- Updated the union-find grouping to apply reviewed lineage edges transitively after the existing same-scenario compiler-variant and exact-source-hash groups. The contradictory-label guard remains on each base path/hash component and cannot be overridden by a lineage map.
- Updated the splitter to handle mixed-label groups. It first reserves the required number of independent groups for both labels in each split, then balances per-class sample and group counts deterministically. It never splits a lineage group.
- Added a reusable lineage-manifest schema note and JSON template plus synthetic tests for mixed-label grouping, deterministic assignment, unknown paths, dataset-ID mismatch and hash-bound outputs.
- No source corpus was downloaded and no labels or licences were approved. The feature only prepares safe group boundaries for a future reviewed dataset.

## 2026-12-09 — M7-E3 synthetic encrypted-flow drift harness

- Added `EncryptedFlowDriftMonitor` over the existing payload-free flow summary fields: mean packet bytes, 95th-percentile inter-arrival time, source/destination byte ratio, and packets per second.
- Applied Bonferroni correction across per-feature KSWIN monitors using a declared family-wise alpha; each monitor has an explicit warm-up period. Drift reports are evidence only and do not adapt the model or classify traffic as malicious.
- Added a deterministic synthetic baseline-to-shift stream generator and evaluator that records stream SHA-256, known change point, per-feature false alarms before change, first detection, and detection delay. The stream contains phase metadata only and deliberately has no attack labels or payload bytes.
- Updated CI to install the already-declared optional River extra, exercise the River monitor, run a short synthetic M7-E3 experiment, and upload its JSON report as a workflow artifact.
- Registered the synthetic stream as a mechanism smoke-test fixture only. CESNET-QUIC22 remains unacquired; no licence approval, traffic attack ground truth, public-data result, or real-network efficacy claim is made.

## 2026-12-09 — CESNET-QUIC22 cached XS observer and licence gate

- Inspected current CESNET DataZoo source and documentation. Its QUIC22 metadata lists four weekly periods (31 October–27 November 2022), 153,226,273 flows, 102 application classes plus three background classes, PPI fields `IPT/DIR/SIZE`, whole-flow counters, and `TIME_FIRST`. DataZoo exposes size tiers and defines XS as a 10-million-flow subset.
- The current DataZoo metadata links the dataset to Zenodo record `10.5281/zenodo.7963302` and article `10.1016/j.dib.2023.108888`. The retrieved Zenodo page's Rights/License section had no populated value. The DataZoo source code is BSD-3-Clause, but this does not determine the dataset licence; the dataset remains rights-unverified.
- Added `eval/run_cesnet_quic22_drift.py`. It refuses to proceed until both pre-existing files `XS/CESNET-QUIC22-XS.h5` and `XS/servicemap.csv` exist. It then requires a separate `--confirm-dataset-rights-review` acknowledgement before importing/constructing DataZoo. No code path in Chain2Wire downloads the cache or installs the package.
- The adapter takes at most 5,000 seeded samples from each of the four weeks, then uses DataZoo sequential ordering and verifies monotonic `TIME_FIRST`. It explicitly includes the dataset's service and background APP classes for descriptive counts only; APP is never used as an attack label.
- Feature mapping is now explicit: mean packet bytes uses whole-flow `BYTES/BYTES_REV` and `PACKETS/PACKETS_REV`; p95 IAT is scoped only to positive inter-packet times available in the first-30-packet PPI; byte ratio and packet rate use whole-flow counters. Invalid, negative, or inconsistent counters fail closed.
- The DataZoo batch contains additional identifiers, IP addresses, ports, QUIC SNI and user-agent metadata. The adapter extracts only `TIME_FIRST` into a separate list and deletes the original metadata frame before feature processing. It writes no IP/SNI/user-agent/flow-ID data and closes each per-week PyTables dataset after iteration.
- Added synthetic tests for feature mapping, bounded-cache preflight, explicit rights acknowledgement, chronological batches, complete APP-class configuration, privacy non-persistence, and per-week reader cleanup. CI is configured to run `python -m eval.run_cesnet_quic22_drift --help` without installing DataZoo; no external package, cache, dataset archive or network download is needed.
- The full archive remains unacquired. No XS cache is staged, no real traffic has been evaluated, and no public-traffic efficacy or attack-detection claim is made. Real-cache execution remains blocked on independent rights review and an already-provisioned free research cache; it must not use the laptop's constrained storage.

## 2026-12-10 — Distribution-drift context integrated with SOC evidence

- Added strict shared `FlowDriftObservation` event contract. It records window identity, sample count, feature names, detected features, per-feature p-values, family-wise/per-feature alpha, and optional dataset ID. Payload bytes, attack labels, and online model adaptation are fixed to false; p-values and family-alpha correction are validated.
- Added `services.wire_ml.soc_adapter.to_soc_drift_observation` to convert the existing River KSWIN signal into the typed SOC record. Provenance keys are copied only when explicitly supplied by the caller.
- Extended the versioned ingestion event union and durable outbox topic map; these non-alert records publish to `wire.drift`.
- Added `flow_drift_observation` to the SOC record registry and REST ingestion model. SOC incident summaries preserve drift IDs separately from code/flow alert IDs.
- Correlation still requires a code or encrypted-flow alert. Drift observations may connect to those records only through an explicit provenance key or exact evidence reference; scenario ID/time proximity is not a causal link.
- Added a separate drift-context inventory to the Investigator/Challenger tools. The Challenger surfaces a caution that drift is not maliciousness/benignness ground truth, but the Judge does not read drift fields when computing ESCALATE_BLOCK or DISMISS_FP.
- Added SARIF rule `C2W.FLOW.DISTRIBUTION_DRIFT_CONTEXT` at level `note`, with `contextOnly=true` and `maliciousnessVerdict=false`.
- Added tests for strict schema semantics, signal conversion, outbox topic delivery, drift-only incident rejection, explicit-provenance-only links, unchanged triage dispositions, and note-only SARIF output.
- This integration does not turn CESNET-QUIC22 APP labels into attack labels or associate public traffic with a repository/build. The QUIC22 licence/cache gate remains in place; no traffic was downloaded or processed.

## 2026-12-10 — SmartBugs per-file SPDX inventory

- Extended the local SmartBugs Curated importer to extract SPDX license expression declarations from each source file before graph generation.
- The per-sample graph JSONL now records source path, exact SHA-256, byte size, declared SPDX expressions, SPDX declaration count/status, and the explicit review fields `license_review_status=UNREVIEWED` and `license_verified=false`.
- The sidecar manifest aggregates SPDX expression counts, declaration-status counts, paths with no SPDX declaration, and paths containing multiple distinct expressions. It explicitly says that SPDX headers do not establish ownership, compatibility or redistribution permission.
- Added synthetic tests for absent, single, and multiple SPDX declarations plus an 11-file importer fixture containing missing and multiple declarations. The test asserts that no source is marked licence-verified automatically.
- No SmartBugs contracts were downloaded or copied into the repository. The importer remains an offline reader for a user-staged clone and its labels remain weakly supervised source-line annotations.

## 2026-12-10 — M7 benchmark provenance and independent-class groups

- Strengthened the held-out prediction loader to require a valid Git `source_commit` on every prediction row. `run_benchmark` rejects files whose row commits do not match the explicitly supplied benchmark source commit.
- Added an independent-group support invariant to the evaluator itself: each class must appear in at least two distinct `group_id` values in train, validation, and test. This prevents a prediction file from passing evaluation by duplicating samples inside one group, even if both labels appear at the row level.
- Added per-split/per-class independent-group counts and the source commit to the benchmark JSON report. Bumped the evaluator contract version to `m7-group-bootstrap-0.2.0`.
- Expanded the synthetic fixture to include two independent groups per class in every split; added tests for under-supported classes, missing/malformed source commit, mismatched benchmark commit and reported support counts.
- No dataset was admitted, no graph model was trained and no public performance result was produced.

## 2026-12-10 — CVE Smart Contracts 2026-08-14 release admission audit

- Audited the pinned `smartbugs/CVE-Smart-Contracts` repository commit `ed62986909d00f7260e38178fe9a6cd5064c9ef6` and Zenodo release DOI `10.5281/zenodo.22172881`. The 408.2 MB release archive and its publisher-provided MD5 are recorded in `CVE_SMART_CONTRACTS_DATASET_AUDIT.md`; the archive was not downloaded and no local SHA-256 was generated.
- The release metadata describes 568 index records (542 contract / 26 library), 8 refuted records, 497 correspondence matches, 45 non-matches, and 491 selected catalogue records with function-level localization.
- Counted primary and secondary taxonomy assignments in the pinned 491-record `cve.json`: 437 SWC-101 Integer Overflow entries, 433 CWE-190 and 433 Iuliano 6A1 Integer Overflow entries, but only one SWC-107 Reentrancy and one Iuliano 1A1 Reentrancy assignment. Both Reentrancy labels belong to the same CVE-2023-47033 case, `executeTransaction(uint256)` on/through MultiSigWallet.
- The upstream README/validation/localization docs state that CVE claims are not independently verified; a validation `match` means correspondence between the CVE claim and source/deployment artifact, not independently reproduced vulnerability truth. Function-level localization is evidence mapping, not exploitability proof.
- Reviewed `LICENSE.md`, `LICENSE-DATA.md`, `LICENSE-CODE`, and `THIRD_PARTY_NOTICES.md`: CC BY 4.0 covers repository-authored dataset/research content, MIT covers repository software, but third-party Solidity source, CVE records, explorer responses, bytecode and evidence retain their own terms. No blanket source-code reuse permission is asserted.
- Decision: not admitted as the primary Reentrancy benchmark because one positive case cannot support group-disjoint class coverage; supplementary taxonomy/function-localization work is possible only after per-file source-rights review and claim adjudication. No files were fetched into the Chain2Wire workspace, no graph extraction was run, and no training was started.
- Cross-checked `data/index.csv` and `validation/validation.csv` by CVE ID: among 542 contract rows, 491 non-refuted rows are matches, 43 non-refuted rows are non-matches, six refuted rows are still classified as correspondence matches, and two refuted rows are non-matches. The 26 library rows are outside contract validation. This reconciles the 497/45 validation totals with the 491-record selected `cve.json` catalogue.

## 2026-12-10 — M4 deterministic verification harness, fixed fixtures only

- The hosted Docker/strace integration run executed 20 tests successfully on an ephemeral GitHub Linux runner. The five baked-in fixture outcomes were: benign NO_EXPLOIT; external connection attempt NO_EXPLOIT; sinkhole connect-only NO_EXPLOIT with zero bytes; sinkhole upload PASS_EXPLOIT with 39 bytes recorded by the independent sinkhole; and timeout TIMEOUT.
- A separate Foundry local-EVM run executed 10 tests successfully. The vulnerable synthetic vault fixture changed the owner-controlled balance from 2 ETH to 1 ETH and returned PASS_EXPLOIT; the patched fixture retained 2 ETH and returned NO_EXPLOIT.
- The worker image builds strace into the image rather than installing it at runtime. The Docker controller runs outside the worker; the Docker socket is not mounted into worker or sinkhole containers. The worker and sinkhole use non-root identities, read-only roots, dropped capabilities, bounded resources and an internal-only sinkhole network where needed.
- The verifier distinguishes attempted connect, successful connection, and independently recorded sinkhole-side byte transfer. Typed outcomes include PASS_EXPLOIT, NO_EXPLOIT, HARNESS_ERROR, TIMEOUT and INCONCLUSIVE.
- These results validate only the fixed repository-owned fixtures on ephemeral runners. They do not prove safe execution of arbitrary hostile packages/contracts, container-escape resistance, complete syscall observation, real-world exploit coverage or production detection performance. See docs/sandbox/M4_INTEGRATION_RESULTS.md.

## 2026-12-11 — OpenSSF package-intelligence dataset admission and SOC integration

- PR #83 merged as ab5ddcac3aa4dfef69cdd54708f0290c888396e2; source snapshot is pinned to OpenSSF Malicious Packages commit b7738a9544e02a354cbd39309daf27e27903f38c. Admission hashes source report files, excludes withdrawn/range-only/ambiguous records, and records source identity, licence metadata, hashes, admission counts and exclusions.
- PR #84 merged as 1d57be832f73fbce6940c27d2be05767e6642922; the real CI-produced corpus was imported into a local SOC database and an exact ecosystem/name/version SBOM candidate was sent through the SOC SBOM API. The integration verified report ID/hash provenance, source revision, local-only lookup, unknown registry provenance, analyst-review status and no incident side effect.
- The local importer verifies both outer artifacts and each admitted report's source hash before an atomic snapshot replacement. The SOC API does not send SBOM contents to OpenSSF for this lookup. Independent OSV requests remain separately opt-in.
- Interpretation: this is a positive-only upstream report corpus, not independently adjudicated ground truth, not a balanced benign/malicious sample, and not a valid standalone precision/recall/F1/FPR/AUC benchmark. Exact matches are analyst-review candidates; a missing match is inconclusive. The corpus does not establish which registry supplied an SBOM component.
- No package archive, install script, dependency source or executable payload was downloaded, installed or run. No model was trained on this corpus.

## 2026-12-11 — Redpanda mTLS, service identities and ACL enforcement

- PR #85 merged as 71b47fdb6564925083051c812abc72bcb17ebf01. The disposable Redpanda v26.3.2 topology now requires client-certificate authentication on both Kafka listeners, uses distinct ingestion/relay/admin/runtime-test identities, and configures topic/group ACLs.
- The local runtime run generated ephemeral certificates for each run. The CA private key remains on the host; generated secrets are git-ignored; the broker uses a staged configuration volume and does not receive extra capabilities or run as root. Remote/non-loopback plaintext Kafka bootstrap is rejected by the client helper.
- The live relay runtime passed with real broker startup, ACL bootstrap, typed event delivery, trace-derived Zeek parser integration, duplicate replay, source-offset commits and schema-invalid quarantine. This is a single-node local/CI test, not multi-broker availability or production PKI proof.
- The Redpanda Admin API is loopback-bound and protected-mode constrained, but is not independently authenticated in this lab. Processes able to execute in the broker/ACL initializer network namespace remain trusted. This is explicitly not a production Admin API security design.

## 2026-12-11 — API read/write access separation and rate limiting

- PR #89 merged as d992e71137e126cc61585060b406cadaa682f56f. SOC reads use SOC_API_READ_TOKEN (falling back to the write token); writes retain a separate SOC_API_TOKEN; ingestion event details/outbox endpoints use INGEST_API_TOKEN; GitHub webhook HMAC remains independent.
- Both APIs apply an in-process token-bucket limit to mutation methods, default 120 requests/minute with burst 30 and a 4,096-client bound. Forwarded-IP headers are ignored.
- The limiter is process-local/IP-based. It is not a distributed quota, WAF, DDoS defence, tenant RBAC or a substitute for an upstream gateway. The hosted public read-only demo must contain no real customer telemetry or evidence.

## 2026-12-11 — Same-host multi-connection idempotency

- PR #86 merged as c61b8c88658e0c331c8ebb884007abed3085d5ee. The SOC record store now obtains a SQLite write reservation with BEGIN IMMEDIATE before the record-ID lookup and insert, making duplicate/conflict outcomes deterministic across independent connections.
- The new 12-connection suite covers identical and conflicting event-ID writes in the ingestion event/outbox store and identical and conflicting record-ID writes in the SOC store. It verifies one stored row and one outbox item for the winning ingestion event.
- Scope: same-host independent SQLite connections. This is not a throughput benchmark, multi-host distributed write design, replication or HA evidence.

## 2026-12-11 — Sigma rule-authored ATT&CK references

- PR #87 merged as 25be02416e4b258efea532a490a0882f5cbe47c4. Sigma matches expose tactic and technique references parsed from the rule's own tags; the dashboard links technique IDs to MITRE ATT&CK.
- The derived context retains provenance as rule-authored metadata. It is not inferred from event behavior, not independently validated against a versioned ATT&CK STIX catalogue, and not proof that a technique occurred. Rule matches remain context-only and do not create incidents or trigger automated response.

## 2026-12-11 — Live SOC API outage/recovery fault injection

- PR #90 merged as e35049d296f7f9a9fd59f98005530c731aacbc42. The live Redpanda verifier stopped the SOC API after the relay had committed a known source offset, published a valid next message, waited for a retryable delivery-error log for that exact Kafka offset, and checked the committed offset before restoring the API.
- Observed run output: pr.events[0] source offset 2; committed offset 2 before outage, 2 during outage, and 3 after recovery. The event was persisted exactly once and the incident list remained empty. The verifier restores the SOC API in a finally path.
- This proves one controlled single-node API stop/start recovery case in ephemeral CI. It does not prove broker failure recovery, multi-replica failover, disk recovery, multi-host resilience or an availability SLA. Quarantine-publication failure remains contract-tested only.

## 2026-12-11 — Ingestion event/outbox backup and restore

- PR #92 merged as acaa820cdd399b3de76a43b3e394d778663408af. The ingestion store now has an online SQLite/SQLCipher backup, verify and restore CLI using its separate EVENT_DATABASE_ENCRYPTION_KEY.
- The backup includes WAL-committed pages, validates integrity/foreign keys and required event/outbox tables, reports pending-outbox and optional Sigma counts, writes to a temporary file and atomically publishes a verified snapshot. Default publication refuses to replace an existing destination; restore targets a separate path unless overwrite is explicitly requested.
- The PR full CI test step reported 468 passed, 11 skipped and one warning. The new encrypted/plaintext backup and restore tests were included. This does not add scheduled backups, off-site replication, retention, alerting or a managed key vault. Those remain operator-managed.


## 2026-12-23 — CAM-LDS v2 acquisition, normalization and temporal-candidate pilot

- Merged PR #233 at main commit d9844590c3fa19eea8e4cc29554c82ecd9ee3c05. The pinned acquisition preflight and bounded profiler pass; the profiler inspected 48 bounded members per archive and identified Linux auth/audit/kernel logs, Suricata EVE JSON, Wazuh alerts and AttackMate JSONL.
- Acquired two pinned Zenodo v2 scenario archives. Publisher-listed MD5 values matched; archive SHA-256 values are recorded in DATASET_MANIFEST.md. Raw archives were removed from ephemeral runners; only metadata/normalized candidate evidence was retained.
- AttackMate normalizer processed 43/43 and 55/55 JSONL records with zero invalid records. The schema records command-start context, not return code, stdout, host identity or confirmed MITRE technique. All 98 timestamps are timezone-unspecified.
- The first strict timestamp pass found no timezone-compatible cross-host candidates. A second conservative pass found a consistent +00:00 offset in 697/707 attacker-path log timestamps and used it only as an explicitly unverified same-host offset hypothesis. It generated 15 links for 5/43 Scenario 2 command records and 4 links for 2/55 Scenario 3 records. All seven records were ambiguous; there were zero unique candidates. No victim/environment cross-host comparison was performed.
- The full CPU/contract CI passed 876 tests, 14 optional/environment-gated skips and 219 warnings; artifact digest round-trip, age crypto and dashboard/full-stack smoke checks passed. The separate dependency audit passed. See [CAM-LDS temporal association results](CAM_LDS_TEMPORAL_ASSOCIATION_RESULTS.md) and [GitHub Actions run #51282771489](https://github.com/Shrulex/chain2wire-soc/actions/runs/51282771489).
- Interpretation: this is a reproducible parser and candidate-generation pilot on public controlled attack-testbed data, not a validated event-matching benchmark. No benign baseline, independent event adjudication, detection model training or performance metric exists. The offset hypothesis remains unverified; all candidate links remain non-causal and not ground truth.


## 2026-12-23 — labelled CAM-LDS filtered step-manifest pipeline authored

- Added an archive-safe, non-extracting inventory for the v2 filtered manifestations archive. It verifies the publisher MD5, pins upstream labels.json and attack_times.csv by Git blob SHA-1 at commit 42bbd2cf8409f64a1e6c8fc936c91725e8c558b2, and validates exact step-key/technique-set consistency.
- The tool streams SHA-256 hashes for files under steps/ only, preserves multiple time intervals per step, records multi-label technique/tactic metadata, and reports cross-step/cross-variant content duplicates for leakage-safe splits. It emits metadata only; no raw log lines or command strings.
- The workflow fetches the GPL-3.0 upstream label files ephemerally and removes them together with the CC BY 4.0 filtered archive after the manifest artifact is uploaded. Acquisition and full archive inventory evidence are pending the GitHub Actions run.


## 2026-12-23 — temporal sensitivity and full filtered-step inventory

- PR #235 merged at main commit c54679efb298a46d573d243aa437ce0a83c3b9a7. The 1/5/30/60-second same-attacker-path offset-hypothesis sensitivity experiment passed in [run #51286438211](https://github.com/Shrulex/chain2wire-soc/actions/runs/51286438211). Scenario 2 produced 13/15/64/132 candidate links and 4/5/11/16 candidate-bearing commands at 1/5/30/60 seconds; Scenario 3 produced 0/4/34/60 links and 0/2/12/20 candidate-bearing commands. Every candidate-bearing command remained ambiguous; zero unique candidates at all windows. Wider windows inflate candidates without resolving ambiguity.
- The v2 filtered-manifestations inventory passed in [run #51287014674](https://github.com/Shrulex/chain2wire-soc/actions/runs/51287014674). It mapped 883/883 step keys to external labels, preserved 904 time intervals, and covered 34 variants, seven scenarios, 97 subtechnique IDs, 81 top-level techniques and 13 tactics. There are 198 multi-label step keys.
- The archive contains 17,242 file members and 4.44 GB uncompressed. The primary steps tree contains 4,744 files and 599,858,934 bytes. SHA-256 deduplication found 107 duplicate-content groups, all within individual step folders; no cross-step or cross-variant exact-content duplicates were found. The filtered view contains no Suricata EVE; network-layer testing requires the separate raw manifestations archive.
- This establishes a leakage-aware, multi-label technique benchmark dataset. No classifier has been trained yet; no F1/top-k or detection-effectiveness result is claimed. The corpus is attack-only and cannot support FPR/specificity.


## 2026-12-23 — reproducible THEIA T3 allowlist baseline

- Implemented and ran the canonical executable/path novelty diagnostic on pinned THEIA E3/REAPr revision 690e8889c36429db1f62da22ec7ac06254d76e6a. The T3 split is validation 10 April, train 11 April, test 12–13 April 2018 US/Eastern. Only active process nodes are scored; contaminated nodes are excluded; unlabelled T3 process nodes are treated as benign only under the official audited REAPr protocol.
- Test universe: 77,559 processes (67 attack-labelled, 77,492 protocol-negative); one contaminated process excluded. Executable novelty: TP40/FP186/FN27/TN77306, FPR 0.24%, F1 27.31%, MCC 0.324. Full-command novelty: TP42/FP7126/FN25/TN70366, FPR 9.19%, F1 1.16%, MCC 0.054.
- This shows full-command novelty creates many more false alarms for little recall gain. It is a deterministic baseline, not a GNN or Chain2Wire correlation result. Unlabelled events/files/netflow nodes are not treated as benign.

## 2026-12-23 — grouped CAM-LDS multi-label baseline and normalized ablations

- Implemented 5-fold GroupKFold by scenario_variant across 883 labelled steps, 34 groups and 97 technique labels. Consumed files are SHA-256 checked against the pinned manifest; attacker-host files and label-bearing Wazuh files are excluded; raw data is not uploaded.
- Text-only TF-IDF + LinearSVC reached micro-F1 28.75% (95% group-bootstrap CI 26.12–31.70%) and macro-F1 47.80% (43.60–50.33%). L2-normalized structured-only features reached 3.66% micro-F1; normalized combined text+structured reached 28.21%. Combined and text-only intervals overlap; no observed gain from the simple structured block.
- This is attack-step technique classification only. CAM-LDS has no benign baseline and cannot support FPR/specificity claims. It does not establish the main provenance/GNN hypothesis.

## 2026-12-23 — current DEMO/LIVE and hosted read-only acceptance

- PR #257 added validation that incident evidence rows have unique event IDs and valid content-addressed SHA-256 object references; required telemetry and Zeek event IDs and the evidence links are rechecked after PostgreSQL/API restart. Full DEMO and LIVE Compose acceptance passed in [run #51408305835](https://github.com/Shrulex/chain2wire-soc/actions/runs/51408305835).
- Public Render read-only smoke passed 20/20 in [run #51407897794](https://github.com/Shrulex/chain2wire-soc/actions/runs/51407897794): API and dashboard reads 200, seven pages 200, dashboard proxies matched API, ingestion 503, candidate inventory without token 401, and four write probes 405. This is a synthetic read-only showcase, not the LIVE data plane.
- Production remains NO-GO: no off-host restore/host-loss DR proof, multi-broker HA, external IdP lifecycle, independent security review or production-capacity/SLO evidence.


## 2026-12-24 — strict chronological THEIA sensitivity experiment

- PR #260 merged as 285d62114f0e791fbddc041e0b2c549933956da5. The pinned THEIA workflow now runs the canonical Theseus-comparable split and a separate strict chronological sensitivity protocol on the same pinned dataset revision. The strict protocol trains on 10 April, validates on 11 April, and tests on 12–13 April 2018 (US/Eastern); attack- and contaminated-labelled training processes are excluded from benign vocabulary construction. Validation is not used for training or threshold tuning.
- The strict run completed against the full pinned public tables in [THEIA workflow #51443043375](https://github.com/Shrulex/chain2wire-soc/actions/runs/51443043375). Its metadata-only artifact is [available for 14 days](https://github.com/Shrulex/chain2wire-soc/actions/runs/51443043375/artifacts/17708162910). Main CI [#51443043381](https://github.com/Shrulex/chain2wire-soc/actions/runs/51443043381) and dependency audit [#51443043281](https://github.com/Shrulex/chain2wire-soc/actions/runs/51443043281) also passed on the PR head.
- Strict executable novelty: TP61, FP104, FN6, TN77,388; precision 36.97%, recall 91.04%, F1 52.59%, FPR 0.134%, MCC 0.580. Strict full-command novelty: TP63, FP7,412, FN4, TN70,080; precision 0.843%, recall 94.03%, F1 1.67%, FPR 9.565%, MCC 0.084.
- Compared with the canonical executable baseline (recall 59.70%, FPR 0.240%), the strict protocol has higher observed recall and lower observed FPR in this one test slice. This is a protocol sensitivity result, not a causal claim that chronological training is intrinsically superior: the training day and benign vocabulary differ. The test set remains only 67 attack-labelled process nodes, and no confidence interval or multi-seed result is claimed.
- Full-command novelty again raises recall only modestly over executable novelty while producing thousands of additional false positives. The result remains a deterministic path/command novelty diagnostic, not a GNN, not a provenance-correlation evaluation, and not evidence for the central Chain2Wire hypothesis.

## 2026-12-24 — TQH-C2 flow-edge GraphSAGE evaluation and independent benign transfer

- Admitted TQH-C2 v1.2.5 under CC BY 4.0 for a narrow per-flow benign-versus-C2 task; source feature/label archive MD5s matched publisher values and SHA-256 values are recorded in the run artifact.
- Trained flow-interaction GraphSAGE for seeds 42, 43, 44 on Testbeds A/B/C and evaluated once on 12 Testbed D captures. The first 20% of each capture formed chronological context; later flows were targets. Malicious reconnaissance rows were excluded rather than mislabelled benign.
- Held-out Testbed D AP was 0.9559/1.0000/1.0000 for seeds 42/43/44. F1 was 0.9652/0.9640/0.9934; recall 0.9842/0.9305/0.9869; FPR 0.0103/0/0. The edge-only logistic baseline had AP 0.2606, recall 0, F1 0, FPR 0.0131 at its validation-selected threshold.
- Independent CESNET-QUIC22 known-service benign cohort (80,013 flows, 32 day groups; background/unknown classes excluded) exposed severe negative transfer: frozen GraphSAGE FPR 78.90% (day-bootstrap 95% 77.59–79.90%), compared with 8.01% (7.81–8.22%) for the edge logistic baseline. No CESNET threshold tuning was performed.
- Evidence: [workflow run #51504835457](https://github.com/Shrulex/chain2wire-soc/actions/runs/51504835457); artifact SHA-256 `2d82046156d0c915e5a3a4449246c9006467067ddd87fe860823eba93a4d6c12`; source commit `0ddb655e945a0464d529c411162da7f0d20f0240`.
- Claim boundary: this completes a scoped controlled-testbed flow-edge GNN experiment, not the central cross-layer provenance GNN or enterprise SOC detector. Testbed D shares Merlin C2 family with Testbed B. The high CESNET FPR is an adverse transfer result and blocks production promotion.

## 2026-12-24 — independent CESNET gated-TTA evaluation and dataset manifest admission

- Admitted TQH-C2 v1.2.5 (CC BY 4.0; DOI 10.5281/zenodo.23905375) for a narrow controlled benign-vs-C2 flow-edge benchmark. Archive SHA-256 values and publisher MD5 checks are recorded in `docs/research/DATASET_MANIFEST.md`.
- Admitted CESNET-QUIC22 (CC BY 4.0; DOI 10.5281/zenodo.7963302) only as a known-service benign cohort for independent FPR/TTA evaluation. Cache DB SHA-256: `669a810ec49b7a9c2d5c9ea9d2bc3fbe9907a787cd9b5af5eeaa41e092cd1aaf`; service map SHA-256: `2c9fb32e48374acbd18da5db1a0cf5db258fe095e0c56c593fbd69088adf5ea7`. 100,000 flows after numeric validation, 80,013 target benign flows, 32 day groups; unknown/background classes excluded. Application labels were not used as analyst feedback.
- Three-seed online pseudo-label TTA on the TQH-trained edge-logistic baseline produced CESNET benign FPR 8.1867%, 8.2487%, 8.1862% versus frozen 8.0074%; day-cluster bootstrap intervals overlap. Adaptation did not improve FPR. GraphSAGE frozen FPR was 78.90% on this external cohort.
- TQH-labelled attack TTA remains poor at its validation threshold (recall 0.0229, FPR 0.0134); pseudo-label adaptation accepted three attack-labelled flows. Independent CESNET has no attack labels, so attack recall/poisoning cannot be estimated there.
- Evidence: [GNN and independent benign/TTA run #51506601050](https://github.com/Shrulex/chain2wire-soc/actions/runs/51506601050), artifact SHA-256 `7e2bc67da84624cfcc61a03cf15be619d729c03a32fbf1b96338537fa2891385`.
- Claim boundary: this is a scoped flow-edge GNN and independent benign TTA evaluation, not evidence of production effectiveness or the central cross-layer provenance thesis. Detection delay and replay/poisoning stress tests remain open.


## 2026-12-24 — R1 temporal calibration, R3 Judge collapse and R4 causal TTA stress

### R1 — CESNET temporal benign calibration

- Workflow [#51558946660](https://github.com/Shrulex/chain2wire-soc/actions/runs/51558946660), artifact ID 17757917226, artifact ZIP SHA-256 `d5a6050c1e62a3d59d509ae494e7d5edc7143618be9e581cefaa3dbe6e0a7481`.
- Frozen CESNET FPR remained 78.8984% for GraphSAGE (63,129/80,013; day-bootstrap 95% 77.59–79.90%) and 8.0074% for edge-only logistic.
- Calibration on W44–W46 (60,010 flows/24 day groups), followed by untouched W47 test (20,003 flows/8 groups), yielded GraphSAGE W47 FPR 4.8193% (95% 3.90–5.46%) and logistic 4.8143% (4.63–4.97%).
- 67,707/80,013 target flows (84.62%) had endpoint appearances unseen in warm-up context. CESNET has no attack labels; calibrated FPR is not attack detection evidence. The model is a flow-interaction graph, not the cross-layer provenance graph.
- Full analysis: [R1 calibration report](R1_GNN_CESNET_TEMPORAL_CALIBRATION_RESULTS_2026-12-24.md).

### R3 — Bastet Judge collapse

- Workflow [#51560512472](https://github.com/Shrulex/chain2wire-soc/actions/runs/51560512472), artifact ID 17757409326.
- Four-fold repo-disjoint split: 33 test rows/9 repositories. TF-IDF macro-F1 0.3624, text-only LLM 0.1133, ICJ 0.0370.
- Fixed alphabetical Judge predicted Access Control on 32/33 rows. Reversing the allowed tag order on the same test findings changed predictions to Access Control 16, Logic error 10, Arithmetic 1 and abstain 6 (macro-F1 0.1139; review 18.18%). This is a prompt-order sensitivity diagnostic, not a selected variant.
- The CSV exposes 166 selected single-tag rows and does not include the paper-reported 849 annotations/reviewer-status fields. This is taxonomy triage, not SOC incident triage.
- Full analysis: [R3 report](R3_BASTET_LARGER_SPLIT_JUDGE_COLLAPSE_2026-12-24.md).

### R4 — causal TTA and poisoning stress

- Workflow [#51561906477](https://github.com/Shrulex/chain2wire-soc/actions/runs/51561906477), artifact ID 17758800378.
- Across KSWIN seeds 42/43/44, frozen and pseudo-label-gated metrics were identical: recall 2.291%, FPR 1.338%, precision 26.01%, F1 0.0421. Group-bootstrap 95% FPR 1.159–1.487%, recall 0–2.870%.
- Causal first post-onset classifier-alert delay: median 234.93s, p95 955.57s; 12/12 attack captures had a post-onset alert and 0 had pre-onset alerts.
- Self-label gate accepted 8 malicious updates across 62 total updates (3/23, 4/25, 1/14 by seed). Forced-drift replay of 1,964 held-out attack rows ×5 accepted 100/9,820 attack updates before the gate cap; trusted-feedback gate accepted zero.
- TTA did not improve detection metrics. This is a bounded replay, not an independent attack-family benchmark.
- Full analysis: [R4 report](R4_CAUSAL_TTA_AND_POISONING_RESULTS_2026-12-24.md).

### R2 — deterministic verifier admission boundary

- The current four ablation rows reuse two Forge and two package executions. The derived labels and verifier outputs share raw runtime evidence; bootstrap over repeated fixture runs would be pseudo-replication.
- No independent runtime execution corpus with adjudicated labels is admitted. The R2 effectiveness claim remains open pending an independent human-approved ground-truth set and genuinely distinct execution groups.
- See [R2 ground-truth admission gate](R2_GROUND_TRUTH_ADMISSION_GATE.md).


## 2026-12-24 — R1 temporal calibration, R3 Judge-collapse reproduction and R4 causal poisoning evaluation

- **Merged baseline:** PR #284, `2c3306ff45a23d5cc01751be6aba9859e92fcaa9`; main CI #51567570081 and security #51567570096 passed; current-main Bastet rerun #51567570135 is in progress. PR #282 dual-runtime gate [#51554282256](https://github.com/Shrulex/chain2wire-soc/actions/runs/51554282256) passed both DEMO and LIVE before merge.
- **R1 — GraphSAGE transfer:** [workflow #51558946660](https://github.com/Shrulex/chain2wire-soc/actions/runs/51558946660), artifact SHA-256 `d5a6050c1e62a3d59d509ae494e7d5edc7143618be9e581cefaa3dbe6e0a7481`. Frozen CESNET benign FPR remained 78.8984% GraphSAGE vs 8.0074% edge logistic. Thresholds calibrated on W44–W46 and tested once on untouched W47 yielded 4.8193% vs 4.8143% benign FPR. 84.62% of target flows had endpoint appearances absent from warm-up context. CESNET has no attack labels; this is not attack recall or a cross-layer provenance-graph evaluation. R1 remains partial.
- **R2 — verifier ablation:** no new independent ground truth was admitted. The four-row Foundry/strace mechanism test still reuses two base Forge and two package executions; labels share evidence with the verifier. Group-bootstrap inference remains invalid. The [R2 admission gate](R2_GROUND_TRUTH_ADMISSION_GATE.md) records the independent human-adjudication requirement.
- **R3 — ICJ:** [workflow #51565320648](https://github.com/Shrulex/chain2wire-soc/actions/runs/51565320648), artifact ID `17760660159`, ZIP SHA-256 `af0509981ee2b37a3937c4d90ec421b78a98056f36194306d777a9bc6dec4de8`. Four-fold repository-disjoint split: 33 test rows/9 repositories. Macro-F1 TF-IDF .3624, text-only LLM .1133, ICJ .0370. Judge predicted Access Control on 32/33 rows; reverse label order changed output distribution but achieved only .1139 macro-F1 and 18.18% review. The [R3 report](R3_BASTET_LARGER_SPLIT_JUDGE_COLLAPSE_2026-12-24.md) includes per-class metrics and all confusion matrices. Bastet remains a narrow CC BY-NC 4.0 vulnerability taxonomy task, not SOC incident triage.
- **R4 — TTA:** [workflow #51561906477](https://github.com/Shrulex/chain2wire-soc/actions/runs/51561906477), artifact ID `17758800378`. Causal replay alert delay median 234.93s, p95 955.57s. Frozen and pseudo-label-gated classifier metrics were identical (recall 2.291%, FPR 1.338%). Ordinary confidence-only updates admitted 8 malicious samples across three KSWIN seeds; forced-drift replay admitted 100/9,820 attack update attempts before its cap. Trusted-feedback gate admitted zero. This is a controlled replay, not independent attack-family evidence or production alert latency.
- **Interpretation:** R1 calibration is benign-only; R2 is blocked; R3 is a negative ICJ comparison; R4 shows no TTA lift and a poisoning weakness. The central provenance-plus-verifier hypothesis remains unproven. No adverse finding was tuned away.


## 2026-12-27 — R1 scenario split freeze and R4 control-plane reconciliation

- Froze `docs/research/SYNTHCHAIN_V4_SCENARIO_SPLIT_MANIFEST.json` against the latest SynthChain v4 archive SHA-256. The deterministic seven-fold whole-scenario allocation holds each scenario out once for test and once for validation, with five training groups in each fold. Added tests for disjointness, complete scenario coverage, archive pinning and positive-only label boundaries.
- This is a pre-registration/design artifact only. SynthChain remains NOT_ADMITTED for supervised detection; no adapter, graph-versus-tabular run, FPR or specificity result is claimed. Unmatched records remain unknown and unresolved IOC references remain excluded from the primary positive-only metric.
- Reconciled R4 documentation: PR #319 now supplies the PostgreSQL LIVE JWT/role/tenant control plane, persisted evidence/snapshot binding, separate authenticated stager/reviewer subjects, transactional audit and rollback. The TQH-C2 detector still shows no adaptation lift; TTA remains disconnected from scoring until checkpoint/normalization and independent efficacy gates pass.


## 2026-12-27 — PR #323 merge and expanded LIVE mixed-load acceptance

- PR #323 was squash-merged at `4b35f0fb44e15bf63c1e3350287820254217b20d` after its exact head `6ab6e57b45a30a52d2a22abcfbaf345744d8067b` passed 14/14 check-runs across eight workflows.
- The expanded 600.001-second single-host LIVE Compose benchmark passed: 9,599 accepted writes, zero dropped iterations, zero failed requests, zero transient retries, 1,950 overview reads, 100% k6 checks, p95 20.856 ms and p99 45.149 ms. Worker restart occurred during the burst at 300 seconds; all 9,599 acknowledged writes persisted exactly once and the measured backlog drained in 0.0061 seconds.
- The load used 300 unique short-lived per-VU JWTs and 150-VU ceilings for each k6 scenario. DEMO/LIVE Compose, three-broker HA, Keycloak OIDC/RBAC, clean clone, CPU tests, security/dependency audits, CISA KEV compatibility and deterministic verifier ablation passed on the exact PR head.
- Evidence: [workflow run #52073950361](https://github.com/Shrulex/chain2wire-soc/actions/runs/52073950361), artifact `dual-runtime-live-compose-evidence`. It is ephemeral single-host CI evidence, not a production SLO or multi-host DR claim.
- Research verdict unchanged: SynthChain v4 remains NOT_ADMITTED for supervised detection; R1 efficacy not established; R2 awaits independent groups and blinded human adjudication; R3 negative ICJ result retained; R4 no TTA detection lift. Production remains NO-GO pending independent external acceptance.


## 2026-12-27 — LIVE request-path hardening and repeatable zero-error load

- A PR #324 LIVE mixed-load attempt was not accepted: 17 transient EOFs out of 11,568 HTTP attempts (0.147%) exceeded the existing failure-rate threshold. The 17 writes were recovered by retry, but the run was correctly failed and retained as negative evidence.
- Root cause review found synchronous PostgreSQL/S3/Kafka work executing inside an async FastAPI/ASGI route. The route now reads the request body asynchronously and moves blocking processing into Starlette's thread pool. A concurrency regression test blocks the publisher while asserting `/healthz` remains responsive. The LIVE Uvicorn keep-alive window is 30 seconds to accommodate the per-VU steady-arrival profile. No load, retry, failure-rate, dropped-iteration or latency threshold was relaxed.
- Exact PR head `355ee32e616c2e6048a0251d988aec9bc1b26a7b`, workflow [#52078862711](https://github.com/Shrulex/chain2wire-soc/actions/runs/52078862711): 600.023 seconds, 9,600 accepted writes, zero dropped iterations, zero failed requests, zero retries, 1,951 reads, 100% checks, p95 22.758 ms, p99 128.839 ms, maximum 322.010 ms. Worker restart during burst at 300 seconds; 9,600/9,600 acknowledged writes persisted exactly once; worker quarantine delta 0; backlog drain 0.0091 seconds.
- This is single-host ephemeral CI evidence, not production SLO or multi-host DR proof. PR #324 also corrected the release gate: all 15 required acceptance workflows now trigger on every main push, and `tests/test_release_gate_workflows.py` guards the workflow subscriptions and trigger contract.


## 2026-12-30 — RC.6 exact-main closeout and expanded Bastet rerun

- Main SHA `2823365c86286cc82954810e1c6417d8bda8bf0b` passed all 15 required push-triggered acceptance workflows. Release gate run `52713606587` created annotated tag `v1.0.0-rc.6` at this exact SHA and published the prerelease; open PR count was zero at the gate.
- Bastet run `52706704902` completed successfully and uploaded artifact `18225426227` (ZIP SHA-256 `35f6ec387eee708ccc7959be173ef976dd37864ec720320e286a9ec83444cdae`). Report SHA-256 `b248c188e60848e6aff9d083be0c4496ae95d5f889ce1377923aab3a18cf0078`.
- Four-fold repository-disjoint results remain negative: TF-IDF Macro-F1 0.2815467 (95% CI 0.2290640–0.3392886); text-only Qwen 0.5B 0.0895319 (0.0484094–0.1299752); calibrated ICJ 0.0000000 (0–0), 0% coverage, 100% human review and 166/166 abstentions. Raw Judge forward/reverse order Macro-F1 is 0.0707885/0.1146502; 50/166 (30.12%) predictions are order-stable.
- Dataset remains 572 tagged rows versus 849 paper-reported annotations and no row-level reviewer identity/status. This is taxonomy classification, not end-to-end SOC incident triage.
- R1/R2 and production external blockers remain unchanged. The four-case deterministic verifier artifact is a mechanism/integration test reusing two base Forge and two base package executions; it is not independent accuracy evidence. TTA shows no detection lift and remains quarantined. No positive central-hypothesis claim is made.


## 2027-01-02 — exact-main graph ablations, M6 reproduction and R4 revalidation

- **M6 synthetic:** main `b5b215f02df3486af704369d40ba4e5261da12ab`, [workflow #53190235218](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235218), artifact #18421891267. Fixture, results and summary content hashes match the previous exact-main run; mechanism/regression only.
- **TQH-C2 GraphSAGE node-feature ablations:** primary stage on main `baf1fa26040ddc7b8b854052aaaeb495173c4db2`, [workflow #53189280254](https://github.com/Shrulex/chain2wire-soc/actions/runs/53189280254), artifact #18421361733. Full GraphSAGE and four feature-family ablations trained across seeds 42/43/44. Matched logistic F1 0.9761; matched HGB F1 0.9554; GraphSAGE F1 0.9652/0.9640/0.9882. Paired bootstrap intervals are seed-sensitive; no stable graph advantage. Overall workflow failed in the downstream CESNET consumer because the full checkpoint filename changed; PR #386 restored the stable filename, and post-fix exact-main rerun #53190235071 is in progress.
- **R4 TTA:** main `b5b215f0`, [workflow #53190235138](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235138), artifact #18422326896. Reproduced recall 2.2912%, FPR 1.3384%, precision 26.01%, F1 0.0421. Forced-poisoning confidence-only path accepted 100 malicious updates; durable quarantine committed zero after rollback; trusted feedback accepted zero. TTA remains disabled.
- **R1/R2:** crosswalk request and custodian intake package prepared; no external crosswalk, independent reviewer decisions, independent execution groups or custodian attestation received. Dataset admission and independent accuracy claims remain blocked.


## 2027-01-02 — live main, release gate and academic closeout reconciliation

- **Repository:** `Shrulex/chain2wire-soc`. Live main resolved to `ec02b28eb751a10737966e71e48b36063e408dd2`, merge commit of PR #387. PR #388 remains the only open PR. Its updated head is `3f953c96a99a88e7abe1a862a0e3c101e5b0f22a`; three path-triggered checks (live catalog, deterministic synthetic ablation, evidence integrity) were in progress at the last observation. There were no PR review submissions/comments. Main branch protection and rulesets are disabled.
- **Exact-main push workflow snapshot:** 17 runs, all attached to `ec02b28eb751a10737966e71e48b36063e408dd2`; 14 successful, 3 in progress (GraphSAGE #53199098856, Bastet/ICJ #53199098722, Dual-runtime Compose #53199098857), zero pending and zero failed. Do not attribute the earlier 16/16 baseline to this commit.
- **Release:** RC.7 remains at target `9cb2db493f14fdb93ff1a53d33a380693114c9b9`, unsigned and `immutable=false`. Gate #53199421900 waited for Dual-runtime Compose and skipped publication. No RC.8.
- **PostgreSQL TTA quarantine:** PR #319 merged. Real PostgreSQL TTA workflow #51993649144 passed on its exact PR head and post-merge main run #52066778928 passed; tests exercise JWT principal/tenant/role, persisted drift evidence, distinct reviewer, locking, stale version, rollback, restart and audit hash-chain transaction. This does not validate TTA detection efficacy.
- **R4:** latest exact-main #53199098633 passed; artifact ZIP sha256 `61214f27774297dce86fbdac3762b41617ef1a06373362ac8e96b7fa03fd5fae`. Held-out attack recall 2.2912%, FPR 1.3384%, precision 26.0116%, F1 0.0421. Frozen/gated/quarantine-only metrics identical; confidence-only poisoning accepted 100/9,820 malicious updates; durable quarantine committed zero. Keep TTA disabled.
- **M6:** exact-main #53199098719 passed; ZIP sha256 `3034bc57485fb2e97bcab0e0a620f724cd26ae205062dbe7dba0b6b3b05b9337`; embedded manifest binds to `ec02b28eb751a10737966e71e48b36063e408dd2`, fixture hash `a838da1fab7582fb642d7f52155c871a8d6233e2c653625e6a7a852664af782e`, results hash `36e953bc3263f3ec41eb438cbc7bac4852204091812ec64aae363be20199d255`, summary hash `48615fa6423736d565cabea52fb3f13c69008630d687a88441d986554f88a5b0`. Synthetic-only.
- **R1/R2:** publisher request and independent custodian protocol remain prepared but no request was sent, crosswalk returned, independent groups/reviewer labels/adjudication or attestation received. R1 NOT_ADMITTED; R2 BLOCKED_EXTERNAL.
- **R3 and GraphSAGE:** preserve prior negative ICJ (TF-IDF outperforms tested text-only Qwen and ICJ; ICJ zero coverage/100% human review) and seed-sensitive graph-vs-tabular comparison. New exact-main runs #53199098722 and #53199098856 were still running; no new results claimed.
- **Production:** C1/C2/C3/C5/C6 BLOCKED_EXTERNAL; C4 PARTIAL/BLOCKED_EXTERNAL; LIVE remains NO-GO.


## 2027-01-02 — exact-main GraphSAGE checkpoint/ablation evaluation completed

- **PR #384:** merged node-feature-family ablations, merge `baf1fa26040ddc7b8b854052aaaeb495173c4db2`. **PR #386:** restored the established full-checkpoint filename for the downstream CESNET evaluator, merge `b5b215f02df3486af704369d40ba4e5261da12ab`.
- **Exact main SHA:** `ec02b28eb751a10737966e71e48b36063e408dd2`; GraphSAGE workflow [#53199098856](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098856) passed, including downstream CESNET evaluator.
- **Artifact:** [#18426325640](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098856/artifacts/18426325640), ZIP SHA-256 `2db60b5c4fb316769faebe2de2b79ec19a6e615479bcff35e301aeeae30bf136`; report JSON SHA-256 `2b46dca05eeabfac47a047a9c92bd8349edbffbb595a871c70227e9156f072a1`. All 15 checkpoints verified against manifest.
- **Results:** GraphSAGE F1 seeds 42/43/44 = 0.96524/0.96399/0.98816; matched logistic 0.97606; matched HGB 0.95543. Paired 12-capture, 20k bootstrap intervals show GraphSAGE underperforms logistic for seed43, exceeds for seed44, is inconclusive for seed42; all HGB intervals cross zero. Feature-family ablation directions also vary by seed.
- **CESNET:** 80,013 known-service benign flows, no attack labels. Frozen GraphSAGE FPR 78.8984%; temporal-calibrated 4.8193% vs edge-logistic 4.8143%. Attack recall not estimable.
- **Decision:** prior checkpoint-compatibility orchestration defect is fixed and exact-main run is complete. Graph superiority is not supported robustly. This endpoint-flow graph is not the cross-layer PR/build/container provenance graph. R1/R2 remain external blockers.


## 2027-01-02 — later main-workflow poll after GraphSAGE/Compose completion

- Main remained `ec02b28eb751a10737966e71e48b36063e408dd2`; 16/17 push-triggered workflows were successful and Bastet/ICJ #53199098722 remained in progress. GraphSAGE #53199098856 and Dual-runtime Compose #53199098857 completed successfully. No main-push failure or pending workflow was observed.
- Latest release gate [#53200926984](https://github.com/Shrulex/chain2wire-soc/actions/runs/53200926984) returned WAITING on the still-running Bastet/ICJ workflow; publication step skipped; no RC.8.
- PR #388 current head `c40748975ee4940e7c09a52b298cdf0d79093ccc`; its new-head PR checks must complete before merge. The PR remains documentation-only and has no independent review submission; branch protection/rulesets remain disabled.


## 2027-01-02 — academic citation and graph-ablation reconciliation

- Added a report abstract/problem statement and an explicit numbered bibliography; expanded manuscript references to cite CAM-LDS, THEIA/Theseus, TQH-C2, CESNET-QUIC22, SynthChain and the original GraphSAGE paper. Bibliographic identities were cross-checked against the publisher/dataset records and DOI metadata; dataset rights remain governed by the repository manifest and component-level terms.
- Added the complete 12-row node-feature-family ablation result (four removed feature families × three seeds), using paired 20,000-replicate bootstrap intervals over the same 12 Testbed D capture groups. The feature-removal effects change direction across seeds; no stable causal feature importance claim is made.
- Updated the ledger to describe PR #388's head SHA as a time-stamped snapshot rather than claiming it remains the current head after further documentation commits.


## 2027-01-02 — R3 exact-main Bastet/ICJ evaluation completed

The exact-main Bastet/ICJ run [#53199098722](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098722) completed successfully on `ec02b28eb751a10737966e71e48b36063e408dd2`. Artifact [#18426638122](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098722/artifacts/18426638122) has SHA-256 `8fc273fb64069bd62ad224ff0e45148cead46532b5111da38459f4fd8b61227a`. The available CC BY-NC 4.0 Bastet export has 572 tagged rows versus 849 annotations described in the paper; the evaluated set is 166 single-tag examples across 42 repository groups. A predeclared order-stability/selective-precision gate failed in all four folds and abstained on all 166 held-out examples (0% coverage, 100% human review, all-example Macro-F1 0.000). TF-IDF Macro-F1 was 0.28155 (group-bootstrap CI 0.22906–0.33929); text-only Qwen 0.08953 (0.04841–0.12998). In 20,000 paired repository-group bootstrap resamples, ICJ-minus-TF-IDF Δ was −0.27973 (95% CI −0.33875 to −0.23132); ICJ-minus-Qwen Δ was −0.09078 (−0.13710 to −0.04983). This is a negative vulnerability-taxonomy result, not SOC incident-triage ground truth.
