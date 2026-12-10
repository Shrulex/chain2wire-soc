# Critical reading: MalPacDetector

**Paper:** Jian Wang, Zhen Li, Jixiang Qu, Deqing Zou, Shouhuai Xu, Ziteng Xu, Zhenwei Wang, and Hai Jin, “MalPacDetector: An LLM-Based Malicious NPM Package Detector,” *IEEE Transactions on Information Forensics and Security*, vol. 20, pp. 6279–6291, 2025.  
**DOI:** [10.1109/TIFS.2025.3580336](https://doi.org/10.1109/TIFS.2025.3580336).  
**IEEE record:** [Document 11037372](https://ieeexplore.ieee.org/document/11037372/).  
**Author-version access:** [ResearchGate full-text record](https://www.researchgate.net/publication/392743971_MalPacDetector_An_LLM-Based_Malicious_NPM_Package_Detector) · [Academia copy](https://www.academia.edu/144078102/MalPacDetector_An_LLM_Based_Malicious_NPM_Package_Detector).  
**Review date:** 2026-12-10.

## Method and reported evidence

MalPacDetector uses an LLM to identify malicious-code fragments and generate reusable behaviour-oriented features. The authors describe AST-based analysis to map candidate code elements and feature extraction over target NPM packages, followed by machine-learning-based classification. This is a package detector, not a multi-source SOC evidence-correlation system.

The author-version text describes **MalnpmDB** as containing 3,258 malicious packages across seven attack types and 4,051 benign packages. The author-version reports 98.0% precision, 1.3% false-positive rate, 7.5% false-negative rate and 95.2% F1-measure. The IEEE Xplore abstract separately reports 39 previously unknown malicious packages confirmed by the npm security team. These figures are paper-reported results on the authors' dataset and evaluation, not Chain2Wire-SOC performance.

## Important threat to validity: feature-generation leakage

The author-version's own threat-to-validity discussion states that all malicious samples in MalnpmDB were used to generate the LLM feature set before the subsequent training/test division. The authors therefore say that the resulting training and test sets cannot be guaranteed to be completely independent.

This does not invalidate every result, but it is a material limitation when interpreting the reported test performance. Any replication or comparator should document when the feature vocabulary is created and ensure it is derived from training data only, or separately report the effect of transductive feature generation.

## Fit and limits for Chain2Wire-SOC

**Useful contribution:** a concrete reference for LLM-assisted package feature engineering and a purpose-built NPM benchmark with explicit attack-type coverage.

**What it does not provide:** build/commit/container provenance, encrypted-flow context, independent runtime byte-transfer corroboration, Solidity/EVM verification, or an evidence-gated SOC disposition. It is therefore a supporting package-analysis comparator, not the best overall base paper.

**Project decision:** retain MalPacDetector in related work and use its dataset-construction and feature-generation discussion when designing package-level evaluation. Do not import its reported precision/F1 into Chain2Wire claims. Given the zero-purchase requirement, any local package baseline should remain deterministic/offline unless an explicitly free, non-billing model route is separately approved; no paid LLM API is needed for the project.

## Access and reuse note

The author-version text surfaced in the accessible full-text copies carries an explicit **Creative Commons Attribution 4.0 (CC BY 4.0)** notice. IEEE Xplore also labels the article record as under a Creative Commons licence. Attribute the authors, preserve the DOI and licence notice, and distinguish the pre-publication author version from the final publisher PDF. No binary has been copied into this branch because the current file-transfer path did not successfully retrieve the original PDF bytes; the repository retains source links only.
