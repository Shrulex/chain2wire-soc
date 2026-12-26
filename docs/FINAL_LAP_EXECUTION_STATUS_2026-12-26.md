# Final-lap execution status — 26 December 2026

**Repository:** `Shrulex/chain2wire-soc`  
**Assessment scope:** implementation, CI, research evidence, dataset admission and external production acceptance.  
**Status:** engineering work substantially advanced; research and production completion remain open.

## Executive verdict

Chain2Wire-SOC is a substantial dual-runtime SOC research/lab platform with durable evidence handling, provenance-oriented correlation, authenticated LIVE controls, a browser-tested read-only dashboard and extensive CI. It is **not** research-complete for its central hypothesis and is **not** production-certified.

Do not convert implementation evidence into claims of research efficacy. The central hypothesis remains unproven because R1 and R2 lack the required independent comparative evidence. R3 remains a negative result. R4's quarantine controls improve update safety, not measured detection performance.

## Repository change disposition

| PR | Change | Disposition at assessment |
|---|---|---|
| #299 | PostgreSQL-backed LIVE TTA quarantine, JWT/RBAC, append-only audit, two-person stage/approve separation | Open; exact-head core/clean-clone/PostgreSQL/OIDC/security/verifier checks passed; dual-runtime run pending; independent security review still required |
| #301 | Chromium browser E2E for production-built public read-only dashboard | Merged; 4/4 browser tests and exact-head DEMO/LIVE dual-runtime Compose passed |
| #302 | R2 reviewer-intake metadata validator | Merged; CI/clean-clone/security checks passed; does not authenticate reviewers or admit a corpus |
| #303 | SynthChain admission gate documentation | Merged; candidate explicitly not admitted |
| #305 | P0 telemetry boundary and Zeek context edge-case tests | Merged; exact-head CI: 949 passed, 21 skipped, 1 warning; clean-clone and all security audits passed |
| #304 | Bounded SynthChain v1 acquisition, archive inventory and dataset-manifest update | Open; archive acquisition succeeded on earlier exact head; updated schema-summary and integration workflows are running |

No PR is merged merely because it is green when the change requires independent security or research review.

## Engineering acceptance

### Implemented and validated
- DEMO/LIVE separation exercised in dual-runtime Compose CI.
- LIVE JWT/OIDC, role and tenant controls, PostgreSQL persistence and TTA candidate quarantine.
- TTA staging and approval now require different authenticated operator identities. Approval fails closed if the immutable staging audit identity is missing.
- PostgreSQL 17.6 TTA integration on PR #299 current head: 18/18 tests passed.
- PR #301 public dashboard Chromium E2E: 4/4 passed against production Next.js and isolated read-only FastAPI.
- Request-body middleware already covers declared Content-Length, chunked streams, route-specific limits, malformed/duplicate/extreme Content-Length and exact-boundary acceptance.
- PR #305 adds truncated JSON (422/no publish), oversized LIVE telemetry (413), NAT mismatch (no association), reversed endpoint tuple (bidirectional non-causal context only), source-time skew outside the window (no association), and duplicate Zeek rows (ambiguous/no target).
- Worker restart, durable persistence, backup/restore, tenant isolation and write-drain scenarios are exercised in dual-runtime Compose workflows.

### Still requiring acceptance
- PR #299's exact-head dual-runtime Compose must finish successfully, followed by an independent security review before merge.
- PR #304's current-head core, clean-clone and dual-runtime workflows must finish.
- Authenticated LIVE browser acceptance remains distinct from the public read-only browser test.
- Independent penetration testing and production operator sign-off remain external.

## R1 — cross-layer provenance

**Status: partial; central comparison not yet performed.**

SynthChain v1 archive acquisition was successfully verified in GitHub Actions:
- Record: [Zenodo 18481572](https://zenodo.org/records/18481572)
- Archive: `SynthChain.zip`
- Size: 48,701,282 bytes
- Publisher MD5: `9a5c32306d6ef596d4d08511ed79fcf8` (matched)
- SHA-256: `da6e6acaf0ef41f03ed7f5312660474ada35774de6dc1fb9d5a6624989c5c9e2`
- ZIP inventory: 1,918 entries (1,641 files, 277 directories); 546,561,043 uncompressed bytes.
- Inventory/schema artifact: [#17918587470](https://github.com/Shrulex/chain2wire-soc/actions/runs/51965203790/artifacts/17918587470).

The archive was inspected without extraction or execution. It contains seven named attack scenarios in the publisher README, multi-source telemetry, scenario/technique mappings, case-evidence CSVs, source packages and analysis material. It also contains `__MACOSX` metadata and an embedded `.git` directory. The record declares CC BY 4.0, but per-file rights and embedded third-party package/source rights need review.

The archive hash and member inventory are verified. This is **not** dataset admission. Exact event-label semantics, lineage, benign/unknown meaning, scenario grouping and the ability to build explicit cross-layer provenance edges still need review. Seven attack scenarios are a small effective number of independent groups.

Required experiment:
1. Freeze the acquired archive and manifest.
2. Map only explicit source/build/container/event relationships; keep endpoint/time associations contextual.
3. Freeze scenario-group splits and avoid event-random leakage.
4. Compare provenance graph and tabular baselines on identical evidence and splits.
5. Report group-level metrics and uncertainty; do not claim enterprise generalization.

No R1 detection-lift result or FPR claim is currently established.

## R2 — deterministic verifier

**Status: open; independent ground truth missing.**

PR #302 provides a fail-closed intake validator for protocol hash, duplicate groups, reviewer separation metadata, blinding, source references and explicit unknown labels. It does not authenticate reviewer identity or verify label truth.

Existing verifier evidence is based on too few execution groups and labels that share runtime evidence with the verifier. The required next step is genuinely distinct vulnerable and benign execution groups plus independent, blinded human adjudication. Do not generate synthetic labels and call them independent.

Until those human-reviewed groups exist, no independent verifier accuracy or causal detection improvement claim is allowed.

## R3 — ICJ triage

**Status: negative result retained.**

The existing benchmark shows class collapse and lower macro-F1 than the simpler TF-IDF baseline. The frozen precision gate routes the benchmark to human review rather than issuing unsupported classifications.

Keep this negative result in the paper. Further changes must be developed on a separate validation corpus and evaluated on a separate held-out corpus. Measure review workload and do not present a 100% abstention rate as successful autonomous triage.

## R4 — TTA efficacy

**Status: safety controls implemented; detection efficacy unproven.**

The PostgreSQL quarantine, immutable audit, JWT/RBAC and two-person approval controls are engineering safeguards. The previous controlled adaptation experiment showed no recall/FPR/precision/F1 lift. No validated scorer checkpoint and train-time feature-normalization contract currently authorizes scorer integration.

Keep `tta_adapted=false` until a real checkpoint, exact feature contract, baseline replay, controlled with/without adaptation evaluation, poisoning tests and independent attack-family evaluation are available.

## Production infrastructure

The two Render services remain a Free-plan, single-instance Singapore public read-only showcase. They are not a production LIVE SOC deployment. The PostgreSQL service in CI is temporary.

External blockers:
- Independently administered off-site backup and offline key custody.
- Separate-host restore and multi-host failover exercise.
- External identity provider, DNS, certificate and secret provisioning.
- Independent penetration test, remediation and retest.
- Authenticated LIVE browser acceptance.
- Monitoring/SLO and incident-response acceptance.
- Named operator sign-off.

No paid infrastructure or billing change is part of this work. These gates cannot be closed by repository code alone.

## Final acceptance criteria

### Engineering-complete research/lab release
- All P0 boundaries and runtime integration checks pass.
- PRs reviewed and merged under the required security/research review rules.
- Dataset manifests and experiment artifacts are reproducible.
- Final report and presentation match the exact release commit and outputs.

### Research-complete contribution
- R1 direct provenance-graph versus tabular ablation with defensible group splits.
- R2 independent execution groups and human-adjudicated labels.
- R3 final negative conclusion or independently validated triage policy.
- R4 measured efficacy result or explicit negative conclusion.
- Full metrics, uncertainty, exclusions, leakage controls and limitations.

### Production-certified LIVE service
- Independent backup/key custody and restore.
- Separate-host and multi-host failover.
- External identity/DNS/certificates.
- Independent penetration test.
- Authenticated LIVE browser acceptance and operator sign-off.

**Final decision:** do not mark the whole project 100% complete, do not publish a production-certified release and do not claim the central research hypothesis is proven. A clearly labelled research/lab release can be completed independently of production certification once its engineering and evidence gates pass.
