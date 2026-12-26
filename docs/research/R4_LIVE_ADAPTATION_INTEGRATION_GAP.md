# R4 LIVE adaptation integration — implementation boundary

## Snapshot and confirmed gap

At base commit `38bd1f0efc06c59aa884c83f56eed09c24c0eb7f`, the LIVE API authenticates JWTs in `services/live/main.py` and returns a token fingerprint from its local `authenticate` helper. `shared.jwt_rbac.verify_authorization_header` returns a `SocPrincipal` with subject, tenant and role. However, the TTA implementation in `services/wire_ml/tta.py` still exposes `reviewer_authorized: bool`, and its durable quarantine implementation is `SQLitePseudoLabelQuarantine`. The LIVE API does not instantiate or invoke that adapter.

## Safety decision

Do not bridge this gap by passing a boolean from an HTTP request, trusting a caller-supplied reviewer name, or writing approval rows to PostgreSQL while leaving the running detector's adaptation state outside the same transaction. Those approaches would create a false audit trail and a split-brain approval/update state.

A correct integration must:
1. Move the adaptation controller into the LIVE service process (or a dedicated authenticated worker) and make the PostgreSQL transaction the authoritative state transition.
2. Derive reviewer subject, tenant and role only from the verified `SocPrincipal`; require LIVE tenant and Analyst/Admin role, and bind the approval to candidate ID plus immutable payload digest.
3. In one serializable/row-locked transaction, validate candidate status and adaptation budget, write the committed update and append the existing LIVE audit hash-chain event.
4. Make the applied model state recoverable from an append-only ordered update log; on startup, rebuild from the immutable baseline and committed rows. Rollback must append a compensating event and rebuild from the baseline rather than mutate history.
5. Exercise PostgreSQL/Compose LIVE tests for authorization, concurrent duplicate approvals, malicious pseudo-labels, independent attack-family replay and kill/restart between DB commit and in-memory apply.

Until those conditions and their CI evidence exist, R4 LIVE integration remains OPEN. The SQLite controller is not LIVE production persistence, and the LIVE JWT authentication layer alone does not constitute reviewer integration.
