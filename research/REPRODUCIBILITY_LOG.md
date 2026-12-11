# Reproducibility and engineering validation log

This log records exact software/CI evidence separately from research benchmark results.

## 2026-12-10 — Full-stack read-only demo smoke test

- **GitHub Actions:** [PR validation run #150](https://github.com/Shrulex/chain2wire-soc/actions/runs/48528838719) and [post-merge main run #151](https://github.com/Shrulex/chain2wire-soc/actions/runs/48529049668) (both passed).
- **Tested commit:** `f26e36b2e1b521a20d973ce26036c1a4e957ce42` (PR #35 head; subsequently squash-merged to main as `fe69b3adf2c6052eb5e97e464b3eed21b12afa82`).
- **Python suite:** 268 passed, 7 skipped.
- **M8 synthetic end-to-end fixture:** 8 scenarios passed, 0 failed.
- **Dashboard:** Next.js production build succeeded.
- **Live process integration:** CI started FastAPI on loopback with `SOC_READ_ONLY=true`, `SOC_DEMO_MODE=true`, then started the production Next.js server with the backend URL configured. The same HTTP verifier used for Render ran against both processes.
- **HTTP verification:** API health, 8-scenario/7-incident seed summary, all three dispositions, incident list, incident detail, SARIF 2.1.0, dashboard health, dashboard incident list/detail, and four HTTP 405 mutation-boundary probes passed.
- **Artifact:** `full-stack-read-only-smoke`, GitHub Actions artifact ID `16395383704`, 511 bytes. The verifier JSON was uploaded with the run.
- **Evidence class:** R + S (repository and synthetic mechanism evidence). It is not L (live Render evidence), D (public dataset evidence), or H (human-adjudicated real incident evidence).
- **Lifecycle follow-up:** PR #36 replaced deprecated FastAPI startup hooks with a lifespan context manager; [PR CI run #152](https://github.com/Shrulex/chain2wire-soc/actions/runs/48529127430) and post-merge main run #153 both passed. The post-merge main validation [run #153](https://github.com/Shrulex/chain2wire-soc/actions/runs/48529363212) completed successfully on main commit `255dae7d339388be843e6f7b136bd56271ec685a`.
- **Limits:** both processes ran on a GitHub-hosted runner over loopback; no external internet-facing deployment, persistence, authentication, production telemetry, or real attack detection was tested.

## 2026-12-10 — Render two-service deployment (live, free-plan evidence)

- **Blueprint:** `exs-dcd8qfrrjlhs73805l00` (`Chain2Wire SOC Free Research Demo`), `autoSync=false`; manual sync approval is required for Blueprint changes. Services use GitHub `checksPass` auto-deploy after successful repository checks.
- **API service:** `chain2wire-soc-api-y299`, service ID `srv-dcd9udbl550s73cnj040`, configured plan `free`, Singapore, one instance. Public URL: https://chain2wire-soc-api-y299.onrender.com
- **Dashboard service:** `chain2wire-soc-dashboard-y299`, service ID `srv-dcd9ut3l550s73cnl4mg`, configured plan `free`, Singapore, one instance. Public URL: https://chain2wire-soc-dashboard-y299.onrender.com
- **Deployed commit:** `ecb462acafa66265745c5d4bce71d81b29b36b6d` (PR #39 squash merge; M4 integration changes).
- **API deployment:** `dep-dcdaftff3r2c7399l9i0`, build succeeded and deployment reached `live` at `2026-12-10T12:53:56Z`. Render logs show repeated `GET /healthz` responses with HTTP 200.
- **Dashboard deployment:** `dep-dcdaftff3r2c7399l9f0`, build succeeded and deployment reached `live` at `2026-12-10T12:53:46Z`. Next.js production build completed; server reported `Ready` and Render reported `Your service is live`. Configured health check is `/api/health`.
- **Build correction:** the first dashboard build failed because Render's production environment omitted TypeScript packages declared in `devDependencies`. PR #37 changed the build command to `npm install --include=dev --no-audit --no-fund && npm run build`, added a Blueprint regression assertion, and documented the issue. The corrected Render build succeeded.
- **Repository CI:** [post-merge main run #162](https://github.com/Shrulex/chain2wire-soc/actions/runs/48555628053) passed on the deployed commit. The corresponding PR run [#155](https://github.com/Shrulex/chain2wire-soc/actions/runs/48549734454) also passed, including CPU/mock/Tree-sitter tests, synthetic M7-E3 drift smoke, M8 synthetic SOC demo, M6 deterministic ablations, Next.js production build, and full-stack HTTP smoke.
- **Safety configuration:** API uses `SOC_READ_ONLY=true`, `SOC_DEMO_MODE=true`, and SQLite at `/tmp/chain2wire-soc.sqlite3`; dashboard's `SOC_API_BASE_URL` is wired from the API's Render external URL. The app serves fixed synthetic demo records only. Render reports exactly two Chain2Wire services; no Postgres or Key Value instances exist in the workspace.
- **Public hosted route verification:** [GitHub Actions live-verification run #3](https://github.com/Shrulex/chain2wire-soc/actions/runs/48556094927) completed successfully on 2026-12-10 from the dedicated `verification/render-live-smoke` branch. All 11 external HTTP checks passed: API health, incident list, incident detail and SARIF; dashboard health, incident list and detail; plus four read-only POST probes returning HTTP 405. The verifier confirmed 8 synthetic scenarios, 7 incidents and all three dispositions (`ESCALATE_BLOCK`, `NEEDS_HUMAN`, `DISMISS_FP`). The original JSON report is archived at `research/evidence/render-live-verification-2026-12-10.json`, SHA-256 `55296f7485b6dd57e04390c652cd6224e164b6d78bcec2b0bf81c9c6e14484ce`. GitHub Actions artifact ID `16409483658` (ZIP SHA-256 `af914cb6da3949508f40ff8cb50ed040b068e47194b6fff848e5c81c092df92a`, 30-day retention at creation). The JSON report SHA-256 remains `55296f7485b6dd57e04390c652cd6224e164b6d78bcec2b0bf81c9c6e14484ce`. The JSON report SHA-256 remains `55296f7485b6dd57e04390c652cd6224e164b6d78bcec2b0bf81c9c6e14484ce`.
- **Limits of live evidence:** this proves the deployed read-only synthetic demo routes and mutation boundaries, not real attack detection, production telemetry ingestion, authenticated access, persistent storage, or adversarial sandbox isolation. Render Free services use ephemeral storage and may cold-start; no availability/SLA claim is made.
- **Evidence class:** R + S for code and synthetic behavior; L for both live services, successful builds, deployment state and Render health checks. No D-class rights-cleared public dataset or H-class human-adjudicated real incident evidence is established by this deployment.
- **Cost boundary:** both services are configured `plan=free`; user confirmed no payment method is attached. No payment method, paid plan, paid service, database, persistent disk, LLM API, or auto-sync was added. Two free web services consume included workspace free usage; monitor quotas. With no payment method, do not add one, and stay within free allowances. No zero-cost guarantee beyond Render's configured free plan and the confirmed no-card state is asserted.

## 2026-12-10 — M4 Docker/strace and Foundry hosted integration

- **Docker run:** [M4 Docker sandbox smoke #21](https://github.com/Shrulex/chain2wire-soc/actions/runs/48554421499), passed; 20 tests passed in 12.77 seconds.
- **Docker artifact:** ID `16411050040`; ZIP SHA-256 `587af40519850aa9a4add70db98fdf3a751d27689a711019b1c411e02cb75109`.
- **Docker fixture outcomes:** benign `NO_EXPLOIT`; external connection attempt `NO_EXPLOIT` with no successful connection; sinkhole connect-only `NO_EXPLOIT` with independently observed TCP accept and 0 bytes; sinkhole upload `PASS_EXPLOIT` with 39 bytes and SHA-256 `3c72bbfacb12d2a8c9c68334fd7a037b9ad178ca22b875bfd77c0698c2876da2`; timeout `TIMEOUT`.
- **Docker evidence correction:** strace records are streamed to Docker logs and captured before container removal because tmpfs contents do not persist after container exit. A connect result of `EINPROGRESS` is not called successful unless sinkhole-side accept evidence corroborates it. Docker DNS `127.0.0.11:53` and AF_UNIX IPC are excluded from app endpoint summaries. Harness version is `docker-package-verifier-0.1.1`.
- **Foundry run:** [M4 Foundry verification #6](https://github.com/Shrulex/chain2wire-soc/actions/runs/48554343795), passed; 10 tests passed in 0.67 seconds.
- **Foundry artifact:** ID `16410276125`; ZIP SHA-256 `72e0d57777eb5fd22959ea4c22e1ef8e4b55d989ed05dc6cfe482a25e4a695ea`.
- **Foundry fixture outcomes:** vulnerable reentrancy vault `PASS_EXPLOIT`, owner balance 2 ETH → 1 ETH; patched vault `NO_EXPLOIT`, owner balance 2 ETH → 2 ETH. Local EVM only; no remote RPC or transaction broadcast.
- **Archived machine-readable evidence:** `research/evidence/m4-integration-2026-12-10.json` records run IDs, artifact IDs/hashes and exact synthetic outcomes.
- **Evidence class:** R + S + L for actual ephemeral hosted execution of fixed repository-owned fixtures. This is not evidence of arbitrary hostile-code isolation, container escape resistance, real-world detection accuracy, or a broad smart-contract security result.


## 2026-12-10 — Public Render read-only verification run #4

- **Workflow:** [Render live read-only smoke #4](https://github.com/Shrulex/chain2wire-soc/actions/runs/48566233611), branch `verification/render-live-smoke`, deployed main commit `7d9b0db3e86d29fe9ec591265fac5c44b7e91b85`.
- **Result:** 13/13 checks passed against the actual public Render API and dashboard.
- **Nine GETs** returned HTTP 200, including the new standalone API flow-drift feed and the same-origin dashboard proxy. **Four negative POST probes** returned HTTP 405; no valid mutation was sent.
- Seed summary: eight synthetic scenarios, seven incidents, and the three expected dispositions. The flow-drift-only record is returned by telemetry but is not in any incident record set and does not create an incident.
- **Exact report:** `research/evidence/render-live-verification-2026-12-10-run4.json`, SHA-256 `bc71788dc9a1faee739f895ecfb42e652913065bd4f26852194218a6ad5233fa`.
- **GitHub artifact:** ID `16414634105`, `render-live-readonly-verification.zip`, 552 bytes; ZIP SHA-256 `2c705122c75248c5366c50265e9e79edbefd27ae8597cfd36761e9317574f5c9`; retention expiry `2027-01-09T14:18:59Z`.
- **Evidence class:** L (live HTTP route and read-only boundary checks) over S (fixed synthetic demo records). This is not real-world detection-performance evidence, production authentication validation, durable-storage validation, or arbitrary hostile-code isolation evidence.


## 2026-12-10 — Public Render read-only verification run #5

- **Workflow:** [Render live read-only smoke #5](https://github.com/Shrulex/chain2wire-soc/actions/runs/48567316812), branch `verification/render-live-smoke`; application code under test was main commit `7d9b0db3e86d29fe9ec591265fac5c44b7e91b85`.
- **Result:** **16/16 checks passed** against the live public Render API and dashboard.
- **Twelve GETs** returned HTTP 200: API health, incident list/detail, SARIF, standalone flow-drift telemetry, dashboard health, incident list/detail, dashboard flow-drift proxy, and the three rendered pages (`/provenance`, `/verification`, `/telemetry`). **Four negative POST probes** returned HTTP 405; no valid mutation was sent.
- Seed summary: eight synthetic scenarios and seven incidents, with dispositions `DISMISS_FP`, `ESCALATE_BLOCK`, and `NEEDS_HUMAN`. The drift-only observation is publicly visible in telemetry and remains outside the incident record sets.
- **Exact report:** `research/evidence/render-live-verification-2026-12-10-run5.json`, SHA-256 `1f0ad9be729831076ea20938c6b798f68901f9dbf1319dc60542d5b7c9808b23`.
- **GitHub artifact:** ID `16414174048`, `render-live-readonly-verification-16-checks.zip`, 578 bytes; ZIP SHA-256 `90bc890e3f6f766eca81d7aa9a92bb66c5d88216e2c133d19dbdcf90b56f8bed`; retention expiry `2027-01-09T14:24:20Z`.
- **Evidence class:** L (live HTTP route/page and read-only boundary checks) over S (fixed synthetic demo records). This is not real-world detection-performance evidence, production authentication validation, persistent-storage validation, or arbitrary hostile-code isolation evidence.

## 2026-12-10 — Dataset admission and source metadata review

- **Research branch:** `research/ieee-base-paper-and-study-plan`; admission register added at `research/DATASET_ADMISSION_REGISTER.md` and linked from `research/README.md`.
- **Dataset manifest:** `docs/research/DATASET_MANIFEST.md` advanced to version 0.4.0. This is a documentation/governance update only; no import, parser run, model training or data acquisition occurred.
- **DIVE:** publisher article and accessible full text were reviewed. It describes 22,330 Ethereum contracts, eight DASP categories, and multi-tool Power-based labels with post-hoc filtering. The paper states CC BY 4.0 for the dataset and separately CC BY-NC 4.0 for the framework. Zenodo record metadata/file checksums could not be independently retrieved in this pass; exact immutable record version, files, byte sizes and publisher checksums remain an open gate. A secondary index lists Version 3 but is not treated as authoritative pinning.
- **DIVE source evidence:** article Table 6 describes the raw, preprocessed and labels archives plus feature-list and EDA/profile artefacts. No archive was downloaded and no local SHA-256 exists.
- **Datadog malicious package dataset:** repository metadata, README and LICENSE were read through GitHub on 2026-12-10. Snapshot pinned to `47c157f75cbfbf048ba309700196b6c7520fcba0` (committed 2026-12-10T09:22:06Z). README reports 29,847 malicious software packages across npm, PyPI, IDE extensions and AI Skills; this remains a repository-reported count, not an independently recounted sample total. README says every package was manually triaged, most were detected by GuardDog, and warns of selection bias and original third-party package licences.
- **Other candidates:** SCRUBD, ReentrancyStudy-Data, SmartBugs and CESNET-QUIC22 retain the status and limitations in their individual audits. ReentrancyStudy-Data is not approved as the primary benchmark; SCRUBD lacks a blanket dataset licence; CESNET-QUIC22 rights remain unresolved.
- **Admission result:** no external dataset admitted; no source archive, malware sample, traffic capture or model checkpoint acquired; no external-data training or public benchmark metric produced.
- **Evidence class:** P (paper/repository-reported metadata) and R (research documentation). This is not D (acquired dataset/hash/split evidence), L (live service evidence), or H (independent label/licence adjudication).
- **Cost and safety:** no paid compute, API, trial, dataset acquisition or billing change. No archive or malware sample downloaded or executed.

## 2026-12-10 — Synthetic cross-source correlation stress (seed 42)

- **Research branch / tested commit:** `research/ieee-base-paper-and-study-plan`, `87b841cc2a2839325ea923a72af2b92e0bb83e2c`.
- **Workflow:** [Research Correlation Stress run](https://github.com/Shrulex/chain2wire-soc/actions/runs/48591679618), run ID `48591679618`, completed successfully.
- **Unit tests:** 13 passed, 0 failed. The default run generated 1,600 oracle-labelled pairs across 100 synthetic groups, balanced as 800 linked and 800 unrelated.
- **Configuration:** seed 42; tuple-plus-time window 30 seconds. This is an explicit synthetic parameter, not a reproduction of CrossHound's dataset-specific temporal thresholds.
- **Exact pair set:** `pairs.jsonl`, 1,949,601 bytes, SHA-256 `cc350937f068b42a58a27bd48ead9ab332f1494f64f6282b454a4aa39ae40c48`.
- **Results file:** `results.json`, 962,293 bytes, SHA-256 `1687159316d52ced7e20a35c640fc9843e122d2b477e932f5943d2822be25faa`.
- **Summary:** `summary.md`, 1,258 bytes, SHA-256 `369d9fecfea825cba45067dfdea506d1e6bc22f83aa22f4d024cd01d9410fae4`.
- **GitHub artifact:** ID `16427176399`, `synthetic-correlation-stress-seed42`, 108,642-byte ZIP, SHA-256 `ff2a138d1c2c1620d01a6afb0f3793780453ab9d01caf7c8555d0b1b7ca475ff`, retention until `2027-01-09T16:21:27Z`.

| Comparator | TP | FP | FN | TN | Precision | Recall | F1 | False-link rate | Missed-link rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Explicit IDs / exact evidence refs | 700 | 200 | 100 | 600 | 0.778 | 0.875 | 0.824 | 0.250 | 0.125 |
| Tuple only | 600 | 500 | 200 | 300 | 0.545 | 0.750 | 0.632 | 0.625 | 0.250 |
| Tuple + 30-second window | 400 | 200 | 400 | 600 | 0.667 | 0.500 | 0.571 | 0.250 | 0.500 |
| Scenario-only negative control | 800 | 800 | 0 | 0 | 0.500 | 1.000 | 0.667 | 1.000 | 0.000 |
| Timestamp-only negative control | 600 | 500 | 200 | 300 | 0.545 | 0.750 | 0.632 | 0.625 | 0.250 |

- **Per-condition findings:** explicit matching retained all 100 NAT-rewritten, clock-skewed, delayed, partial-ID, evidence-reference and tuple-unavailable positive cases, but missed all 100 missing-lineage cases. The tuple-time window missed all clock-skewed and delayed positive cases. Tuple-only created 100 false links for each of the far endpoint-reuse and unrelated repeated-tuple cases.
- **Current explicit-rule weakness:** because the implemented comparator accepts any one equal non-empty identifier, it created 100 false links in the `reused_container_id_unrelated` condition and 100 in `shared_commit_distinct_build_unrelated`. This is a synthetic threat case, but it exposes a real policy design question: a shared commit can identify common source while not proving that two observations belong to the same build/container execution. Review identifier scope, uniqueness and conflicting-lineage handling before relying on a single-key OR rule.
- **Important nuance:** timestamp-only and tuple-only have coincidentally identical aggregate metrics in this balanced matrix, but different per-condition errors. The per-condition output is retained for that reason.
- **Evidence classification:** S + R (synthetic oracle mechanism and repository/CI evidence). Not D (external dataset evidence), H (human-adjudicated labels), real-world detection performance, operational SOC precision, or an analyst study.
- **Scope/cost:** production correlator and `main` were not changed; no external data or malware was downloaded/executed; no paid compute/API or billing change.
- **Machine-readable evidence record:** `research/evidence/correlation-stress-2026-12-10-seed42.json`.


## 2026-12-10 — Build/container conflict-aware correlation stress (v0.2.0, seed 42)

- **Research branch / tested commit:** `research/ieee-base-paper-and-study-plan`, `8a61e54b8838e4a617da5f4670c399bb9f88efc5`.
- **Implementation commit:** `cae21693ead36397c0b4516ce189b115dbec4dd8` added the comparator and adversarial fixtures; `8a61e54` corrected the report-count assertion from 16 to 20 cases before the successful run.
- **Workflow:** [Research Correlation Stress run #11](https://github.com/Shrulex/chain2wire-soc/actions/runs/48598149423), run ID `48598149423`, completed successfully.
- **Unit tests:** **17 passed, 0 failed**. The default seed-42 experiment generated **2,000 pairs** across 100 synthetic groups, balanced as 1,000 linked and 1,000 unrelated.
- **Configuration:** runner `correlation-stress-0.2.0`; seed 42; 30-second tuple-time window (synthetic parameter only).
- **Pair dataset:** `pairs.jsonl`, 2,433,339 bytes, SHA-256 `8927c0431fcfb08f86883cb67e08de99f0e169287db8015a623a8be37409b207`.
- **Results:** `results.json`, 1,570,981 bytes, SHA-256 `d6ea5cfc9c607efbae085d77e6fadc005a67464d156f01bbedbb381f9e0a1827`.
- **Summary:** `summary.md`, 1,582 bytes, SHA-256 `dfd70ef3a697b951e3bbed6c5a068acbf38895e297173f27e889144bf7e4c283`.
- **GitHub artifact:** ID `16427489862`, `synthetic-correlation-stress-seed42`, 141,095-byte ZIP, SHA-256 `2c9f3777b2a4f4c67554067fb48780e6f81c10fb84288d78c0c26e6edeb68a34`, retention until `2027-01-09T16:52:24Z`. [Open the artifact](https://github.com/Shrulex/chain2wire-soc/actions/runs/48598149423/artifacts/16427489862).
 
| Comparator | TP | FP | FN | TN | Precision | Recall | F1 | False-link rate | Missed-link rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Current explicit OR rule | 900 | 400 | 100 | 600 | 0.692 | 0.900 | 0.783 | 0.400 | 0.100 |
| Build/container conflict-aware (research only) | 900 | 0 | 100 | 1,000 | 1.000 | 0.900 | 0.947 | 0.000 | 0.100 |
| Tuple only | 800 | 500 | 200 | 500 | 0.615 | 0.800 | 0.696 | 0.500 | 0.200 |
| Tuple + 30-second window | 600 | 200 | 400 | 800 | 0.750 | 0.600 | 0.667 | 0.200 | 0.400 |
| Scenario-only negative control | 1,000 | 1,000 | 0 | 0 | 0.500 | 1.000 | 0.667 | 1.000 | 0.000 |
| Timestamp-only negative control | 800 | 700 | 200 | 300 | 0.533 | 0.800 | 0.640 | 0.700 | 0.200 |

- **Per-condition findings:** the strict comparator linked all 100 examples in each of the nine positive conditions with shared build/container lineage or non-conflicting exact evidence reference, and rejected all four weak/reused/conflicting-identity negative conditions. It missed all 100 `missing_lineage_linked` cases, where no explicit identifier or evidence reference exists.
- **Adversarial false links in current OR rule:** 100/100 each for `reused_container_id_unrelated`, `shared_commit_distinct_build_unrelated`, `shared_build_distinct_container_unrelated`, and `shared_evidence_conflicting_strong_ids_unrelated`. The conflict-aware comparator rejected each because a strong build/container field present on both sides contradicted.
- **Partial metadata:** exact shared build-only or container-only IDs linked when the other strong field was absent on both sides; missing metadata by itself was not treated as a conflict. The revised `partial_ids_linked` fixture now omits PR and commit fields on both sides rather than using different values.
- **Interpretation:** on this designed matrix only, the build/container comparator had no false links (FPR 0.000) and 0.900 recall. Missing lineage remains a false negative and should be unresolved / human review; it must not be patched with scenario, timestamp or tuple-only causal edges.
- **Evidence class:** S + R (synthetic oracle mechanism and repository/CI evidence). Not D (external dataset evidence), H (human-adjudicated labels), real-world detection performance, operational SOC precision, a calibrated probability or an analyst study.
- **Production / cost boundary:** `services/soc/correlator.py`, APIs, dashboard, `main` and Render services were not changed. No external data or malware was downloaded/executed; no paid compute/API, billing change, new service or paid resource was used.
- **Machine-readable evidence record:** `research/evidence/correlation-build-container-stress-2026-12-10-seed42.json`.


## 2026-12-10 — Three-state provenance correlation stress (v0.3.0, seed 42)

- **Branch:** `research/ieee-base-paper-and-study-plan`.
- **Tested commit:** `b13b63804a2fe6894248c48983261e2259a9cfeb`.
- **Workflow:** [Research Correlation Stress run #12](https://github.com/Shrulex/chain2wire-soc/actions/runs/48599525566), conclusion success.
- **Tests:** 19 passed, 0 failed.
- **Runner:** `correlation-stress-0.3.0`; seed 42; 100 groups; 24 conditions per group; 2,400 pairs; 1,200 oracle-linked and 1,200 unrelated.
- **Tuple-time window:** 30 seconds, a synthetic comparator parameter, not a CrossHound setting reproduced from the source.
- **Artifact:** ID `16431365855`, `synthetic-correlation-stress-seed42`, 166,496 bytes, SHA-256 `03afda33b40057b87813cc95c126751ba02364384a77b616d3552ee1dd13d64f`, expires `2027-01-09T16:59:12Z`. [Download from the CI run](https://github.com/Shrulex/chain2wire-soc/actions/runs/48599525566/artifacts/16431365855).
- **Exact internal outputs:** `pairs.jsonl` 2,742,977 bytes / SHA-256 `f43b46630b7c4839db8e76c833ff19ffe70a96923dc7ee5eb6c153e950d4fa54`; `results.json` 2,087,182 bytes / SHA-256 `6e6da3ad0391e82d9d447f8212334127eeb1ddd5443af282b469ec5c6a53bc76`; `summary.md` 1,981 bytes / SHA-256 `c5fcd32350fd9afba26b78756efa5f564691211b78aaa042d246479f384b8a70`.
 
| Comparator | TP | FP | FN | TN | Precision | Recall | F1 | False-link rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Current explicit OR rule | 1,100 | 600 | 100 | 600 | 0.647 | 0.917 | 0.759 | 0.500 |
| Strict build/container conflict-aware | 900 | 0 | 300 | 1,200 | 1.000 | 0.750 | 0.857 | 0.000 |
| Conflict-aware + weak PR/commit fallback | 1,100 | 200 | 100 | 1,000 | 0.846 | 0.917 | 0.880 | 0.167 |
| Tuple only | 1,000 | 500 | 200 | 700 | 0.667 | 0.833 | 0.741 | 0.417 |
| Tuple + 30-second window | 800 | 200 | 400 | 1,000 | 0.800 | 0.667 | 0.727 | 0.167 |
| Scenario-only negative control | 1,200 | 1,200 | 0 | 0 | 0.500 | 1.000 | 0.667 | 1.000 |
| Timestamp-only negative control | 1,000 | 900 | 200 | 300 | 0.526 | 0.833 | 0.645 | 0.750 |

- **Three-state disposition:** `VERIFIED_LINK` 900 (900 linked / 0 unrelated); `NEEDS_HUMAN` 1,100 (300 linked / 800 unrelated); `NO_LINK` 400 (0 linked / 400 unrelated). Review candidates are not causal graph edges.
- **Interpretation:** the strict comparator avoids false links in the designed matrix but loses commit-only/PR-only and missing-lineage positives (recall 0.75). Weak fallback restores recall to 0.9167 but produces 200 false links. The triage policy keeps weak-only and ambiguous candidates for review. These are synthetic mechanism metrics only.
- **Production compatibility nuance:** main currently tests commit-only code-to-flow edges and the production event schema has optional build/container fields. A strict rule should not be substituted for the OR policy without introducing explicit edge semantics for source lineage versus execution lineage and validating authenticated producer guarantees.
- **Evidence classification:** S + R (synthetic fixture/oracle and repository/CI). Not external-data D, human-adjudicated H, operational SOC precision, real-world detection, statistical significance or an analyst study.
- **Scope/cost:** no change to `services/soc/correlator.py`, main, live Render services, billing or plans; no external datasets or malware acquired; no paid services or compute.
- **Machine-readable evidence:** `research/evidence/correlation-triage-stress-2026-12-10-seed42.json`.


## 2026-12-10 — Repeat verification of v0.3.0 correlation study

- **Repeat workflow:** [Research Correlation Stress run #15](https://github.com/Shrulex/chain2wire-soc/actions/runs/48615488024), run ID `48615488024`, completed successfully.
- **Repeated commit:** `90c3f88f6a76b1b8eda9be7838cb8025bffe03e4` on `research/ieee-base-paper-and-study-plan`; this re-executed the same v0.3.0 seed-42 runner and 19-test suite.
- **Result:** all 19 tests passed and the 2,400-pair experiment completed; the workflow uploaded the same three deterministic result files. The new ZIP has a different archive hash because it is a newly created archive; the pair/result/summary content hashes remain the v0.3.0 values recorded above.
- **Repeat artifact:** ID `16438500590`, 166,496 bytes, ZIP SHA-256 `5dcab08cd730647ee95606da0560d10b03315d820f85ffc197052b39f2f0d70d`, retention through `2027-01-09T18:22:56Z`.
- **Interpretation:** this is a repeat execution of the same synthetic mechanism code, not an independent sample, new seed, external dataset test or statistical replication. It improves execution reproducibility evidence only.


## 2026-12-10 — Typed provenance relation taxonomy merged and live

- **Merged main commit:** `48c4aae0ec5a4b912c5671199841810593a0ea07`; original review: [PR #46](https://github.com/Shrulex/chain2wire-soc/pull/46).
- **Main CI:** [run 48617580077](https://github.com/Shrulex/chain2wire-soc/actions/runs/48617580077), success; 277 tests passed, 11 skipped, one warning. Dashboard build and local full-stack read-only HTTP smoke steps passed.
- **Implemented change:** optional `relation_type` on existing provenance edges with `source_lineage`, `execution_lineage`, `evidence_reference` and `verifier_binding`. Legacy `relation=explicit_provenance_match` and matching behavior are preserved. This is descriptive edge taxonomy, not producer authentication or a trust-aware disposition.
- **Live Render deployment:** API and dashboard both report the merged commit as live on their existing Free plans. No new services, plans, database, disks, billing methods or paid resources were added.
- **Post-merge public smoke:** [run 48618626651](https://github.com/Shrulex/chain2wire-soc/actions/runs/48618626651), success; **17/17 checks passed**. Thirteen GET routes returned HTTP 200, including the new API provenance relation taxonomy route; four negative POST probes returned HTTP 405. Seed remains eight synthetic scenarios and seven incidents.
- **Artifact:** ID `16439184694`, 592-byte ZIP, SHA-256 `88b142562173e12c977ff1ca878d4a5ce818f5e37c4fbc8235752f40e4d77506`; report JSON 2,018 bytes, SHA-256 `9f46670ab8568e34d2e631dd54355fbe852f68d77c504795472486c239d80135`.
- **Scope/limits:** the relation field labels existing explicit links but does not authenticate producer identities or establish trust/disposition. Live smoke uses synthetic data and is not a real-world detection result. The separate trust-aware classifier remains an unmerged prototype.
- **Evidence classification:** R + L over fixed S demo records. No D (external dataset) or H (human-adjudicated analyst evidence).


## 2026-12-11 — Kafka-to-SOC relay merged; post-merge verification pending

- **PR:** [#48 — typed Kafka-to-SOC relay](https://github.com/Shrulex/chain2wire-soc/pull/48), squash-merged to main as `b3f4b76c0c818b3bffb3f6502baa2555c19225dd`.
- **PR validation:** [GitHub Actions run #201](https://github.com/Shrulex/chain2wire-soc/actions/runs/48730327213) passed **295 tests, 11 optional skips, zero failures**. The eight synthetic M8 scenarios passed; the production dashboard build and full-stack read-only CI smoke also passed.
- **Change:** schema-validating Kafka relay from `pr.events`, `build.events`, `zeek.flows` and `wire.drift` into the SOC evidence API. It commits offsets only after durable API handling or successful metadata-only quarantine, and does not create incidents or triage raw source records.
- **Compatibility fix:** `OffsetAndMetadata` construction now handles Kafka client versions with and without the required `leader_epoch` positional field.
- **Boundary:** live Redpanda runtime validation remains pending; contract tests and Compose configuration tests do not prove a broker/relay deployment has run. The relay is opt-in and local/CI only; it is not deployed to Render.
- **Post-merge status at record time:** main CI run [#202](https://github.com/Shrulex/chain2wire-soc/actions/runs/48730504392) was still in progress. Render service configs were reconfirmed as `plan: free`; the latest inspected live deploy still referenced the preceding main commit. Do not claim the merged commit is live until deployment metadata and an external smoke test confirm it.
- **Cost/scope:** no Render resources, service plans, billing settings, payment methods, external datasets or paid services were changed.


## 2026-12-11 — Post-merge main CI and Render deployment verified

- **Main commit:** `b3f4b76c0c818b3bffb3f6502baa2555c19225dd`, PR #48 squash merge.
- **Post-merge CI:** [main run #202](https://github.com/Shrulex/chain2wire-soc/actions/runs/48730504392) completed successfully: **295 passed, 11 skipped, 1 warning**. The eight synthetic M8 scenarios passed, the Next.js production build succeeded, and the actual API+dashboard processes passed the loopback HTTP read-only smoke test. The optional skips require PyTorch, LangGraph, Foundry or Docker environments and are not counted as passed tests.
- **Render API:** service `srv-dcd9udbl550s73cnj040`, Free plan, live deploy `dep-dcdpnejtqb8s739i2jdg`, commit `b3f4b76c0c818b3bffb3f6502baa2555c19225dd`. Logs at 2026-12-11 06:45 UTC show successful application startup and repeated Render health-check `GET /healthz` responses with HTTP 200.
- **Render dashboard:** service `srv-dcd9ut3l550s73cnl4mg`, Free plan, live deploy `dep-dcdpnejtqb8s739i2jag`, same commit. Logs show Next.js 16.5.0 Ready and Render's live confirmation.
- **External smoke distinction:** the latest recorded external verifier before this deployment passed 16/16 checks on 10 December. It was not rerun after PR #48; the 2026-12-11 deployment is confirmed by Render status/logs and CI, not by a new external 16-check run.
- **Unverified integration:** the merged Kafka relay remains opt-in. No real Redpanda broker/relay runtime exercise has been completed.
- **Cost/scope:** both hosted services remain Free. No payment method, billing plan, paid resource, external dataset, hosted Kafka, persistent store, or paid compute was added.


## 2026-12-11 — Evidence-bounded master manuscript v0.1 created

- **Source:** [research/MASTER_MANUSCRIPT_V0.1.md](https://github.com/Shrulex/chain2wire-soc/blob/research/ieee-base-paper-and-study-plan/research/MASTER_MANUSCRIPT_V0.1.md), 10,007 words, 13 numbered sections and 29 numbered references.
- **Scope:** architecture, threat model, relation semantics, deterministic triage, package/contract verification, synthetic correlation and triage results, deployment status, limitations, ethics, and reproducibility.
- **Evidence links in the manuscript:** correlation workflow #12 and JSON artifact SHA-256 03afda33b40057b87813cc95c126751ba02364384a77b616d3552ee1dd13d64f; M6 workflow #69 and fixture/artifact hashes; Docker workflow #21; Foundry workflow #6; main full-stack CI run #202.
- **Claim boundary:** no external dataset admitted, no trained public model, no real-world detection result, no analyst study, and no arbitrary-code isolation proof. Synthetic results are explicitly identified as researcher-authored mechanism tests.
- **Status:** working Markdown content source only. No Word/PDF/LaTeX export, final IEEE page count, chosen venue, author-contribution form or submission exists yet. Bibliographic metadata/full-text screening remain incomplete for part of the 29-reference dossier.


## 2026-12-11 — Dependency security baseline merged

- **PR:** [#50](https://github.com/Shrulex/chain2wire-soc/pull/50), squash merge commit `3dd3c8b4fbead6bbe6986f995eb08102e94102c5`.
- **Main CI:** [run #209](https://github.com/Shrulex/chain2wire-soc/actions/runs/48735272434) passed on the merge commit after the pytest 9 / setuptools 84.2 upgrades.
- **Security workflow:** [run #5](https://github.com/Shrulex/chain2wire-soc/actions/runs/48735272279) passed. pip-audit reported no known vulnerabilities in installed `[dev,graph,drift,service]`; Bandit completed at `-lll -iii` for `services shared lab eval`; npm audit reported 0 high/critical vulnerabilities.
- **Automation:** Dependabot weekly update configuration added for Python, npm, and GitHub Actions. Update PRs are reviewed individually; no auto-merge enabled. Several open Dependabot PRs are not considered accepted until their own CI and review complete.
- **Known scan gap:** optional heavyweight extras `gnn`, `llm`, `solidity`, and `soc` are not installed by the security job. Dashboard npm audit generates a temporary lockfile because no committed lockfile exists.
- **Deployment:** Render API deploy `dep-dcdq8gvf3r2c738vmevg` and dashboard deploy `dep-dcdq8gvf3r2c738vmf30` are live on the merge commit; both remain on Free plans.
- **Cost:** no paid scanner, SaaS account, hosted broker, paid API, card, or billing change was introduced.
- **Runtime follow-up:** live broker-to-SOC relay runtime validation is being attempted in a dedicated one-off branch using ephemeral containers; it is not yet a passed result.


## 2026-12-11 — Redpanda-to-SOC relay runtime verified and PR #63 merged

- **PR:** [#63](https://github.com/Shrulex/chain2wire-soc/pull/63), merged as main commit `9f5f38fdac0f5377b4d427fb0bc915ee768adcbb`.
- **Runtime evidence:** dedicated [run #10](https://github.com/Shrulex/chain2wire-soc/actions/runs/48737032703) and final repeat [run #11](https://github.com/Shrulex/chain2wire-soc/actions/runs/48737386128) passed using Redpanda v26.3.2 plus actual ingestion API, SOC API and relay containers.
- **Observed:** four typed events persisted (PR, build, Zeek flow, drift); drift remained context only; zero incidents were created from raw source events alone; duplicate PR delivery retained one SOC record; PR-topic committed offset advanced to 2; schema-invalid poison message was quarantined with event ID, source coordinates, payload SHA-256, byte count and bounded reason but without raw payload; source offset advanced to 3 only after quarantine succeeded.
- **Defect fixed:** kafka-python 2.3.x OffsetAndMetadata requires integer leader_epoch. The previous None value raised ValueError during offset serialization despite successful SOC writes. The relay now uses the -1 unknown-epoch sentinel; unit tests were updated.
- **Container/broker fixes:** Redpanda v26.3.2, dev-container mode, explicit Kafka/RPC addresses, Admin API health check, and service Dockerfile package copies for all pyproject packages.
- **Main CI:** [run #223](https://github.com/Shrulex/chain2wire-soc/actions/runs/48737828424) passed on the merged commit. **Dependency security:** [run #19](https://github.com/Shrulex/chain2wire-soc/actions/runs/48737828309) also passed.
- **Render:** API deploy `dep-dcdqgvc9v7es73ade3j0` and dashboard deploy `dep-dcdqgvc9v7es73ade3ng` live on the same main commit. Both services remain on Free plans. API `/healthz` returned HTTP 200 in Render logs.
- **Limits:** live broker outage/recovery, multi-node resilience, production-scale throughput, producer authentication and real-world detection remain unverified. Redpanda remains local/CI only; no hosted broker was added.
- **Cost:** no paid resource, card, subscription, or billing change.


## 2026-12-11 — Redpanda-to-SOC relay runtime verified; PR #63 merged

- **PR:** [#63](https://github.com/Shrulex/chain2wire-soc/pull/63), merged to main as `9f5f38fdac0f5377b4d427fb0bc915ee768adcbb`.
- **Runtime evidence:** dedicated [run #10](https://github.com/Shrulex/chain2wire-soc/actions/runs/48737032703) and final repeat [run #11](https://github.com/Shrulex/chain2wire-soc/actions/runs/48737386128) passed using Redpanda v26.3.2, the actual ingestion API, SOC API and relay containers.
- **Observed:** four typed events persisted (PR, build, Zeek flow, drift); drift remained context only; zero incidents were created from raw source events alone; duplicate PR delivery retained one SOC record; committed PR-topic offset advanced to 2; schema-invalid poison message was quarantined with event ID, source coordinates, payload SHA-256, byte count and bounded reason but without raw payload; source offset advanced to 3 only after quarantine succeeded.
- **Defect fixed:** kafka-python 2.3.x OffsetAndMetadata requires integer leader_epoch. The previous None value raised ValueError during offset serialization despite successful SOC writes. The relay now uses the -1 unknown-epoch sentinel; unit tests were updated.
- **Container/broker fixes:** Redpanda v26.3.2, dev-container mode, explicit Kafka/RPC addresses, Admin API health check, and service Dockerfile copies for all pyproject packages.
- **Main CI:** [run #223](https://github.com/Shrulex/chain2wire-soc/actions/runs/48737828424) passed on the merged commit. **Dependency security:** [run #19](https://github.com/Shrulex/chain2wire-soc/actions/runs/48737828309) also passed.
- **Render:** API deploy `dep-dcdqgvc9v7es73ade3j0` and dashboard deploy `dep-dcdqgvc9v7es73ade3ng` live on the same main commit. Both services remain on Free plans. API `/healthz` returned HTTP 200 in Render logs; the latest 16/16 public-route test predates this merge.
- **Limits:** live broker outage/recovery, multi-node resilience, production-scale throughput, producer authentication and real-world detection remain unverified. Redpanda remains local/CI only; no hosted broker was added.
- **Cost:** no paid resource, card, subscription or billing change.
