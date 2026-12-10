# Related-work comparison matrix

| Paper | Package/code graph | Runtime/system calls | Encrypted flow | Smart contracts / EVM | Explicit provenance graph | Deterministic verifier gate | Primary role |
|---|---|---|---|---|---|---|---|
| PROFMAL (ASE 2025) | Yes — static behavior graph and HGT | Yes — dynamic package behavior augmentation | No | No | No cross-layer PR/build/container correlation | Dynamic behavior is fused for classification, not Chain2Wire's independent disposition gate | Primary method-level base |
| MalPacDetector (TIFS 2025) | Package feature extraction; LLM/derived feature detector | Dynamic features | No | No | No | No independent exploit-proof gate | Package baseline and duplication/FPR context |
| DySec (TIFS 2026) | Package metadata context | Yes — eBPF kernel/user probes and 36 runtime features | Network features, not the same as QUIC flow-interaction graph | No | Not the main contribution | No independent cross-layer verifier gate | Dynamic instrumentation reference |
| HyperVision (ToN 2024) | No | Flow metadata | Yes — unsupervised flow-interaction graph | No | No software build provenance | No | Encrypted-traffic reference |
| Liu et al. (IEEE Access 2023) | Contract graph/learning with expert patterns | EVM/runtime checking in staged method | No | Yes | No package/build/network provenance chain | Expert rule/EVM checking; not cross-layer SOC policy | Smart-contract verification reference |

## Candidate contribution claim (working, not yet a novelty claim)

The proposed difference is not that any one paper lacks all forms of graph analysis or runtime information. The candidate contribution to test is the **provenance-governed composition** of otherwise distinct evidence families and its deterministic disposition contract:

- Code/package or Solidity graph evidence remains typed and source-linked.
- Build/container identifiers connect pre-deployment source to later runtime evidence.
- Payload-free encrypted-flow context is linked only through explicit identifiers and is not treated as a maliciousness label.
- Verifier evidence distinguishes attempt, success and confirmed transfer, and preserves errors/timeouts/inconclusive outcomes.
- The SOC policy is fail-closed on missing, orphaned and contradictory proof; human review is a valid output.
- Evaluation compares isolated layers, score fusion, no-verifier fusion and the full provenance-plus-verification policy.

Before submitting a novelty claim, complete the search protocol in SEARCH_PROTOCOL.md, inspect related provenance/attack-graph and runtime verification work, and document the closest negative evidence.
