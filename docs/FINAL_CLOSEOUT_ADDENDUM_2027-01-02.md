# Chain2Wire-SOC — final closeout addendum (2 January 2027)

**Repository:** [Shrulex/chain2wire-soc](https://github.com/Shrulex/chain2wire-soc)  
**Exact main SHA:** `ec02b28eb751a10737966e71e48b36063e408dd2`  
**PR #387:** merged. **PR #388:** open documentation-only closeout. Its pre-refresh head was `fb606f763f5f4879a29cfffd53031bce98a87b8a`; all four applicable workflows passed on that SHA. The current closeout documentation refresh requires new-head CI and review-policy verification.

## A. Exact-main engineering and CI

All 17 push-triggered workflow runs returned for `ec02b28eb751a10737966e71e48b36063e408dd2` completed successfully. Every run was attached to that exact SHA. There were zero failed, cancelled, skipped, pending or in-progress push runs at the final poll.

| Workflow | Run |
|---|---:|
| Kubernetes LIVE manifest validation | [#53199098669](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098669) |
| Dual-runtime Compose integration | [#53199098857](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098857) |
| Bastet real-data text-only vs ICJ triage | [#53199098722](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098722) |
| CISA KEV compatibility | [#53199098911](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098911) |
| Deterministic synthetic SOC ablations | [#53199098719](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098719) |
| Local LIVE TLS reverse-proxy acceptance | [#53199099013](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199099013) |
| Deterministic verification provenance ablation | [#53199098671](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098671) |
| Dependency Security Audit | [#53199098731](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098731) |
| Optional GNN model tests | [#53199098715](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098715) |
| Clean-clone release reproducibility | [#53199098970](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098970) |
| Keycloak OIDC identity lifecycle and RBAC | [#53199098810](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098810) |
| Core CI | [#53199098679](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098679) |
| Off-host encrypted PostgreSQL backup/restore | [#53199098684](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098684) |
| Three-broker Redpanda HA/failover | [#53199098697](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098697) |
| Held-out encrypted-flow TTA evaluation | [#53199098633](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098633) |
| Held-out GraphSAGE matched-feature evaluation | [#53199098856](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098856) |
| Track C evidence integrity | [#53199098680](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098680) |

This is repository CI/lab evidence, not independent scientific validation or Track C production approval.

## B. R3 exact-main result — negative ICJ evaluation

- **Run:** [#53199098722](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098722), successful on exact main SHA `ec02b28…`.
- **Artifact:** [#18426638122](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098722/artifacts/18426638122); SHA-256 `8fc273fb64069bd62ad224ff0e45148cead46532b5111da38459f4fd8b61227a`.
- **Dataset:** the available Bastet CSV has 572 tagged rows versus 849 expert annotations described in the paper; the evaluated subset is 166 single-tag rows across 42 repository groups. The CSV hash is `27d82eef3e432a19eb6c6da850020e87f7a83fb0f37cf33d7b894951450d4a1d`. The available dataset export is CC BY-NC 4.0 and does not expose row-level reviewer identity/status. This is a vulnerability-finding taxonomy task, not SOC incident-triage ground truth.
- **Frozen gate:** forward/reverse allowed-label order had to agree; each fold needed at least 10 stable validation predictions and a 95% Wilson lower precision bound of at least 0.70. All four folds failed.
- **Final calibrated ICJ policy:** 166/166 abstentions; 0% coverage; 100% human-review rate; all-example Macro-F1 0.000. Selective Macro-F1 is undefined because no predictions were accepted.
- **Comparators:** TF-IDF + LinearSVC Macro-F1 0.28155 (group-bootstrap 95% CI 0.22906–0.33929); local text-only Qwen 0.08953 (95% CI 0.04841–0.12998); calibrated ICJ 0.000.
- **Paired bootstrap:** 20,000 repository-group resamples. ICJ minus TF-IDF mean ΔMacro-F1 −0.27973, 95% CI −0.33875 to −0.23132. ICJ minus Qwen mean Δ −0.09078, 95% CI −0.13710 to −0.04983. Neither interval supports ICJ improvement.
- **Conclusion:** preserve the negative result. Fail-closed abstention is not improved classifier accuracy or analyst utility. Do not claim ICJ superiority or real-world SOC triage performance.

## C. Other research evidence

- **R1:** NOT_ADMITTED. The publisher crosswalk, exact source-native line/offset/time semantics, parser identity/version, IOC mappings, component rights and custodian attestation have not been supplied. No publisher request was sent.
- **R2:** BLOCKED_EXTERNAL / NOT_EVALUATED. Requires separate independently sourced malicious and benign groups, frozen hashes, two blinded reviewers, a third adjudicator and custodian attestation. The existing four-case fixture is circular and is not independent ground truth.
- **R4/TTA:** exact-main workflow [#53199098633](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098633) passed; held-out recall 2.2912%, FPR 1.3384%, precision 26.0116%, F1 0.0421; frozen, gated and quarantine-only metrics are identical. TTA remains disabled for production scoring.
- **GraphSAGE:** exact-main workflow [#53199098856](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098856) passed and all 15 checkpoint hashes were verified. Seed F1 values 0.96524/0.96399/0.98816 vs matched logistic 0.97606 and HGB 0.95543; no stable graph advantage. Feature-family ablations are seed-sensitive.
- **M5/M6:** exact-main workflow [#53199098719](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098719) passed; 16 repository-authored synthetic scenarios and hash-bound outputs establish mechanism/repeatability only, not independent labels, real-world accuracy or false-positive reduction.
- **Central hypothesis:** NOT DEMONSTRATED. R1/R2 are not admitted; ICJ/TTA are negative; GraphSAGE superiority is not established; M5/M6 are synthetic mechanism evidence.

## D. Release decision

The latest guarded release evaluation [#53204290490](https://github.com/Shrulex/chain2wire-soc/actions/runs/53204290490) completed, passed its mandatory workflow conditions and returned **WAITING** because PR #388 remained open; the publication step was skipped. The next valid attempt must be run after the PR is closed and all main-push workflows complete successfully on the new exact main SHA. RC.7 remains the latest release, targeting `9cb2db493f14fdb93ff1a53d33a380693114c9b9`. Its tag is unsigned and GitHub reports `immutable=false`. RC.8 was not published. The release guard requires the open-PR count to be zero in addition to successful exact-main workflows.

## E. Production acceptance — NO-GO

| Gate | Status | External evidence still required |
|---|---|---|
| C1 independent security assessment | BLOCKED_EXTERNAL | Independent scope, penetration test, findings, remediation and retest |
| C2 production identity/governance | BLOCKED_EXTERNAL | Operator-owned issuer/audience/JWKS, TLS/secrets/key rotation and break-glass approval |
| C3 disaster recovery | BLOCKED_EXTERNAL | Separate administration, recovery-key custody, separate-host/multi-zone restore, measured RPO/RTO |
| C4 monitoring and IR | PARTIAL / BLOCKED_EXTERNAL | Alert delivery, escalation, SLO/on-call and incident exercises |
| C5 authenticated LIVE acceptance | BLOCKED_EXTERNAL | Authenticated browser tests for RBAC, tenant isolation, revocation and evidence workflow |
| C6 operator sign-off | BLOCKED_EXTERNAL | Independent operator witness and approval |

Both Render services were inspected read-only and found live on the free plan, but this is a public showcase/deployment observation, not authenticated production acceptance. No infrastructure configuration was changed.

## Final verdict at this snapshot

- **Repository engineering:** exact-main 17/17 workflow runs passed; one documentation-only PR remains open; release guard therefore waits.
- **Academic submission:** evidence-qualified report/manuscript and viva material are prepared, but R1/R2 and external peer review remain outstanding. Scientific hypothesis is not demonstrated.
- **Production:** NO-GO; C1–C6 not fully accepted.
