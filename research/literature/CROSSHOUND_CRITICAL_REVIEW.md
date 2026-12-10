# Critical reading and implementation review: CrossHound

**Paper:** Jiaping Gui, Yixin Zhou, Xianggeng Zhu, Xiaohan Li, Xiaofan Xu, Cunqing Hua, and Ping Du, "CrossHound: Multi-Source Provenance Correlation for Advanced Persistent Threat Detection and Investigation," IEEE Transactions on Information Forensics and Security, Volume 21, pp. 8750-8765, publication date 17 September 2026. DOI: [10.1109/TIFS.2026.3734719](https://doi.org/10.1109/TIFS.2026.3734719).  
**IEEE record:** [IEEE Xplore document 11695229](https://ieeexplore.ieee.org/document/11695229/).  
**PDF access:** IEEE Xplore record; a lawful public author PDF was not located in this screening. No PDF bytes have been added to the research branch.  
**Released implementation:** [01WarpDrive/CROSSHOUND](https://github.com/01WarpDrive/CROSSHOUND).  
**Review date:** 2026-12-10.

## Why it is now the strongest overall architectural base

CrossHound is a closer match to Chain2Wire-SOC's *whole-system* research question than a package-only detector. It focuses on fragmented host and network evidence, builds host and network provenance graphs with separate anomaly detectors, correlates evidence across those sources, and reconstructs attack paths. That is closely aligned with the intended code/runtime/network/SOC evidence chain.

It therefore becomes the recommended **overall architectural base paper**. PROFMAL remains the strongest specialised foundation for the package/code static-plus-dynamic graph subsystem. The two papers are complementary, not interchangeable.

## Method described in the IEEE abstract and released repository

The IEEE record describes:
1. Decoupled anomaly detection over host and network provenance graphs.
2. Cross-source correlation using IP five-tuples and temporal proximity.
3. Attack-path reconstruction formulated as a Steiner Tree Problem (STP).
4. Evaluation on OpTC and LANL, compared with systems including FLASH, MAGIC, and ARGUS.

The IEEE abstract reports 3-18% higher F1 scores than the compared state-of-the-art baselines, 29% fewer false positives, and reconstruction of 97% of OpTC attack steps. These are the authors' paper-reported results. They must not be imported into Chain2Wire-SOC's own performance claims.

## Released implementation audit (read-only source inspection)

The public source repository README divides the implementation into:
- `host-detect/`: host event preprocessing, graph model and GAT-based anomaly detection;
- `net-detect/`: network-flow feature preprocessing, FastText and VAE model pipeline;
- `investigate/`: host/network matching and attack-path reconstruction;
- `preprocess/`: dataset parsing.

The inspected `investigate/match.py` uses source/destination address-and-port values to match host FLOW events with network events, then uses a fixed time window (500,000 time units for the inspected OpTC path; a separate five-unit window for LANL) to accept a match. The implementation stores matched flow pairs in a pickle artifact.

The inspected `investigate/stp.py` begins from host/network alarm identifiers, propagates over a host provenance graph, scores connected subgraphs, and builds an approximate Steiner tree using terminal distances and a minimum spanning tree over the complete terminal graph. This is the implementation's chosen approximation, not an exact general Steiner-tree solution.

The public repository's visible tree contains datasets, preprocessed pickle files and checkpoints, but no visible top-level `LICENSE` file. Its absence does not establish a permissive licence. Do not copy the implementation, bundled datasets, model checkpoints, diagrams, or binary artifacts into Chain2Wire-SOC without permission/licence review. Dataset rights remain separate from code rights.

## Direct comparison with Chain2Wire-SOC

| CrossHound design | Chain2Wire-SOC design | Key difference / research opportunity |
|---|---|---|
| Separate host and network anomaly detectors | Code/package/contract analysis plus payload-free encrypted-flow observations | Chain2Wire's source layer begins before build/deployment and includes software provenance. |
| Correlates host/network evidence with IP five-tuples and temporal proximity | Correlates only explicit PR, commit, build, container, event, alert or exact evidence-reference identifiers | Chain2Wire intentionally rejects time proximity as a causal edge; compare the precision/coverage trade-off directly. |
| Reconstructs paths using an STP/MST approximation | Builds typed evidence graph and applies deterministic Investigator → Challenger → Judge triage | Chain2Wire's disposition contract has an independent verification gate and explicit human-review result. |
| Host/network anomaly alerts feed path reconstruction | Code and flow alerts are candidates; sandbox verification distinguishes attempted syscall, successful connection and sinkhole-confirmed bytes | Chain2Wire uses verification evidence to decide whether escalation is justified; a score or anomaly alone is insufficient. |
| OpTC and LANL host/network datasets | Package/contract and flow dataset candidates are separately rights/label audited | CrossHound datasets cannot be assumed to satisfy Chain2Wire's package, contract, or public redistribution needs. |

## Critical research gap to test

CrossHound demonstrates that multi-source host and network provenance correlation can improve APT reconstruction. Its inspected matching implementation relies on a five-tuple plus a temporal window. Chain2Wire's charter deliberately requires stable provenance identity: explicit PR/commit/build/container/event/alert identifiers or exact evidence references; a timestamp match alone cannot establish causality.

A defensible research question is therefore:

> Under what conditions does identity-constrained provenance correlation improve the precision and auditability of cross-layer security evidence relative to tuple-and-time-window correlation, and what recall/coverage trade-off does the stricter linkage create?

This is testable. Build synthetic oracle cases with:
- same tuple and close timestamps but different build/container identifiers;
- address reuse and NAT/port reuse;
- clock skew and delayed telemetry;
- missing commit/build/container identifiers;
- events with an exact alert/event ID but delayed timestamps;
- unrelated orphan verifier outputs;
- multi-stage attacks where only some stages are observable.

Compare explicit-ID, tuple-only, and tuple-plus-time-window baselines. The last two are research-only negative/alternative baselines; they must not weaken production correlation policy. Report edge precision/recall, false-link rate, orphan rate, attack-path coverage and analyst-review rate.

## Resource, reproducibility and reuse limitations

The inspected implementation environment is pinned around Python 3.8, PyTorch 1.12.1 with CUDA 11.6, DGL 1.0.0, and a legacy scientific Python stack. This is not a drop-in fit for the project's CPU-only/free-resource development path. It also expects preprocessing/training over OpTC/LANL data. Do not download the datasets or install that environment on the current laptop. Any later comparison should use published results and a carefully isolated, rights-cleared bounded experiment rather than attempting an uncontrolled full reproduction.

The source repository has no visible top-level licence in the tree inspected on 2026-12-10. Treat source, weights, bundled data and paper PDF as **not cleared for redistribution/reuse** until their separate licences/permissions are established.

## How to cite and use it in our manuscript

Use CrossHound as the closest whole-system prior work in the related-work and motivation sections. Compare its host/network provenance graph and tuple/time-window correlation with Chain2Wire's code/build/container/flow typed evidence and strict explicit-identifier relation. Cite its published results as prior work, not as a Chain2Wire baseline reproduction. Do not claim the gap is novel until the related-work search includes other multi-source provenance correlation, causal attack-graph and evidence-integrity systems.
