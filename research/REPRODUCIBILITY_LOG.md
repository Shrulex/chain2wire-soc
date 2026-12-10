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
- **Deployed commit:** `007975b46c478591d6e33b8515231f128243015b` (PR #37 squash merge).
- **API deployment:** `dep-dcda18i9lscs738584d0`, build succeeded and deployment reached `live` at `2026-12-10T12:53:56Z`. Render logs show repeated `GET /healthz` responses with HTTP 200.
- **Dashboard deployment:** `dep-dcda18mifb1s73fl94v0`, build succeeded and deployment reached `live` at `2026-12-10T12:53:46Z`. Next.js production build completed; server reported `Ready` and Render reported `Your service is live`. Configured health check is `/api/health`.
- **Build correction:** the first dashboard build failed because Render's production environment omitted TypeScript packages declared in `devDependencies`. PR #37 changed the build command to `npm install --include=dev --no-audit --no-fund && npm run build`, added a Blueprint regression assertion, and documented the issue. The corrected Render build succeeded.
- **Repository CI:** [post-merge main run](https://github.com/Shrulex/chain2wire-soc/actions/runs/48549966957) passed on the deployed commit. The corresponding PR run [#155](https://github.com/Shrulex/chain2wire-soc/actions/runs/48549734454) also passed, including CPU/mock/Tree-sitter tests, synthetic M7-E3 drift smoke, M8 synthetic SOC demo, M6 deterministic ablations, Next.js production build, and full-stack HTTP smoke.
- **Safety configuration:** API uses `SOC_READ_ONLY=true`, `SOC_DEMO_MODE=true`, and SQLite at `/tmp/chain2wire-soc.sqlite3`; dashboard's `SOC_API_BASE_URL` is wired from the API's Render external URL. The app serves fixed synthetic demo records only. Render reports exactly two Chain2Wire services; no Postgres or Key Value instances exist in the workspace.
- **Limits of live evidence:** Render build/deploy/health-check evidence is L-class. The full incident-list/detail/SARIF/proxy/mutation-boundary suite was exercised in GitHub Actions against loopback processes, not yet from an independent public client against the hosted URLs. Do not claim external end-to-end route coverage until the public verifier has been run and its JSON/SHA-256 archived.
- **Evidence class:** R + S for code and synthetic behavior; L for both live services, successful builds, deployment state and Render health checks. No D-class rights-cleared public dataset or H-class human-adjudicated real incident evidence is established by this deployment.
- **Cost boundary:** both services are configured `plan=free`; user confirmed no payment method is attached. No payment method, paid plan, paid service, database, persistent disk, LLM API, or auto-sync was added. Two free web services consume included workspace free usage; monitor quotas. With no payment method, do not add one, and stay within free allowances. No zero-cost guarantee beyond Render's configured free plan and the confirmed no-card state is asserted.
