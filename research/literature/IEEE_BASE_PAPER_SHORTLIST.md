# IEEE base-paper shortlist for Chain2Wire-SOC

**Review note (14 December 2026):** the repository's dual-runtime engineering work has advanced since the initial screening. This bibliography is a curated, DOI-linked literature map—not a systematic review, novelty proof, or reproduction of cited results. Recheck bibliographic metadata, final publication versions and exact author-manuscript licences through publisher/author records before manuscript submission. All reported paper metrics remain attributed to the original authors and are not Chain2Wire results.

**Screened:** 12 December 2026; repository reconciliation 14 December 2026  
**Scope:** provenance-based intrusion detection, cross-source correlation, malicious package analysis, encrypted-traffic analysis, and SOC alert intelligence. This is a focused engineering literature shortlist, not a systematic review or proof of novelty.

## Recommendation

**Overall architectural base: CrossHound** — *Multi-Source Provenance Correlation for Advanced Persistent Threat Detection and Investigation*, IEEE Transactions on Information Forensics and Security, Vol. 21, pp. 8750–8765 (2026), DOI [10.1109/TIFS.2026.3734719](https://doi.org/10.1109/TIFS.2026.3734719), [IEEE Xplore record](https://ieeexplore.ieee.org/abstract/document/11695229).

CrossHound is the closest whole-system foundation because it investigates correlation between host and network provenance and reconstruction of multi-source attack paths. Its authors report evaluations on OpTC and LANL, with 3–18% higher F1 than compared baselines, 29% fewer false positives, and reconstruction of 97% of OpTC attack steps. Those figures belong to the CrossHound paper and datasets; they are not Chain2Wire results.

**Package-analysis sub-base: ProfMal** — *Detecting Malicious NPM Packages by the Synergy between Static and Dynamic Analysis*, 40th IEEE/ACM International Conference on Automated Software Engineering (ASE 2025), DOI [10.1109/ASE63991.2025.00042](https://doi.org/10.1109/ASE63991.2025.00042), [IEEE Xplore record](https://ieeexplore.ieee.org/abstract/document/11334642), [author-hosted PDF](https://chenbihuan.github.io/paper/ase25-huang-profmal.pdf).

ProfMal grounds the static/dynamic package-behaviour graph subsystem, but it is not an adequate base for the whole SOC architecture.

## Six primary IEEE papers

### 1. CrossHound — multi-source provenance correlation

- **Venue / year:** IEEE Transactions on Information Forensics and Security, 2026, Vol. 21, pp. 8750–8765.
- **DOI / record:** [10.1109/TIFS.2026.3734719](https://doi.org/10.1109/TIFS.2026.3734719) · [IEEE Xplore](https://ieeexplore.ieee.org/abstract/document/11695229).
- **Method:** decoupled host- and network-provenance anomaly analysis; cross-source correlation using IP/port flow identity plus a temporal window; attack-path reconstruction formulated as a Steiner Tree Problem.
- **Reported evidence:** OpTC and LANL evaluation; the IEEE abstract reports 3–18% higher F1 than the compared state-of-the-art methods, 29% fewer false positives, and 97% of OpTC attack steps reconstructed.
- **Relevance:** closest match to cross-source telemetry and attack investigation.
- **Critical distinction:** inspected reference implementation investigate/match.py constructs source/destination endpoint pairs from host FLOW records and matches network flows when the endpoint pair agrees and timestamps fall within a dataset-specific window. This is not arbitrary time-only matching. Chain2Wire instead makes exact identifiers/evidence references the production edge contract and treats temporal proximity as context, not proof of a causal link. Compare precision, recall and evidence coverage under clock skew, NAT, endpoint reuse, missing IDs and delayed events; do not assume either policy is universally superior.
- **Reproduction limits:** the inspected public code expects a legacy Python/PyTorch CUDA stack. No root-level LICENSE file was found at the inspected repository paths. Do not copy its code, data, weights or figures without rights review.
- **PDF status:** IEEE Xplore publisher record is available; no openly redistributable full author PDF was verified in this screening. Use institutional access or request an author copy.

### 2. ProfMal — static and dynamic malicious-package analysis

- **Venue / year:** 40th IEEE/ACM International Conference on Automated Software Engineering, ASE 2025.
- **DOI / record:** [10.1109/ASE63991.2025.00042](https://doi.org/10.1109/ASE63991.2025.00042) · [IEEE Xplore](https://ieeexplore.ieee.org/abstract/document/11334642).
- **PDF:** [author-hosted 13-page paper](https://chenbihuan.github.io/paper/ase25-huang-profmal.pdf).
- **Method:** static object-sensitive program analysis builds behaviour graphs; dynamic analysis resolves statically unresolved calls; a heterogeneous graph classifier predicts malicious package behaviour.
- **Reported evidence:** the authors report 92.4% F1 on their curated benchmark and 496 newly confirmed malicious npm packages during a three-month deployment. These are paper-reported results, not reproduced here.
- **Relevance:** strongest method reference for package/code graph analysis and complementing static evidence with observed behaviour.
- **Limitations to examine:** benchmark construction and package-family leakage; execution coverage and environment-dependent triggers; whether dynamic behaviour is observable for packages that fail to execute; deployment false-positive/false-negative definitions.
- **How Chain2Wire differs:** cross-repository PR/build/container lineage, privacy-bounded flow context, deterministic verification outcomes, Solidity verification, and evidence-backed SOC adjudication.
- **PDF status:** author-hosted copy was identified; a redistribution licence was not confirmed. Link to it rather than mirroring it.

### 3. DySec — runtime package behaviour with eBPF

- **Venue / year:** IEEE Transactions on Information Forensics and Security, 2026, Vol. 21, pp. 1316–1331.
- **DOI / record:** [10.1109/TIFS.2026.3654388](https://doi.org/10.1109/TIFS.2026.3654388) · [IEEE Xplore](https://ieeexplore.ieee.org/document/11352995).
- **Author preprint:** [arXiv record](https://arxiv.org/abs/2503.00324) · [v1 PDF](https://arxiv.org/pdf/2503.00324).
- **Method:** eBPF kernel- and user-level probes observe PyPI package-installation behaviour; the paper describes system-call, network, filesystem/resource and installation-pattern features.
- **Relevance:** informs the runtime evidence layer and the distinction between attempted connections, accepted connections and actual transfer evidence.
- **Limitations to examine:** required privileges and Linux kernel support, package execution safety, trigger coverage, reproducibility, dataset sampling and label quality.
- **How Chain2Wire differs:** current M4 is a fixed-fixture verifier; it is not an arbitrary package execution sandbox and does not implement DySec's eBPF runtime model.
- **PDF status:** the arXiv v1 is an author preprint, not the final IEEE publisher file. The prior rights screen records a CC BY 4.0 notice for v1; re-check the exact licence/version and preserve its notice before redistributing. No binary is included in this branch.

### 4. HyperVision — unknown encrypted malicious-traffic detection

- **Venue / year:** IEEE/ACM Transactions on Networking, Vol. 32, Issue 4, August 2024, pp. 2972–2987.
- **DOI / record:** [10.1109/TNET.2024.3370851](https://doi.org/10.1109/TNET.2024.3370851) · [IEEE Xplore](https://ieeexplore.ieee.org/document/10474390).
- **Author copy:** [PDF](https://lovexl-oss.oss-cn-beijing.aliyuncs.com/halo/24-TON-Flow_Interaction_Graph_Analysis_Unknown_Encrypted_Malicious_Traffic_Detection.pdf).
- **Method:** unsupervised graph learning over flow-interaction patterns to identify unknown encrypted malicious-traffic patterns.
- **Reported evidence:** the IEEE abstract describes real-world experiments involving 140 attacks, a 13.9% accuracy improvement over compared methods, 15.82 Mpps throughput and 0.29-second average detection latency.
- **Relevance:** encrypted-flow interaction analysis and unknown-pattern detection.
- **Limitations to examine:** dataset/attack composition, definition of unknown, flow graph construction, deployment throughput assumptions and whether its labels/task align with Chain2Wire.
- **How Chain2Wire differs:** current M3 has payload-free flow features and a drift-context path; drift is not a maliciousness verdict, and no real encrypted-traffic benchmark has been run.
- **PDF status:** the author copy states personal use is permitted and republication/redistribution requires IEEE permission. Do not mirror it.

### 5. MalPacDetector — LLM-generated features for malicious npm package detection

- **Venue / year:** IEEE Transactions on Information Forensics and Security, Vol. 20, pp. 6279–6291 (2025); IEEE publication date: 16 June 2025.
- **DOI / record:** [10.1109/TIFS.2025.3580336](https://doi.org/10.1109/TIFS.2025.3580336) · [IEEE Xplore](https://ieeexplore.ieee.org/document/11037372/).
- **Author manuscript:** [13-page public full-text author version](https://www.researchgate.net/publication/392743971_MalPacDetector_An_LLM-Based_Malicious_NPM_Package_Detector/fulltext/6851131f11be4823fbdeeeae/MalPacDetector-An-LLM-Based-Malicious-NPM-Package-Detector.pdf). The manuscript itself states CC BY 4.0; this is not the final IEEE publisher-formatted PDF.
- **Method:** an LLM iteratively identifies malicious code fragments and summarises behaviours into features; AST elements and a learned classifier are then used to score target packages.
- **Dataset / reported evidence:** MalnpmDB contains 3,258 malicious and 4,051 benign packages. The authors manually checked malicious samples with two researchers (a third reviewer in disagreements); the benign class was selected from the top 5,000 popular packages using the heuristic that popular packages are likely community-scrutinised. The authors report 98.0% precision, 1.3% FPR, 7.5% FNR and 95.2% F1 under stratified four-fold cross-validation, plus 39 previously unknown packages confirmed by npm. These are paper-reported results, not Chain2Wire measurements.
- **Method implementation:** the evaluated feature-generation experiments use GPT-3.5, YAKE! keyword extraction and Babel/AST analysis. The authors report that GPT-4 and DeepSeek-R1 identify more malicious behaviours, but many do not become new features after their frequency threshold.
- **Relevance:** a strong package-risk feature-generation comparator and useful counterpoint to hand-authored static sink rules.
- **Authors' stated limitations:** advanced code obfuscation (e.g. complex compression) can defeat AST feature extraction; static analysis has limited coverage of dynamic behaviours and sometimes needs manual review for unknown domains/scripts; the authors say Python results are materially weaker because their malicious Python examples are fewer and less diverse.
- **Evaluation cautions for Chain2Wire:** benign labels are heuristic rather than manually adjudicated to the same standard as malicious labels; four-fold stratification is not equivalent to package-family/maintainer-grouped or temporal holdout; confirm split construction and package lineage before treating reported scores as comparable. Popular-package selection can also leave residual malicious or compromised versions. The 39 real-world removals are manually reviewed findings, not a precision estimate for all 269,175 analysed packages.
- **How Chain2Wire differs:** current static candidates are deterministic parser/rule context and do not make an LLM vulnerability verdict. Candidate evidence is hash-only in SOC storage; no model score or detection-performance result is claimed.
- **PDF status:** the ResearchGate-hosted author version is explicitly marked CC BY 4.0 and includes the licence notice. The direct file could not be retrieved by this execution environment, so no binary has been mirrored; use the author-version link and preserve attribution if redistributing a copy.

### 6. Alert2Vec — heterogeneous alert-intelligence graphs

- **Venue / year:** IEEE Transactions on Dependable and Secure Computing, Vol. 23, Issue 1, Jan.–Feb. 2026, pp. 655–669. Publication date listed by IEEE: 15 September 2025.
- **DOI / record:** [10.1109/TDSC.2025.3609834](https://doi.org/10.1109/TDSC.2025.3609834) · [IEEE Xplore](https://ieeexplore.ieee.org/abstract/document/11164361).
- **Method:** constructs a heterogeneous Alert Intelligence Graph and uses subgraph properties to create alert embeddings for classifying threat levels across network- and host-level alert sources.
- **Relevance:** alert overload, multi-source alert correlation and SOC analyst prioritisation.
- **Limitations to examine:** the paper's threat labels and semi-/fully automatic labelling, graph construction assumptions, transfer to new alert sources and false-negative cost.
- **How Chain2Wire differs:** Chain2Wire's Investigator/Challenger/Judge stage must ground disposition in explicit evidence and deterministic verification states, not merely an alert embedding or risk score.
- **PDF status:** IEEE Xplore record is available; no lawful public author PDF was confirmed in this screening. Use institutional access or request an author copy.

## Additional relevant IEEE work

- **A Smart Contract Vulnerability Detection Mechanism Based on Deep Learning and Expert Rules**, IEEE Access (2023), DOI [10.1109/ACCESS.2023.3298048](https://doi.org/10.1109/ACCESS.2023.3298048), [IEEE Xplore](https://ieeexplore.ieee.org/document/10190630). Relevant to learned contract detection plus expert-rule/EVM checking. The surfaced author-version notice states CC BY-NC-ND 4.0; do not modify it and verify the exact licence before sharing a copy.
- **Ppin: Anomaly-Based Intrusion Detection on Provenance Graph via Behavior Pattern Mining**, IEEE Transactions on Dependable and Secure Computing (2026), DOI [10.1109/TDSC.2026.3710034](https://doi.org/10.1109/TDSC.2026.3710034). Relevant to provenance graph behaviour patterns and causal context.
- **TUMBLER: Long-term Practical Provenance-based Intrusion Detection System via Hybrid Ensemble Learning**, IEEE Transactions on Dependable and Secure Computing (2026), DOI [10.1109/TDSC.2026.3735452](https://doi.org/10.1109/TDSC.2026.3735452). Relevant to long-term deployment and temporal adaptation.
- **SheepHunter: Reducing False Positives in Provenance-Based Intrusion Detection Systems**, IEEE Transactions on Information Forensics and Security (2026), DOI [10.1109/TIFS.2026.3734778](https://doi.org/10.1109/TIFS.2026.3734778). Relevant to false-positive control.
- **Pegasus: Accelerating Provenance Graph-based Intrusion Detection Methods**, IEEE CSCWD (2025), DOI [10.1109/CSCWD64889.2025.11033670](https://doi.org/10.1109/CSCWD64889.2025.11033670). Relevant to graph processing efficiency.

## Further IEEE comparators (screened toward a 20-paper corpus)

- **MalGuard: Malicious Package Detection Based on Dual Validation of Rule Scanning and Large Language Model**, 2025 IEEE 10th International Conference on Data Science in Cyberspace, DOI [10.1109/DSC67331.2025.00044](https://doi.org/10.1109/DSC67331.2025.00044), [IEEE Xplore](https://ieeexplore.ieee.org/abstract/document/11360395). Combines static YARA/Semgrep screening with LLM context reasoning and rule evolution for npm/PyPI. Useful comparator for rule-plus-LLM review; evaluate model/prompt drift, reproducibility, generated-rule safety and whether reported “unknown” sample splits are package-family disjoint.
- **Detecting Python Malware in the Software Supply Chain with Program Analysis (HERCULE)**, 2025 IEEE/ACM ICSE-SEIP, DOI [10.1109/ICSE-SEIP66354.2025.00024](https://doi.org/10.1109/ICSE-SEIP66354.2025.00024), [IEEE Xplore](https://ieeexplore.ieee.org/document/11121698). Inter-package analysis and dependency context aim to reduce false positives in PyPI malware screening. Particularly relevant to package lineage and transitive dependencies; do not assume absence of detection means benign.
- **ContractScanner: Detecting and Localizing Vulnerabilities of Smart Contracts via Graph-Based Semantic Modeling of Source Code**, IEEE Transactions on Network Science and Engineering (2025 online publication), DOI [10.1109/TNSE.2025.3583926](https://doi.org/10.1109/TNSE.2025.3583926), [IEEE Xplore](https://ieeexplore.ieee.org/document/11054301). Uses semantic slicing, heterogeneous program graphs, GIN classification and graph-autoencoder localization. Useful Solidity graph/localization comparator; benchmark label quality and contract-family leakage need audit.
- **VulDet: Smart Contract Vulnerability Detection Based on Graph Attention Networks**, 2023 2nd International Conference on Artificial Intelligence and Blockchain Technology, DOI [10.1109/AIBT57480.2023.00024](https://doi.org/10.1109/AIBT57480.2023.00024), [IEEE Xplore](https://ieeexplore.ieee.org/document/10248062). Combines contract-graph features and security-domain node annotations with GAT. Relevant to graph encoding; inspect its limited vulnerability-category scope and train/test source overlap before comparison.
- **LLM Assisted Dual-View Awareness Framework for Smart Contract Vulnerability Detection**, 2025 IEEE 36th International Symposium on Software Reliability Engineering, DOI [10.1109/ISSRE66568.2025.00022](https://doi.org/10.1109/ISSRE66568.2025.00022), [IEEE Xplore](https://ieeexplore.ieee.org/document/11229499). Pairs RAG/LLM semantic reasoning with a GNN structural view. Useful comparator for analyst-facing semantic context versus deterministic verification; report LLM dependence separately from reproducible evidence.
- **UCGVulDetector: A Unified Contract Graph-Based Framework for Enhanced Smart Contract Vulnerability Detection**, 2025 11th International Conference on Computer and Communications, DOI [10.1109/ICCC68654.2025.11438026](https://doi.org/10.1109/ICCC68654.2025.11438026), [IEEE Xplore](https://ieeexplore.ieee.org/abstract/document/11438026). Builds pruned heterogeneous Solidity graphs across control/data/state-slot relations and aligns vulnerability semantics. A graph-representation comparator; evaluate the authors' data-split and augmentation assumptions before adopting.
- **Automated Vulnerability Detection in Smart Contracts using Control Flow Graphs and Machine Learning (SmartCFG)**, 2024 Annual Computer Security Applications Conference Workshops, DOI [10.1109/ACSACW65225.2024.00037](https://doi.org/10.1109/ACSACW65225.2024.00037), [IEEE Xplore](https://ieeexplore.ieee.org/document/10917792). Uses optimized bytecode CFGs and supervised ML. Relevant as a bytecode-only baseline distinct from source-level analysis; check compiler/version and benchmark-label dependencies.
- **A Heterogeneous Graph and Multi-Feature Fusion Based Framework for Smart Contract Vulnerability Detection (HF-Sec)**, 2025 International Joint Conference on Neural Networks, DOI [10.1109/IJCNN64981.2025.11227855](https://doi.org/10.1109/IJCNN64981.2025.11227855), [IEEE Xplore](https://ieeexplore.ieee.org/abstract/document/11227855). Uses heterogeneous contract graphs, multi-source attention, graph transformers and feature fusion. Useful graph feature-fusion comparator; the surfaced dataset is modest (423 vulnerable and 2,742 non-vulnerable contracts), so split and sample lineage require inspection.
- **VulCrosser: Smart Contract Vulnerability Detection Based on Complex Network Analysis in Interactive Scenarios**, 2025 IEEE International Conference on Blockchain Technology and Information Security, DOI [10.1109/ICBCTIS66509.2025.11387622](https://doi.org/10.1109/ICBCTIS66509.2025.11387622), [IEEE Xplore](https://ieeexplore.ieee.org/abstract/document/11387622). Models cross-contract call chains with a dependency graph and heterogeneous GNN. Relevant to interaction-level Solidity analysis, but do not transfer its reported contract-level metrics to Chain2Wire's SOC-level provenance task.

## Reading order and synthesis

1. CrossHound — whole-system provenance correlation and path reconstruction.
2. ProfMal — static/dynamic package behaviour graphs.
3. MalPacDetector — LLM-generated package security features.
4. DySec — runtime syscall/network evidence.
5. HyperVision — encrypted-flow interaction graphs.
6. Alert2Vec — SOC alert graph and prioritisation.
7. Liu et al. — smart-contract detection and deterministic checks.

The proposed contribution is not “a combination of five papers.” The testable question is whether **explicit identity/evidence-reference joins plus independently measured deterministic verification** improve the precision and auditability of cross-layer SOC decisions, and what data coverage/recall is sacrificed. The current implementation has engineering contracts for some of these mechanisms, but no public benchmark evidence yet supports a performance claim.

## Additional 2026 package-dataset methodology (not an IEEE base-paper substitute)

Two recent studies are useful as evaluation-design references rather than replacements for the five IEEE papers:

- **Metadata Compressibility and Evaluation Bias in Malicious Package Detection for NPM and PyPI** (2026): the authors explicitly distinguish presumed-benign samples from verified benign packages and group related packages/maintainers/name-similarity families before splitting. Link: [MDPI article](https://www.mdpi.com/2624-800X/6/5/160).
- **Version context and control construction in machine learning detection of malicious package updates across npm and PyPI** (2026): the study pairs a malicious release with the package's preceding version as a candidate control, and uses package-grouped and temporal evaluation. Link: [Scientific Reports article](https://www.nature.com/articles/s41598-026-71750-5).

These papers reinforce the need to preserve “presumed benign” semantics, deduplicate package lineage, and use temporal holdouts. They do not admit any dataset to Chain2Wire, and their metrics are not project results.


## Supplementary dataset-correction and label-provenance reference (not counted in the 20-paper shortlist)

### A New Hope for DARPA OpTC

- **Venue / year:** 18th Cyber Security Experimentation and Test Workshop, ACSAC 2025 Workshops; IEEE Xplore record added 9 March 2026.
- **DOI / record:** [10.1109/ACSACW69556.2025.00064](https://doi.org/10.1109/ACSACW69556.2025.00064) · [IEEE Xplore](https://ieeexplore.ieee.org/abstract/document/11417997).
- **Dataset:** [Corrected OpTC Version 1.0](https://doi.org/10.57745/UXCWOC), deposited 28 January 2026; [project page](https://correctedoptc.inria.fr/).
- **Contribution:** reports identifier/actorID correction and host/network attack labels; the presentation describes three correction passes and compares IDS outcomes under different label sets.
- **Critical label limitations:** network labeling uses C2/compromised-client context and manually verified Zeek selection; some C2-pattern-similar clients without eCAR are labelled malicious. Host labels use malware-agent PIDs and process-tree propagation. The authors identify three-level malicious / related-to-malicious / benign labels as future work. Preserve unknowns and label-generation provenance, and test leakage from known PID/C2 context.
- **Use in Chain2Wire:** dataset-methodology and label-sensitivity comparator; not proof of ground-truth completeness or Chain2Wire performance. The Data Gouv deposit says Custom Dataset Terms and consists of large daily TAR files. Do not acquire or redistribute until terms and bounded-slice feasibility are reviewed.
- **PDF rights:** the accessible CSET PDF is a slide deck. The paper remains linked only; no binary has been mirrored. See the [PDF access and rights register](PDF_ACCESS_AND_RIGHTS_REGISTER.md) and [corrected OpTC gate](../../docs/research/CORRECTED_OPTC_DATASET_GATE_2026-12-14.md).