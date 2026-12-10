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

## 2026-12-10 — Initial Render API deployment (partial live evidence)

- **Blueprint:** `exs-dcd8qfrrjlhs73805l00` (`Chain2Wire SOC Free Research Demo`), configured with `autoSync=false` so later Git pushes do not silently change infrastructure.
- **Service:** `chain2wire-soc-api-y299`, Render service ID `srv-dcd9udbl550s73cnj040`, configured plan `free`, Singapore, one instance, public URL `https://chain2wire-soc-api-y299.onrender.com`.
- **Deploy:** `dep-dcd9ue3l550s73cnj2m0`, source commit `255dae7d339388be843e6f7b136bd56271ec685a`, finished `live` at `2026-12-10T12:47:45Z`.
- **Build evidence:** Render build event `build_ended` reported `succeeded`; application logs show FastAPI lifespan startup completed and Uvicorn listening on port 10000.
- **Health evidence:** Render health-check requests to `GET /healthz` returned HTTP 200. The service emitted Render's `Your service is live` message.
- **Safety configuration:** `SOC_READ_ONLY=true`, `SOC_DEMO_MODE=true`, SQLite path `/tmp/chain2wire-soc.sqlite3` per the approved Blueprint. The service is intended for fixed synthetic data only; no real telemetry or sensitive inputs.
- **Dashboard status:** not yet provisioned. At the time of this record, the Blueprint's managed resource list contains only the API, and the connected workspace service inventory contains the API plus the unrelated ForgeAI service. A subsequent Blueprint re-plan was rejected with HTTP 409 because Render still reported the initial sync as in progress. Do not claim the complete dashboard deployment is live.
- **Evidence class:** L (partial live-system evidence) for the API deployment and health endpoint only; R/S for the code and synthetic behavior. This is not yet the complete hosted demo verification.
- **Remaining verification:** finish the Blueprint sync, provision the dashboard as a second Free service, verify both actual URLs, then run `eval/verify_render_demo.py` against the API and dashboard. The verifier must confirm all seven seeded incidents, detail and SARIF GETs, dashboard proxy routes, and all mutation probes returning HTTP 405. Preserve the resulting JSON and SHA-256.
- **Cost boundary:** the service configuration reports `plan=free`; the user confirmed no payment method is attached to the workspace. No payment method, paid plan, paid resource, database, disk, or auto-sync was added. Continue to avoid all billing/payment changes and stay within included free usage.
