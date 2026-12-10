# Related-work comparison matrix

| Paper | Package/code graph | Runtime/system calls | Encrypted flow | Smart contracts / EVM | Explicit provenance graph | Deterministic verifier gate | Primary role |
|---|---|---|---|---|---|---|---|
| CrossHound (TIFS 2026) | No package source graph | Yes — host provenance | Yes — network provenance | No | Yes — host/network graph correlation | No independent exploit-proof disposition gate | Overall multi-source provenance base |
| PROFMAL (ASE 2025) | Yes — static behavior graph and HGT | Yes — dynamic package behavior augmentation | No | No | No cross-layer PR/build/container correlation | Dynamic behavior is fused for classification, not Chain2Wire's independent disposition gate | Package-analysis base |
| MalPacDetector (TIFS 2025) | Yes — LLM-assisted static code-feature generation and AST mapping | No independent package runtime instrumentation | No | No | No | No independent exploit-proof gate | Package feature-generation comparator; author-disclosed pre-split feature-generation leakage risk |
| DySec (TIFS 2026) | Package metadata context | Yes — eBPF kernel/user probes and 36 runtime features | Network features, not the same as QUIC flow-interaction graph | No | Not the main contribution | No independent cross-layer verifier gate | Dynamic instrumentation reference |
| HyperVision (ToN 2024) | No | Flow metadata | Yes — unsupervised flow-interaction graph | No | No software build provenance | No | Encrypted-traffic reference |
| Liu et al. (IEEE Access 2023) | Contract graph/learning with expert patterns | EVM/runtime checking in staged method | No | Yes | No package/build/network provenance chain | Expert rule/EVM checking; not cross-layer SOC policy | Smart-contract verification reference |

## CrossHound linkage rule versus Chain2Wire linkage rule

CrossHound's released `investigate/match.py` builds candidate matches from source/destination address/port pairs plus a dataset-specific temporal window (500,000 for the inspected OpTC path and 5 for the inspected LANL path). Chain2Wire instead requires explicit provenance fields or exact event/alert/evidence references. This makes CrossHound the strongest comparison for the project's explicit-causality rule.

A controlled benchmark should compare explicit-ID correlation with tuple-only and tuple-plus-time-window negative/alternative baselines. Include clock skew, delayed logs, NAT and reused endpoints, stale/missing identifiers, event-ID reuse, orphan verifier results and partial observability. Measure edge precision, recall, false-link rate, coverage and investigation-path reconstruction. Never enable timestamp-only matching in the production SOC policy.

## Candidate contribution claim (working, not yet a novelty claim)

The proposed difference is not that any one paper lacks all forms of graph analysis or runtime information. The candidate contribution to test is the **provenance-governed composition** of otherwise distinct evidence families and its deterministic disposition contract:

- Code/package or Solidity graph evidence remains typed and source-linked.
- Build/container identifiers connect pre-deployment source to later runtime evidence.
- Payload-free encrypted-flow context is linked only through explicit identifiers and is not treated as a maliciousness label.
- Verifier evidence distinguishes attempt, success and confirmed transfer, and preserves errors/timeouts/inconclusive outcomes.
- The SOC policy is fail-closed on missing, orphaned and contradictory proof; human review is a valid output.
- Evaluation compares isolated layers, score fusion, no-verifier fusion and the full provenance-plus-verification policy.

Before submitting a novelty claim, complete the search protocol in SEARCH_PROTOCOL.md, inspect related provenance/attack-graph and runtime verification work, and document the closest negative evidence.
