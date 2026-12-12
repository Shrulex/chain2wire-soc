# Local Redpanda mTLS and Kafka ACLs

## Scope

The full-lab Compose profile uses Redpanda v26.3.2 with two Kafka listeners, both configured for mutual TLS (mtls_identity) and certificate-based principals. The internal listener is redpanda:9092; the host-published listener is bound to 127.0.0.1:19092. Both advertise hostnames present in the broker certificate SAN.

This is a single-node local/CI security configuration. It demonstrates authenticated Kafka connections and least-privilege Kafka topic/group ACLs. It is not a multi-broker availability design, enterprise PKI, or a production deployment profile.

## Generate a local PKI

Run this once from the repository root before starting the full lab:

    export KAFKA_CERT_GID="$(id -g)"
    bash scripts/generate_local_kafka_pki.sh

The script creates .local-secrets/kafka/ with:
- A local self-signed CA (one-year validity).
- A broker certificate with SANs for redpanda, localhost, and 127.0.0.1 (30-day validity).
- Separate 30-day client certificates for chain2wire-ingestion, chain2wire-relay, chain2wire-admin, and chain2wire-runtime-test.

The script refuses to overwrite existing private keys. To rotate the local test PKI, stop the lab, back up anything needed, remove .local-secrets/kafka/, and regenerate all identities. A new CA requires all leaves to be regenerated together. The script sets private-key permissions to 0640. They remain unreadable by other users; the host's primary group is granted read access so non-root containers can read the mounted keys. Compose adds that group as a supplementary group to only the broker, one-shot ACL initializer, ingestion API and relay. The GitHub workflow exports KAFKA_CERT_GID from id -g before Compose starts. The CA key stays on the host.

.local-secrets/ is git-ignored. Never commit or share these private keys. The CA private key is retained only on the host and is not mounted into a container. The broker key is mounted read-only into Redpanda; service client keys are mounted read-only only into their respective service. The admin client key is mounted only into the one-shot ACL initializer. The runtime-test key is mounted into the broker container only because the verifier runs rpk group describe there using that restricted test identity.

These self-signed local credentials are generated for reproducible development/CI tests only. Do not trust them for production or use them as a replacement for a managed enterprise CA. The generated client certificates expire after 30 days.

## Kafka listener and identity configuration

Before the broker starts, the isolated redpanda-config-init service copies redpanda.yaml and .bootstrap.yaml into a dedicated named volume, then assigns the volume to the runtime redpanda UID/GID. The broker therefore does not bind-mount a host-owned node configuration file; this avoids rpk's temporary-config ownership failure without adding capabilities to the broker or running it as root. The config initializer has no network access and receives no certificates.

config/redpanda.yaml declares two Kafka listeners using:
- authentication_method: mtls_identity
- kafka_api_tls.enabled: true
- kafka_api_tls.require_client_auth: true
- A broker certificate and the local CA truststore.

The certificate subject common names are the identity principals:
- CN=chain2wire-ingestion
- CN=chain2wire-relay
- CN=chain2wire-admin
- CN=chain2wire-runtime-test

Redpanda's default mTLS mapping uses the certificate distinguished name (DN). The ACL bootstrap assigns permissions to those exact DN-derived principals.

The shared client helper shared/kafka_security.py sets security_protocol=SSL, the CA, client certificate and key, and hostname verification. It rejects remote/non-loopback PLAINTEXT bootstrap addresses unconditionally. For CPU-only tests and local broker development, plaintext is accepted only when every configured bootstrap host is explicitly loopback (localhost, 127.0.0.0/8, or ::1). There is no remote-plaintext override.

## ACL policy

The redpanda-config-init service is a network-isolated, one-shot root helper that only prepares the named configuration volume; it does not have broker credentials or network access. The one-shot kafka-acl-init service shares the Redpanda network namespace solely for initial cluster setup. It:
1. Sets CN=chain2wire-admin as the Redpanda Kafka superuser.
2. Enables Kafka authorization.
3. Creates the five raw source topics, the dedicated security.sigma.matches derived-evidence topic, and the quarantine topic.
4. Applies the following scoped ACLs.

| Principal | Topic permissions | Consumer-group permissions |
|---|---|---|
| CN=chain2wire-ingestion | WRITE, DESCRIBE on pr.events, build.events, zeek.flows, wire.drift, security.telemetry, security.sigma.matches | None |
| CN=chain2wire-relay | READ, DESCRIBE on the five raw source topics and security.sigma.matches; WRITE, DESCRIBE on chain2wire.soc.quarantine | READ on chain2wire-soc-relay-v1 |
| CN=chain2wire-runtime-test | READ, WRITE, DESCRIBE on the five raw source topics, security.sigma.matches and quarantine | READ on chain2wire-relay-runtime-smoke; READ, DESCRIBE on chain2wire-soc-relay-v1 |
| CN=chain2wire-admin | Superuser, used only for bootstrap | Superuser |

The application services use distinct certificates. The relay cannot publish to the five raw source topics or the derived Sigma topic through its assigned ACLs; it can only read those topics and write quarantine records. The ingestion identity can publish raw events and internally derived Sigma-match records but cannot read the topics or publish quarantine records. The verifier identity is intentionally more permissive because the live test produces and consumes messages and inspects relay group offsets. It must never be used by either application service.

## Admin API trust boundary

The Redpanda Admin API binds to 127.0.0.1:9644 inside the broker network namespace, and config/redpanda.bootstrap.yaml enables protected_mode. The Admin API is intentionally not externally published. The ACL initializer shares the broker network namespace because it needs one-shot bootstrap access to this loopback Admin API. The broker health check also uses the loopback Admin API from inside the broker container.

This is a local-lab trust boundary, not a claim that the Admin API has independent application-level authentication. A process with execution access inside the Redpanda container or the shared ACL-initializer network namespace can reach the loopback Admin API. Do not expose the Docker daemon socket, share this namespace with untrusted services, or publish port 9644. A production deployment must additionally configure and test an appropriate authenticated Admin API policy and managed credential lifecycle.

## Reproduce the live runtime test

The GitHub Actions workflow generates a fresh PKI for every ephemeral run, starts Redpanda, the ACL initializer, ingestion API, SOC API and SOC relay, then exercises real broker delivery for all configured topics including security.sigma.matches, duplicate replay, source-offset commits, SOC API outage recovery and poison-message quarantine. The Sigma fixture is a transport/policy smoke case only, not detection-performance evidence. The host verifier uses only the chain2wire-runtime-test certificate.

Local command sequence (requires Docker Compose and the existing local SQLCipher keys):

    export KAFKA_CERT_GID="$(id -g)"
    python -m pip install -e ".[dev,service,encrypted-storage]"
    bash scripts/generate_local_kafka_pki.sh
    docker compose --profile full-lab up --build --detach --wait --wait-timeout 360 redpanda ingestion-api soc-api soc-relay
    KAFKA_SECURITY_PROTOCOL=SSL KAFKA_SSL_CAFILE=.local-secrets/kafka/ca.crt KAFKA_SSL_CERTFILE=.local-secrets/kafka/chain2wire-runtime-test.crt KAFKA_SSL_KEYFILE=.local-secrets/kafka/chain2wire-runtime-test.key python -m eval.verify_relay_runtime
    docker compose --profile full-lab logs --no-color --tail 160 redpanda kafka-acl-init soc-api ingestion-api soc-relay
    docker compose --profile full-lab down --volumes --remove-orphans

The full Compose profile now requires generated local Kafka certificates and the separately configured SQLCipher database keys. These commands are not intended for the researcher's constrained Windows laptop without a suitable Docker environment; the ephemeral GitHub Actions runner is the verified execution path.

## Operational limits

- One broker only: no replication, quorum failure, cross-zone failover or cluster recovery claim.
- Generated self-signed certificates: no production CA, revocation infrastructure, automatic certificate rotation, or external secret manager.
- Admin API: loopback-only and protected-mode constrained; local processes in the broker namespace remain trusted.
- No throughput, soak, saturation, multi-producer or partition-rebalance benchmark is claimed.
- The ACL bootstrap is an initialization tool for this disposable full-lab topology, not a general cluster provisioning system.
