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

## Pending live Render evidence

No Chain2Wire-SOC service currently exists in the connected Render workspace; the only listed service is the separate ForgeAI app. Blueprint planning has failed because Render cannot access the private GitHub repository. Do not call the app deployed until the Render GitHub App has repository-scoped access, a successful plan is reviewed, the two free services are approved, both deploys become live, and `eval/verify_render_demo.py` passes against their actual URLs.
