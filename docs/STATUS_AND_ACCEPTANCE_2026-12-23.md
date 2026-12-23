# Chain2Wire-SOC — status and acceptance snapshot

**Date:** 23 December 2026  
**Main baseline:** `f23fe6d17b1f36af4a62a00b313c8a92476909a4`  
**Repository:** https://github.com/Shrulex/chain2wire-soc

## Executive assessment

The repository has a substantial, integrated dual-runtime SOC implementation and repeatable CI/lab evidence. The latest CI and research-preflight blockers were repaired, and the CAM-LDS and THEIA E3 dataset inventories now pass their pinned preflight workflows. This is not a production certification or a completed research evaluation. No independently audited benign/malicious benchmark has been admitted, no real-data detection effectiveness result has been established, and LIVE remains **NO-GO for production**.

## Latest merged work

| PR | Result | Verified contribution |
|---|---|---|
| [#236](https://github.com/Shrulex/chain2wire-soc/pull/236) | Merged | CAM-LDS labelled step-manifest inventory and multi-label ground-truth normalization |
| [#241](https://github.com/Shrulex/chain2wire-soc/pull/241) | Merged | Compatible artifact upload/download integrity test; SHA-1 Git blob compatibility hash explicitly marked non-security |
| [#242](https://github.com/Shrulex/chain2wire-soc/pull/242) | Merged | Dedicated optional LangGraph triage backend test workflow |
| [#243](https://github.com/Shrulex/chain2wire-soc/pull/243) | Merged | Pinned THEIA E3 / REAPr dataset schema and label preflight |

Older attempts #238–#240 were closed without merging after clean current-main replacements were created. This avoids merging branches that were behind main.

## Exact PR-head validation evidence

These are successful checks on the respective PR heads before merge. They are not a post-merge rerun of the final main SHA.

- PR #241: [CPU/application CI #51401912484](https://github.com/Shrulex/chain2wire-soc/actions/runs/51401912484), [dependency security audit #51401912434](https://github.com/Shrulex/chain2wire-soc/actions/runs/51401912434), and [CAM-LDS preflight #51401912417](https://github.com/Shrulex/chain2wire-soc/actions/runs/51401912417) all passed.
- PR #242: [CPU/application CI #51402338756](https://github.com/Shrulex/chain2wire-soc/actions/runs/51402338756), [dependency security audit #51402338722](https://github.com/Shrulex/chain2wire-soc/actions/runs/51402338722), and [LangGraph backend tests #51402338861](https://github.com/Shrulex/chain2wire-soc/actions/runs/51402338861) all passed.
- PR #243: [CPU/application CI #51402409684](https://github.com/Shrulex/chain2wire-soc/actions/runs/51402409684), [dependency security audit #51402409679](https://github.com/Shrulex/chain2wire-soc/actions/runs/51402409679), [THEIA E3 preflight #51402409698](https://github.com/Shrulex/chain2wire-soc/actions/runs/51402409698), [Live Relay Runtime Smoke #51402409851](https://github.com/Shrulex/chain2wire-soc/actions/runs/51402409851), and [optional GNN model tests #51402409690](https://github.com/Shrulex/chain2wire-soc/actions/runs/51402409690) all passed.

The artifact round-trip now uploads and downloads a deterministic file and verifies its SHA-256 checksum. Python and dashboard dependency audits passed, and Bandit no longer flags the Git blob compatibility hash. The real age CLI round-trip (encrypt, decrypt and wrong-key rejection) also passed.

## Research data status

### CAM-LDS

The pinned filtered manifestations archive and upstream label/time metadata were inventoried without extracting or retaining raw logs. The merged manifest covers 883/883 label keys, 34 scenario variants, seven scenario families, 97 sub-technique IDs, 81 top-level techniques, 13 tactics, 904 time intervals and 198 multi-label step groups. The benchmark protocol is documented in [CAM-LDS multi-label benchmark plan](research/CAM_LDS_MULTI_LABEL_BENCHMARK_PLAN.md).

**Boundary:** this is attack-only testbed data. It cannot establish benign false-positive rate, specificity or production IDS effectiveness. No model has yet been trained and no CAM-LDS benchmark metric is claimed.

### THEIA E3 / REAPr

The pinned Hugging Face revision `690e8889c36429db1f62da22ec7ac06254d76e6a` passed the metadata-first preflight: six pinned Parquet files and hashes, table schemas, event/process/file/netflow and label inventories, UUID integrity and timestamp/label distributions. See [THEIA E3 research readiness](research/THEIA_E3_RESEARCH_READINESS.md).

**Boundary:** this establishes acquisition and schema/label readiness, not a trained model or detection-performance result.

### GNN and LangGraph

The optional PyTorch/PyG model test workflow passed. The LangGraph execution-path test workflow passed and verifies the optional deterministic investigator–challenger–judge graph path. Neither result proves model effectiveness, LLM-backed reasoning quality or production SOC outcomes.

## Runtime and deployment boundary

- The shared SOC engine has separate local interactive `SOC_MODE=demo` and `SOC_MODE=live` Compose profiles. Prior dual-runtime acceptance verifies controlled synthetic DEMO and LIVE flows, persistence, isolation, recovery and dashboard/API integration.
- The public Render deployment is still the legacy read-only synthetic showcase. It is not the interactive DEMO or LIVE data plane and must not receive real telemetry.
- Render API and dashboard are one-instance Free web services in Singapore. The latest provider-reported live deploys are on commit `0b31dd53ef9ac7b27580c9f69d64ffb0b2cbe22f`; later main changes are research/CI/workflow-only. No fresh external browser/HTTP health verification is recorded.
- The local LIVE lab is not approved for production traffic. Off-host disaster-recovery exercise, multi-broker HA, independent security review, external identity-provider lifecycle, full production TLS/ingress and real-data effectiveness remain open.

## Remaining completion gates

1. Run the final complete acceptance matrix against the merged main SHA, including both full Compose modes, broker/database/object-store fault injection, auth/tenant isolation, dashboard user journeys, link/event/evidence integrity and recovery.
2. Implement and run reproducible CAM-LDS grouped multi-label baselines and THEIA provenance-graph baselines; preserve grouped/chronological splits and publish per-class/error analysis, confidence intervals and ablations.
3. Establish an independently reviewed benign dataset before making FPR/specificity claims.
4. Evaluate provenance correlation and deterministic verification against isolated detectors and text-only triage; add drift/TTA and GNN ablations only after baseline results.
5. Verify off-host backup restore, key custody, retention and host-loss recovery; perform independent security review.
6. Reconcile documentation to the final tested SHA, verify the public showcase from an external client, and prepare the final report, research paper and presentation.

## Resource constraints

The deployment remains on Render Free. No paid resources, paid dataset or paid API are required by this status snapshot. Full local multi-container execution may exceed the user's constrained laptop resources; CPU CI is the current reproducible integration environment.
