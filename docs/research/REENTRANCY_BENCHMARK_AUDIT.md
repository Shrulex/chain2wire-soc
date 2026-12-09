# Reentrancy Detection Tools in the Age of LLMs — Dataset Audit

**Status: strong real-world reentrancy candidate, not admitted for Chain2Wire training.**

Audit date: 2026-12-09

## 1. Published benchmark identity

- Companion repository: https://github.com/ca-foscari-reentrancy-research-group/reentrancy-detection-llms
- Inspected repository `main` commit: `d7c9496121931cff7c55b2047d18fb048fefe2cb`.
- Final paper: *Reentrancy Detection in the Age of LLMs*, IEEE DSN 2026, DOI: https://doi.org/10.1109/DSN69566.2026.00050.
- IEEE Xplore lists the publication as added 2026-07-08; the conference took place 2026-06-22 to 2026-06-25.

The final published abstract reports:
- Aggregated Benchmark: **432 real-world Solidity contracts**.
- Reentrancy Scenarios Dataset (RSD): **143 handcrafted minimal working examples**.

These final publication counts match the checked-in source structure observed in the companion repository: 120 files under `benchmarks/aggregated-benchmark/src/reentrant`, 312 under `.../src/safe`, and 143 under `benchmarks/RSD/src`.

## 2. README version drift

The companion repository README is stale relative to the final published paper:
- its opening section still says 436 aggregated contracts (122 reentrant, 314 safe);
- its opening RSD summary says 154;
- a later README section says 150 RSD examples;
- the final IEEE paper reports 432 and 143.

For any future experiment, cite and use the final paper's 432/143 counts, pin the exact Git commit, and preserve the local file inventory. The old README figures should not be repeated as the final benchmark size. This is documentation drift, not evidence that four source files are missing from the current final benchmark.

## 3. Label quality and task fit

The paper and repository describe a manually verified reentrancy systematization and two distinct tasks:
- the 432-contract aggregated set is the more suitable candidate for a real-world Reentrancy classification benchmark;
- the 143-example RSD is a controlled scenario challenge set and should not be used as a population-representative benchmark.

This candidate covers reentrancy, not the full Chain2Wire cross-layer provenance hypothesis or all smart-contract weakness types. Preserve the paper's exact scope: "safe" means not reentrant under the stated systematization, not free of all vulnerabilities.

## 4. Licensing and provenance

The repository README says source files are included only where permissible under their original licences. The companion repository has no top-level `LICENSE` file or recognised repository-wide licence in the inspected metadata. Therefore:
- do not assume the whole source tree is available under an open licence;
- preserve source origin IDs and the CGT/HuangGai/Reentrancy Study lineage;
- inspect each file's SPDX header and upstream source licence before copying or redistributing it;
- exclude any source with unclear reuse rights from a derived training corpus.

## 5. Admission decision

This is a strong candidate for future real-world reentrancy evaluation because the published work describes manual label review and the final file counts align with the paper. It is **not admitted** until a pinned, per-file provenance/licence inventory exists and source reuse rights are resolved.

No contract sources were imported into Chain2Wire-SOC, no public dataset manifest was marked verified, and no model was trained from this benchmark.

## References

1. Spanò et al., *Reentrancy Detection in the Age of LLMs*, IEEE DSN 2026, DOI 10.1109/DSN69566.2026.00050: https://ieeexplore.ieee.org/abstract/document/11593389
2. Companion source repository: https://github.com/ca-foscari-reentrancy-research-group/reentrancy-detection-llms
