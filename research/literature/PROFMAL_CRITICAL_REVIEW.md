# Critical reading notes: PROFMAL

**Paper:** Yiheng Huang et al., "PROFMAL: Detecting Malicious NPM Packages by the Synergy between Static and Dynamic Analysis," 40th IEEE/ACM ASE, 2025. DOI: [10.1109/ASE63991.2025.00042](https://doi.org/10.1109/ASE63991.2025.00042).  
**PDF inspected:** 13-page author-hosted PDF at https://chenbihuan.github.io/paper/ase25-huang-profmal.pdf.  
**Reading note date:** 2026-12-10.

## Problem and method

PROFMAL argues that detectors commonly use static and dynamic evidence separately: static analysis may miss dynamically resolved calls, while dynamic-only sequences can be noisy and cause false positives. Its central idea is to merge dynamic observations back into a static behavior graph rather than treat them as an independent score.

The architecture described in the paper has these stages:

1. Script analyzer extracts install scripts, entry files, and third-party dependencies.
2. Static behavior-graph generator uses a code property graph with control-flow and data-dependency relationships, plus a call graph for interprocedural connections.
3. Object-sensitive analysis resolves object references/aliases and identifies sensitive API calls; unresolved dynamic calls are preserved as candidates.
4. Dynamic behavior-graph augmenter executes the package in a containerized setup and adds observed runtime resolutions.
5. Sensitivity evaluator weights security-relevant API calls.
6. Maliciousness detector extracts suspicious behavior subgraphs and classifies them with a Heterogeneous Graph Transformer.

The paper reports implementation components including Joern for CPG generation, Jelly for call graphs, NodeProf for dynamic analysis, Docker for containerization, and HGT for the graph classifier. The paper states the implementation is approximately 8K lines of Python.

## Evaluation and what the results mean

The authors describe an NPM dataset assembled from public datasets and grey literature. They initially collected 9,247 malicious package records, deduplicated by package name and exact/file-level code reuse, then manually filtered to 745 malicious packages. Their benign set retained 3,000 packages after removing examples that generated empty suspicious behavior graphs. They compare against rule-based, learning-based, and LLM-based detectors.

Reported results:
- Curated benchmark: precision 92.9%, recall 91.8%, F1 92.4%.
- Ablation: removing dynamic augmentation yields F1 80.8%; the paper describes this as a 12.6% decrease. Removing sensitivity scoring yields 85.3%; removing malicious-shell-command detection yields 84.3%.
- Real-world monitoring: 153,361 packages over three months; 692 PROFMAL flags; 496 confirmed and removed; the table reports 28.3% false-positive rate and 6.2% false-negative rate under the paper's stated evaluation procedure.
- Efficiency: 115.7 seconds/package without dynamic augmentation and 179.5 seconds/package with it (55.1% relative overhead).

Do not import the 92.4% F1, 28.3% FP rate, 6.2% FN rate, or per-package timing into Chain2Wire's results table. They are PROFMAL's own dataset, implementation, hardware, and evaluation protocol.

## Limitations relevant to Chain2Wire-SOC

The paper itself notes:
- Its main focus is install/import-time behavior; malicious behavior triggered only when a user later invokes a package can be missed.
- Packages that fail to execute under the authors' environment are excluded from dynamic analysis/data curation, which can select for executable examples.
- Platform dependencies, unavailable dependencies, invalid URLs, missing variables/files, and wallets can prevent behavior triggering.
- It does not address prototype pollution.
- It lacks system-level analysis and notes that benign remote downloads/executable file actions can generate false positives.
- It relies on multiple third-party analysis tools, whose errors can propagate.
- The reported real-world false-positive calculation should be read using the paper's own denominator and annotation procedure, not casually equated with a standard held-out FPR.

Additional replication question: the paper describes ten-fold cross-validation but the split unit is not sufficiently clear from the evaluated sections inspected so far to conclude that all related package versions, forks, source families, and copied fragments were grouped. The Chain2Wire benchmark should explicitly group related versions and source families before splitting and record the split-manifest hash.

## Direct mapping to Chain2Wire

| PROFMAL design | Chain2Wire component | Extension / difference |
|---|---|---|
| Install-script / entry-file analysis | M2 package-hook and code-graph extractors | Carry PR, commit, dependency, build, and container IDs through the event envelope. |
| CPG, call graph, object-sensitive resolution | M2 heterogeneous code graphs | Retain typed syntax, call, hook, and dependency edges; state CFG/DFG approximation limits. |
| Dynamic resolution merged into behavior graph | M4 fixed sandbox/strace evidence | Keep attempted syscall, successful connect, and sinkhole-confirmed transfer separate. |
| Graph classifier | Optional HeteroGNN head | Do not claim trained-model performance until a manifest-approved corpus exists. |
| Package-level maliciousness label | M3 flow alert + M5 correlated incident | Do not treat an anomaly score, protocol, or drift observation as a malicious label. |
| Final detection output | M5 Investigator/Challenger/Judge | Deterministic verification and explicit provenance are required for escalation; ambiguity routes to human review. |

## Proposed research gap (working, to be validated)

PROFMAL fuses static and package-runtime evidence at the package behavior-graph layer. Chain2Wire proposes to test whether a separately auditable provenance chain connecting code/package/contract evidence, build/container identity, payload-free encrypted-flow context, and deterministic verification can support better multi-stage SOC decisions than isolated alerts or text-only triage.

The potential distinction is not simply "add more features". It is a stricter evidence model:
- cross-layer links are created only by explicit identifiers or exact evidence references, never temporal closeness alone;
- runtime proof separates attempted connection, successful connection, and independently measured application bytes;
- HARNESS_ERROR, TIMEOUT, and INCONCLUSIVE cannot be mapped to a benign result;
- drift is explicitly a distribution-change observation, not a maliciousness verdict;
- SOC policy stores Investigator/Challenger/Judge reasoning against typed evidence and preserves a human-review path.

This gap needs a wider related-work search before making a novelty claim in an IEEE submission.

## Reproduction questions to answer before citing results

1. Can the authors' dataset package identifiers, file hashes, version lineages, and source fragments be recovered so group leakage can be evaluated?
2. What exact malicious/benign label adjudication and annotation evidence is distributed?
3. Are the package source archives and runtime traces legally redistributable or reusable for research?
4. Can the authors' static/dynamic pipelines be run from released code under free compute, without real hostile package execution?
5. How are platform-dependent and non-executable packages represented in false-negative and exclusion accounting?
6. Can a reduced safe synthetic benchmark reproduce the static-to-dynamic graph augmentation mechanism without executing third-party code?

## Figures worth studying (do not copy into our paper)

- PROFMAL Figure 4 (architecture): inspires our own original layered evidence-path diagram.
- Its motivating examples (static/dynamic resolution mismatch): motivates an original controlled scenario matrix.
- Its ablation table: motivates a pre-registered component-removal matrix.
- Its threat/limitations section: motivates our failure analysis and exclusion reporting.

Our paper must create original diagrams and cite the source; do not paste its copyrighted figures.
