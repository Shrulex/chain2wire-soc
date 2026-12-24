# Kubernetes LIVE deployment reference

This directory contains a **production-oriented application workload template**, not a turnkey or validated production cluster. It deploys the LIVE API, worker and dashboard with restricted pod security, namespace isolation, TLS ingress, network policies, PodDisruptionBudgets and API/dashboard autoscaling.

It intentionally does **not** deploy PostgreSQL, Redpanda/Kafka, S3 storage, Keycloak, a certificate authority, ingress-nginx, metrics-server, a secrets manager or a container registry. These must be independently operated services. The existing Compose LIVE profile remains a single-host integration profile, not a production HA design.

## Required external services

Before applying the manifests, provision and test:

1. PostgreSQL with HA/PITR, private connectivity and a dedicated least-privilege runtime user.
2. A multi-node Kafka/Redpanda cluster with TLS and separate API/worker principals and ACLs.
3. Versioned S3-compatible storage with TLS, server-side encryption, separate raw/evidence buckets and a separate off-site backup account.
4. An OIDC provider with HTTPS issuer and JWKS, exact audience, role claim and tenant claim.
5. An ingress controller and DNS names for `soc.example.org` and `api.soc.example.org`, plus a trusted TLS certificate.
6. A container registry and immutable images built from this repository. Do not use mutable `latest` tags in production.
7. A CNI that enforces Kubernetes NetworkPolicy, cluster DNS, metrics-server for HPA, and a secret-management process.

## Build and pin images

Build from the repository root using the existing Dockerfiles, then push to an operator-controlled registry:

```bash
docker build -f services/ingestion/Dockerfile -t REGISTRY/chain2wire/live-api:IMMUTABLE_TAG .
docker build -f dashboard/Dockerfile -t REGISTRY/chain2wire/live-dashboard:IMMUTABLE_TAG ./dashboard
docker push REGISTRY/chain2wire/live-api:IMMUTABLE_TAG
docker push REGISTRY/chain2wire/live-dashboard:IMMUTABLE_TAG
```

Edit `kustomization.yaml` and replace the example registry names and tags with the immutable image references you built. Configure `imagePullSecrets` for the registry.

## Create external secrets

Create secrets out-of-band using a secrets manager or a secured operator workstation. Do not put secret values in this directory or in Git.

The runtime environment file must contain at least:

- API runtime env file: `LIVE_DATABASE_URL`, `LIVE_S3_ACCESS_KEY_ID`, `LIVE_S3_SECRET_ACCESS_KEY`, `LIVE_INGEST_TOKEN`, `LIVE_ALERT_TOKEN`, `LIVE_READ_TOKEN` (each token must be a random 32–512 byte secret).
- Worker runtime env file: `LIVE_DATABASE_URL`, `LIVE_S3_ACCESS_KEY_ID`, `LIVE_S3_SECRET_ACCESS_KEY` using a distinct worker database role and S3 identity.
- Migration env file: `LIVE_MIGRATION_DATABASE_URL` using a schema-owner/migration-only PostgreSQL identity. This secret is mounted only by the one-shot migration Job.

```bash
kubectl create namespace chain2wire-live
kubectl -n chain2wire-live create secret generic chain2wire-live-api-runtime --from-env-file=/secure/path/live-api-runtime.env
kubectl -n chain2wire-live create secret generic chain2wire-live-worker-runtime --from-env-file=/secure/path/live-worker-runtime.env
kubectl -n chain2wire-live create secret generic chain2wire-live-migration --from-env-file=/secure/path/live-migration.env
kubectl create namespace monitoring
openssl rand -hex 32 > /secure/path/metrics-token
chmod 600 /secure/path/metrics-token
kubectl -n chain2wire-live create secret generic chain2wire-live-metrics --from-file=metrics-token=/secure/path/metrics-token
kubectl -n monitoring create secret generic chain2wire-live-prometheus-auth --from-file=metrics-token=/secure/path/metrics-token
kubectl -n chain2wire-live create secret generic chain2wire-live-api-kafka-client \
  --from-file=ca.crt=/secure/path/kafka/ca.crt \
  --from-file=client.crt=/secure/path/kafka/live-api.crt \
  --from-file=client.key=/secure/path/kafka/live-api.key
kubectl -n chain2wire-live create secret generic chain2wire-live-worker-kafka-client \
  --from-file=ca.crt=/secure/path/kafka/ca.crt \
  --from-file=client.crt=/secure/path/kafka/live-worker.crt \
  --from-file=client.key=/secure/path/kafka/live-worker.key
kubectl -n chain2wire-live create secret tls chain2wire-live-tls \
  --cert=/secure/path/tls/fullchain.pem --key=/secure/path/tls/privkey.pem
kubectl -n chain2wire-live create secret docker-registry registry-pull-secret \
  --docker-server=REGISTRY --docker-username=USER --docker-password=TOKEN
```

The API and worker use separate Kafka client certificates and separate runtime secret objects. Use distinct database roles and S3 identities for API and worker. The API-only ingest/alert/read tokens are not mounted into the worker or dashboard.

## Configure endpoints and network policy

Edit `configmap.yaml` to set the real OIDC issuer/audience/JWKS URL, Kafka bootstrap servers, S3 endpoint/region/buckets and service limits. Use HTTPS for OIDC and S3 and TLS for Kafka. Configure API, worker and migration database URLs with provider-validated TLS settings (prefer `sslmode=verify-full` and the correct CA).

Edit `ingress.yaml` for operator-owned DNS names and ingress class. The TLS secret must exist before traffic is enabled. Mount `chain2wire-live-prometheus-auth` into the Prometheus pod at `/run/secrets/metrics-token`, use `deploy/observability/live/prometheus-kubernetes.yml`, and ensure the Prometheus pod has labels `app.kubernetes.io/name: prometheus` in namespace `monitoring`. The API mounts the same token from `chain2wire-live-metrics` via a `subPath` file mount so its no-follow check sees a regular file; `METRICS_AUTH_TOKEN_GID=10001` and the 0640 projected file mode are required. Rotate the token by updating both namespace secrets and restarting the API and Prometheus pods, because subPath-mounted Secret files do not live-update. Install the existing `alerts.yml` rules and provision the Grafana dashboard from `deploy/observability/live`.

The egress NetworkPolicy uses documentation-only TEST-NET CIDRs (192.0.2.0/25 for PostgreSQL, 192.0.2.128/25 for OIDC/JWKS, 198.51.100.0/24 for Kafka and 203.0.113.0/24 for S3). Replace every occurrence with the actual narrowly scoped service CIDRs or use an approved egress gateway before deployment. Leaving TEST-NET ranges in place intentionally blocks the external data-plane connections. Confirm the selected CNI enforces policies.

The dashboard-to-API URL is the fixed private service origin `http://chain2wire-live-api:8010`; the dashboard allowlist permits this exact internal hostname only. Public access is terminated with TLS at the ingress. The API's HTTP readiness check may report degraded while the worker heartbeat is stale; its liveness check uses the listening TCP socket to avoid restarting the API because a downstream worker is temporarily unavailable.

## Render, validate and deploy

Apply the namespace and secrets first. Replace the migration Job image with the same immutable API image tag used by the Kustomize overlay, then run and wait for the schema migration before rolling out application Deployments:

```bash
kubectl apply -f deploy/kubernetes/live/namespace.yaml
# Create the runtime, migration, Kafka-client, TLS and registry secrets using the commands above.
# Edit the migration Job image to the immutable API image reference.
kubectl apply -f deploy/kubernetes/live/migration-job.yaml
kubectl -n chain2wire-live wait --for=condition=complete job/chain2wire-live-migrate --timeout=10m
kubectl kustomize deploy/kubernetes/live > /tmp/chain2wire-live-rendered.yaml
# Validate against the Kubernetes 1.30 schema (same validation as CI):
docker run --rm -v /tmp:/tmp:ro ghcr.io/yannh/kubeconform:v0.6.7 \
  -strict -summary -kubernetes-version 1.30.0 /tmp/chain2wire-live-rendered.yaml
kubectl apply -k deploy/kubernetes/live
kubectl -n chain2wire-live rollout status deployment/chain2wire-live-api
kubectl -n chain2wire-live rollout status deployment/chain2wire-live-worker
kubectl -n chain2wire-live rollout status deployment/chain2wire-live-dashboard
```

The HPA requires metrics-server. The NetworkPolicy requires a policy-enforcing CNI. PDBs and preferred pod anti-affinity do not create multi-zone availability if the cluster has only one node/zone. Validate actual topology and capacity.

## Acceptance and rollback

Before accepting traffic, complete `docs/live/PRODUCTION_OPERATOR_SIGNOFF.md` and review `docs/live/OPERATIONS.md` and `docs/live/PRODUCTION_READINESS.md`, then execute authenticated browser/API E2E, ingestion/worker backlog recovery, tenant isolation, evidence integrity, broker/database/object-store outage, backup/restore from the independent off-site destination, OIDC key rotation/revocation and alert-delivery tests.

Rollback by deploying the previous immutable image digests with the same schema compatibility guarantees. Database migrations are not automatically rolled back; use a separately reviewed forward-fix or restore plan. Never run DEMO reset/seed operations against LIVE.

**Status boundary:** manifests are schema-validated in CI, not applied to a production cluster. External infrastructure, security review, recovery drills and operator sign-off remain mandatory.
