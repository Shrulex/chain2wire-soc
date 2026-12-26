# LIVE TTA quarantine — operator contract

## Status

The LIVE TTA control plane is opt-in. It is not connected to the production scorer and has no demonstrated detection lift. Leave both `LIVE_TTA_INITIAL_MEAN` and `LIVE_TTA_FEATURE_NAMES` unset until a trained checkpoint, exact feature-order/normalization contract, and independent efficacy evaluation have been approved. If explicitly enabled, the feature-name JSON array must match the persisted model order exactly.

## Evidence required to stage a candidate

1. A LIVE `flow_alert` must already be persisted.
2. A separate LIVE `flow_drift_observation` must already be persisted through `POST /v1/context`.
3. The drift observation must refer to the same `scenario_id` as the flow alert.
4. The drift observation must contain at least one detected feature and retain the typed safety flags `payload_bytes_used=false`, `attack_labels_present=false`, and `online_model_adaptation=false`.
5. The drift event must include a finite, payload-minimized `feature_values` map keyed by its exact `feature_names` list. The candidate's ordered feature names and numeric vector must exactly match the persisted model contract and the persisted drift snapshot; arbitrary caller-supplied vectors are rejected.
6. The candidate request must reference both persisted event IDs. A client boolean is not accepted as drift evidence.

A drift observation is distribution-change context only. It is not an attack verdict, benign label, or permission to adapt the scorer.

## Review and rollback

- Only an authenticated Analyst/Admin can review; the staging identity and reviewer identity must differ.
- Approval is optimistic-concurrency guarded by the expected model version.
- Rejected candidates do not change model state.
- Rollback requires Admin and the expected current model version.
- Candidate/model state and append-only hash-chained audit writes share a PostgreSQL transaction.
- Every review requires a nontrivial human review reason; it is persisted with the candidate and included in the audit hash chain.
- The runtime DB role receives no DELETE/TRUNCATE on TTA audit rows.

## API sequence

1. Ingest the typed drift record at `POST /v1/context` using an Ingestor/Admin JWT with the dedicated `drift:write` scope. Analyst tokens cannot create drift evidence.
2. Ensure the related `flow_alert` has been persisted in LIVE.
3. Submit `POST /v1/tta/candidates` as Analyst/Admin with `source_event_id`, `drift_event_id`, ordered `feature_names`, matching persisted `features` snapshot and persisted anomaly score. Ingestor-only identities cannot stage candidates.
4. Review through `POST /v1/tta/candidates/{candidate_id}/review` as a different Analyst/Admin with a nontrivial `review_reason`.
5. Verify `GET /v1/tta/audit`; rollback through `POST /v1/tta/rollback` if needed.

Do not expose these routes to public/demo tenants. The endpoint implementation pins every operation to tenant LIVE and requires JWT mode plus the shared revocation check.

## Research boundary

The control plane prevents caller-only drift assertions, unreviewed updates, same-operator approval, stale-version writes and silent audit/model divergence. The ordered feature-name contract and candidate snapshot are now checked against persisted drift evidence, but this still does not prove training-time normalization compatibility or that adaptation improves detection. Until that separate contract is validated, keep TTA disabled.