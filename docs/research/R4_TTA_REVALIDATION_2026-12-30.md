# R4 — TTA revalidation and adversarial poisoning stress

**Run:** [TQH-C2 held-out encrypted-flow TTA evaluation #52773674114](https://github.com/Shrulex/chain2wire-soc/actions/runs/52773674114)  
**Exact main SHA:** `e9707607bda2209c4671f6be1e5cb614d8571176`  
**Artifact:** [#18251295303](https://github.com/Shrulex/chain2wire-soc/actions/runs/52773674114/artifacts/18251295303)  
**Artifact ZIP SHA-256:** `6a37af35f84c0c2c07cbf58ac867b1927e3befc78550172735320965ac872936`  
**Report JSON SHA-256:** `d40c38eef99ed9782e9c7c84c44d2c33fdfe321bb77aaddc2de5b605160293e1`

## Held-out profile result

The evaluation contains 11,528 TQH-C2 Testbed-D flows (9,564 benign, 1,964 malicious C2). Frozen, pseudo-label-gated and quarantine-without-review scoring all retain the same detection metrics:

| Metric | Result |
|---|---:|
| Recall | 2.2912% |
| False-positive rate | 1.3384% |
| Precision | 26.0116% |
| F1 | 0.0421 |
| Median post-onset classifier alert delay | 234.93 s |
| P95 post-onset classifier alert delay | 955.57 s |

The frozen detector has 45 true positives, 1,919 false negatives, 128 false positives and 9,436 true negatives. Group-bootstrap 95% intervals are 0–2.8697% for recall, 1.1592–1.4874% for FPR, and 0–5.3731% for F1. The KSWIN seed comparison did not change frozen, pseudo-label or quarantine detection metrics.

## Poisoning stress

A separate forced-drift replay attempted 9,820 attack updates (1,964 attack rows per round across five rounds):

- Confidence-only self-training accepted 100 malicious updates (1.0183% of attempted attack updates).
- Durable quarantine staged 256 candidates; 5,184 capacity rejections were recorded.
- One authorized rollback removed all pending candidates.
- Zero quarantine candidates were committed; zero remained pending after rollback.
- Trusted-feedback control accepted zero malicious updates.

In the ordinary held-out replay, the pseudo-label gate accepted three attack updates; the durable quarantine staged 23 candidates and applied none because no authenticated reviewer was present. The oracle-confirmed-benign arm is an explicitly non-deployable upper bound and is not evidence of an available production feedback source.

## Decision

**R4 remains NEGATIVE for adaptation efficacy.** The quarantine is a safety control, not an improvement to detector recall or false-positive rate. TTA remains disabled from scorer use. No threshold or acceptance gate was relaxed, and no detection lift is claimed.
