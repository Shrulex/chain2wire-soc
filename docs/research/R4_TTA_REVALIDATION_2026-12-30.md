# R4 — TTA revalidation and adversarial poisoning stress

**Latest exact-main run:** [TQH-C2 held-out encrypted-flow TTA evaluation #52828356775](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356775)  
**Exact main SHA:** `663d31c5ccd56cc061fcdbb6932859dc3ef9583d`  
**Artifact:** [#18271519959](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356775/artifacts/18271519959)  
**Artifact ZIP SHA-256:** `b5e79d593b1a5b5bd63c7d91b13bd296fb684726d33cef3128f661666774f8e3`  
**Report JSON SHA-256:** `327783032e642b1cfadef2d65129f423ab5ff54f39ea220b8cc485fffea7c136`  

The prior run `#52773674114` remains a historical replication. The current-main artifact reproduces the same primary performance and poisoning conclusions.

## 1 January 2027 exact-main rerun

**Exact main SHA:** `a9abc98ccb474273fb3d4523e314c965a54f038e`  
**Workflow:** [TQH-C2 held-out encrypted-flow TTA evaluation #53172457174](https://github.com/Shrulex/chain2wire-soc/actions/runs/53172457174) — passed.  
**Artifact:** [tqh-c2-held-out-tta-results #18415390602](https://github.com/Shrulex/chain2wire-soc/actions/runs/53172457174/artifacts/18415390602).  
**Artifact ZIP SHA-256:** `74616461d2848fbd9e0fd6648cad626f51625d6eaf32726f5c8d8a3d6887ac52`.

The exact-main rerun reproduces the primary result on 11,528 flows: recall 2.2912%, FPR 1.3384%, precision 26.0116%, F1 0.0421, 45 TP, 1,919 FN, 128 FP and 9,436 TN. The fixed 0.5 threshold diagnostic has recall 6.7210%, FPR 5.8239%, precision 19.1582% and F1 0.0995; this is a diagnostic operating point, not a threshold replacement. Group-bootstrap 95% intervals are F1 0–0.0537, FPR 0.01159–0.01487 and recall 0–0.02870.

The causal timestamp replay again reports median post-onset classifier alert delay 234.93 s and P95 955.57 s. A separate KSWIN drift diagnostic reports median post-onset signal delay 746.86 s and P95 3,529.94 s; this is a retrospective feature-distribution signal, not a classifier alert or causal detection delay. It must not be combined with classifier delay.

The ordinary replay staged 23 quarantine candidates and applied none without an authenticated reviewer. The forced-drift poisoning controls remain documented in the preceding section. This exact-main rerun does not change the R4 decision: no validated adaptation lift; keep TTA disabled in LIVE scoring.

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


## 2 January 2027 exact-main rerun

- Main SHA: `b5b215f02df3486af704369d40ba4e5261da12ab`.
- Workflow: [#53190235138](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235138), success.
- Artifact: [#18422326896](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235138/artifacts/18422326896), ZIP SHA-256 `12f114c8944db57dc35ccffca5f0041864026611372bfcb62dd6b0fd163b6f70`.
- Report SHA-256: `77592fe47c8b1c3a17ee5eeef585fa3521e787b160dc7a822e941e22e59697db`.
- Dataset: TQH-C2 v1.2.5, CC BY 4.0; 11,528 held-out Testbed D flows (9,564 benign, 1,964 malicious C2), 12 capture groups; no raw payloads or identifiers used as model features.
- Frozen, pseudo-label-gated and no-unreviewed-update quarantine scoring all remain identical: recall 2.2912%, FPR 1.3384%, precision 26.01%, F1 0.0421 (TP 45, FN 1,919, FP 128, TN 9,436).
- Median causal post-onset alert delay 234.93 s; P95 955.57 s. All 12 attack captures had a post-onset alert; none had a pre-onset alert.
- Forced poisoning stress attempted 9,820 malicious updates across five rounds. Confidence-only self-training accepted 100 malicious updates (1.018%); durable quarantine staged 256, capacity-rejected 5,184, and committed zero after authorized rollback. Trusted feedback accepted zero malicious updates.
- Interpretation: exact-main reproduction of the negative TTA result and of the quarantine safety control. TTA provides no detection lift; `tta_adapted=false` remains mandatory in LIVE. CESNET is benign-only and does not provide attack recall.


## 2 January 2027 live-main replication after PR #387

- **Exact main SHA:** `ec02b28eb751a10737966e71e48b36063e408dd2`.
- **Workflow:** [TQH-C2 held-out encrypted-flow TTA evaluation #53199098633](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098633) — success.
- **Artifact:** [#18425029934](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098633/artifacts/18425029934); downloaded ZIP SHA-256 `61214f27774297dce86fbdac3762b41617ef1a06373362ac8e96b7fa03fd5fae`, matching GitHub's artifact digest.

The report reproduces the same held-out metrics: recall 2.2912%, FPR 1.3384%, precision 26.0116%, F1 0.0421 (45 TP, 1,919 FN, 128 FP, 9,436 TN). Frozen, pseudo-label-gated and quarantine-only scoring are identical. The forced-drift poisoning stress made 9,820 malicious update attempts; confidence-only self-training accepted 100, durable quarantine staged 256, committed zero, and cleared pending items after authorized rollback; trusted feedback accepted zero malicious updates. The dataset is TQH-C2 v1.2.5 CC BY 4.0; Testbed D shares the Merlin C2 family with train Testbed B and is not independent-adversary validation.

This rerun does not alter the R4 decision: **no validated adaptation lift**. Keep TTA disabled for production scoring. The authenticated PostgreSQL quarantine control plane is a separate control-plane safety property, not efficacy evidence.
