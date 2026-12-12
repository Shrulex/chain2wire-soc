# M6 Implementation — SOC Dashboard and Reproducible Ablations

**Status:** dashboard and synthetic ablation runner merged; GitHub Actions PR run #69 and post-merge main run #73 passed. The PR validation recorded 149 passed, 8 skipped, 0 failed.  
**Cost boundary:** no paid hosting, managed database, hosted LLM, or GPU is required.

## 1. Dashboard architecture

The Next.js application is under `dashboard/`. It consumes the existing SOC FastAPI service through same-origin Next.js route handlers:
- `GET /api/incidents` proxies to `GET /api/v1/incidents`;
- `GET /api/incidents/{incident_id}` proxies to the incident detail API;
- `POST /api/incidents/{incident_id}/triage` re-runs the deterministic triage workflow;
- `GET /api/incidents/{incident_id}/sarif` proxies the SARIF 2.1.0 artifact response.

The server-side proxy defaults to `http://127.0.0.1:8004`. It can be changed with `SOC_API_BASE_URL` for an explicitly configured local environment. The dashboard does not connect directly to SQLite or duplicate the policy logic.

## 2. Incident and evidence views

The overview page displays incident counts by final disposition, the incident queue, linked code/flow alert totals, provenance edge counts, and whether the SOC API is reachable.

The incident detail page displays:
- scenario, record and alert identifiers;
- sanitized code findings and sliced code;
- encrypted-flow transport/application metadata and anomaly score;
- deterministic sandbox verdicts, connection evidence, transferred-byte evidence and invariant results;
- explicit provenance edges and their matched keys;
- Investigator and Challenger text, final Judge disposition and the policy-weight caveat;
- evidence references and SARIF export.

M6 extends the SOC API's incident detail/list projections with typed, bounded evidence summaries and the saved decision. It does not return arbitrary raw database payloads. Code snippets are truncated to a maximum of 4,000 characters for this view.

## 3. Security boundary — M6 baseline and later hardening

The statements in the original M6 implementation about an unauthenticated, loopback-only dashboard describe the first M6 prototype and are superseded by the later API-security work documented in `docs/security/API_ACCESS_AND_RATE_LIMITS.md`.

Current boundaries:

- SOC and ingestion mutation endpoints require their separately configured bearer credentials for non-loopback clients. SOC read access uses `SOC_API_READ_TOKEN` (falling back to the SOC token when unset); writes use `SOC_API_TOKEN`. Remote sandbox-verdict ingestion additionally requires `SOC_VERIFIER_TOKEN`; a missing verifier token fails closed for remote peers.
- Both APIs apply bounded, process-local mutation rate limiting and request-body limits before parsing/persistence. Route-specific caps preserve the 10 MiB telemetry import, 2 MiB SBOM assessment, 16 KiB Sigma YAML import, and 1 MiB GitHub webhook contracts.
- The public Render demo is configured read-only and empty; the ingestion service is not deployed by the Render Blueprint. This does not make a public writable dashboard configuration supported.
- The dashboard uses server-side API proxies so backend credentials are not sent to the browser. Its telemetry-ingest, SBOM-analysis and Sigma-rule POST proxies now require a matching request Origin and, when present, `Sec-Fetch-Site: same-origin` before parsing or forwarding; missing/opaque origins are rejected. This is CSRF defence-in-depth alongside backend bearer credentials, not user authentication or RBAC. The public Render dashboard remains read-only.
- Local Compose and quickstart examples bind service ports to loopback. Remote writable deployments still require HTTPS, controlled gateway/network exposure, secret rotation and operator-managed durable storage.

These controls do not provide RBAC, tenant isolation, a distributed WAF, a DDoS defence, an immutable audit trail, a durable hosted evidence store or VM-grade arbitrary-code isolation. The policy-weight field shown by the dashboard is not a calibrated probability.

## 4. Run locally (when the workstation has adequate free disk)

SOC API terminal:

```powershell
python -m pip install -e ".[dev,service]"
$env:SOC_DATABASE_PATH = "artifacts/soc-local.sqlite"
uvicorn services.soc.main:app --host 127.0.0.1 --port 8004
```

Dashboard terminal:

```powershell
cd dashboard
npm install
$env:SOC_API_BASE_URL = "http://127.0.0.1:8004"
npm run dev
```

Open `http://127.0.0.1:3000`. The current constrained laptop does not need these packages installed for the repository work to continue; the CI build validates the UI in an ephemeral runner.

## 5. Synthetic ablation runner

`eval/run_ablations.py` performs three fixed-seed CPU experiments against the versioned fixture `eval/fixtures/m6_soc_scenarios.json`:

### M6-E1 — Provenance correlation
Compares explicit PR/commit/build/container/evidence matching with a deliberately permissive scenario-only grouping baseline. It reports edge precision, recall, F1 and false causal links. It also reports an isolated detector score-OR baseline on fixture rows with known binary labels.

### M6-E2 — Dialectical triage
Compares:
1. detector-score threshold only;
2. cross-layer score threshold without deterministic verification;
3. the full M5 Investigator → Challenger → Judge policy.

It reports decision accuracy, false escalations, false dismissals, human-review rate and a disposition confusion matrix.

### M6-E3 — Gated feature TTA
Uses a deterministic synthetic benign feature shift and synthetic attack bursts. It compares frozen normalization with the existing `GatedFeatureAdapter`, reports benign false-positive rate, attack recall, accepted trusted-benign updates and rejected untrusted attack updates.

For this mechanism test the drift signal is intentionally injected. The experiment does **not** claim to measure River KSWIN drift detection, detection delay, real encrypted-flow performance or production attack recall.

## 6. Reproduce the synthetic experiments

```bash
python -m eval.run_ablations --seed 42 --output-dir artifacts/ablations/m6
```

Outputs:
- `results.json`: raw per-scenario dispositions, metrics, runner/fixture version, seed, Python version and fixture SHA-256;
- `summary.md`: human-readable metric summary.

The generated `artifacts/ablations/` folder is ignored by Git. CI uploads a short-retention artifact for review. A result should only be added to the permanent research registry after its exact fixture hash, runner version, seed, tested repository SHA and limitations are recorded.

## 7. Interpretation boundary

The M6 fixture is deliberately synthetic and small. Its labels are oracle labels for testing known policy branches, not labels from production incidents or a public benchmark. High accuracy on this fixture demonstrates deterministic implementation behavior only; it cannot establish generalization, operational false-positive reduction, analyst productivity, robustness to unseen threats, or research superiority.

No model checkpoint, real dataset metric, human study, public deployment or paid infrastructure is part of M6. Real-dataset experiments remain separate work after licensing, label auditing, capture/session leakage controls and free compute availability are established.


## 8. CI acceptance and synthetic fixture results

GitHub Actions run #69 / ID `47489680610`, on tested source SHA `bb77d1cd464841fe29c287897fe17d6628a6c0c3`:

- 149 passed, 8 skipped, 0 failed.
- Both Compose profile validation steps passed.
- M6 ablation JSON/Markdown artifact uploaded.
- Next.js production build passed compile, TypeScript check and static page generation.

Measured fixture results for version `m6-soc-synthetic-v1`, seed 42:
- E1 explicit provenance precision/recall/F1 = 1.000/1.000/1.000; scenario-only baseline = 0.875/1.000/0.933.
- E2 score-only accuracy = 0.500; cross-layer/no-verifier = 0.625; full M5 triad = 1.000 with 50% human review on the ambiguous scenarios.
- E3 controlled drift: benign FPR 1.000 frozen vs 0.000 adapted; attack recall 1.000 for both; 40 trusted updates accepted and 10 untrusted attack updates rejected.

The fixture digest and counts are recorded in `docs/research/results/M6_SYNTHETIC_ABLATIONS_SEED42.md`. These are synthetic oracle/mechanism results only, not public-dataset or production SOC performance.
