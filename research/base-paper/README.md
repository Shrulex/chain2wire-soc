# Chain2Wire-SOC base-paper study guide

## Primary system paper

**CrossHound: Multi-Source Provenance Correlation for Advanced Persistent Threat Detection and Investigation**  
IEEE Transactions on Information Forensics and Security, Vol. 21, pp. 8750–8765 (2026).  
DOI: https://doi.org/10.1109/TIFS.2026.3734719  
IEEE record: https://ieeexplore.ieee.org/abstract/document/11695229/

### Why start here

CrossHound asks how host- and network-side provenance evidence can be correlated and composed into an attack path. That is the nearest system-level literature foundation for Chain2Wire-SOC's cross-source evidence graph and investigation problem.

Its paper reports OpTC and LANL evaluation. The reported metrics and attack-step reconstruction are CrossHound's outcomes, not Chain2Wire's. The reference implementation uses source/destination endpoint identity and a dataset-specific temporal window when matching host FLOW records to network flows.

### What to study critically

1. **Data model:** what constitutes a host event, network flow and provenance entity?
2. **Correlation:** what exact fields form the join key? What is the role of the timestamp window?
3. **Attack path:** how does the Steiner-tree formulation select links, and what assumptions does it make about anomaly candidates and edge costs?
4. **Evaluation:** how are incidents/attack steps labelled? Are train/test host, time and event identities independent?
5. **Operational limits:** how does the system behave with missing host events, NAT, reused endpoints, clock skew and delayed network telemetry?

### Chain2Wire comparison

Chain2Wire uses explicit PR/commit/build/container/event identifiers and exact evidence references as link conditions; timestamp proximity alone cannot establish a causal edge. This is stricter for auditability but can reduce recall when upstream telemetry lacks stable identifiers. That trade-off must be measured, not presented as a proven advantage.

The inspected public code repository did not expose a root LICENSE at the checked paths; do not reuse code, datasets, model weights or figures without a separate rights assessment. A lawful open author PDF was not confirmed in the current screening. Use IEEE Xplore/institutional access or request an author copy.

## Package/code method paper

**ProfMal: Detecting Malicious NPM Packages by the Synergy between Static and Dynamic Analysis**  
40th IEEE/ACM ASE (2025).  
DOI: https://doi.org/10.1109/ASE63991.2025.00042  
IEEE record: https://ieeexplore.ieee.org/abstract/document/11334642  
Author-hosted PDF: https://chenbihuan.github.io/paper/ase25-huang-profmal.pdf

Study its object-sensitive static graph, dynamic resolution of unresolved calls, classifier and real-world monitoring claims. For Chain2Wire, focus on package provenance, environment-dependent execution coverage and family-disjoint test construction. The author-hosted PDF is linked for reading; reuse rights were not confirmed, so do not re-host it.

## Supporting papers

- DySec — eBPF dynamic package telemetry: https://doi.org/10.1109/TIFS.2026.3654388
- HyperVision — encrypted flow interaction graphs: https://doi.org/10.1109/TNET.2024.3370851
- Alert2Vec — heterogeneous alert-intelligence graphs: https://doi.org/10.1109/TDSC.2025.3609834

Full citation screening and rights notes: ../literature/IEEE_BASE_PAPER_SHORTLIST.md and ../literature/PDF_ACCESS_AND_RIGHTS_REGISTER.md.

## Reading output template

For every paper, record:
- task and operational setting;
- exact data sources and ground-truth construction;
- entities, relations and graph construction;
- matching/correlation rule;
- model, loss, training split and baseline;
- primary metric and uncertainty;
- error analysis / false positives;
- required privileges, runtime and dependencies;
- public artifact, version and licence;
- what can transfer to Chain2Wire and what cannot;
- one falsifiable experiment or counterexample.

Do not copy figures or text beyond brief, attributed notes. Write original diagrams from the Chain2Wire architecture and cite the underlying concepts.
