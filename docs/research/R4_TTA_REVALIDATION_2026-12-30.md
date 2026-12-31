# R4 — TTA revalidation and adversarial poisoning stress

**Latest exact-main run:** [TQH-C2 held-out encrypted-flow TTA evaluation #52828356775](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356775)  
**Exact main SHA:** `663d31c5ccd56cc061fcdbb6932859dc3ef9583d`  
**Artifact:** [#18271519959](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356775/artifacts/18271519959)  
**Artifact ZIP SHA-256:** `b5e79d593b1a5b5bd63c7d91b13bd296fb684726d33cef3128f661666774f8e3`  
**Report JSON SHA-256:** `327783032e642b1cfadef2d65129f423ab5ff54f39ea220b8cc485fffea7c136`  

The prior run `#52773674114` remains a historical replication. The current-main artifact reproduces the same primary performance and poisoning conclusions.

## Held-out profile result

The evaluation contains 11,528 TQH-C2 Testbed-D flows (9,564 benign, 1,964 malicious C2). Frozen, pseudo-label-gated and quarantine-without-review scoring all retain identical detection metrics:

| Metric | Result |
|---|---:|
| Recall | 2.2912% |
| False-positive rate | 1.3384% |
| Precision | 26.0116% |
| F1 | 0.0421 |
| Median post-onset classifier alert delay | 234.93 s |
| P95 post-onset classifier alert delay | 955.57 s |

The frozen detector has 45 true positives, 1,919 false negatives, 128 false positives and 9,436 true negatives. Group-bootstrap 95% intervals are 0–2.8697% for recall, 1.1592–1.4874% for FPR, and 0–5.3731% for F1. KSWIN seed variation did not change detection metrics.

## Poisoning stress

A separate forced-drift replay attempted 9,820 attack updates (1,964 attack rows per round across five rounds):

- Confidence-only self-training accepted 100 malicious updates (1.0183% of attempted attack updates).
- Durable quarantine staged 256 candidates; 5,184 capacity rejections were recorded.
- One authorized rollback removed all pending candidates.
- Zero quarantine candidates were committed; zero remained pending after rollback.
- Trusted-feedback control accepted zero malicious updates.

In the ordinary held-out replay, the pseudo-label gate accepted three attack updates; durable quarantine staged 23 candidates and applied none because no authenticated reviewer was present. The oracle-confirmed-benign arm is a non-deployable upper bound, not an available feedback source.

## Decision

**R4 remains NEGATIVE for adaptation efficacy.** Quarantine is a safety control, not detection lift. TTA remains disabled from scorer use.
