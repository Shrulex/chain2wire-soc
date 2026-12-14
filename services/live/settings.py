"""Fail-closed configuration for the isolated LIVE data plane."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Mapping
from urllib.parse import parse_qs, urlsplit


@dataclass(frozen=True, slots=True)
class LiveSettings:
    mode: str
    database_url: str
    migration_database_url: str
    kafka_bootstrap_servers: str
    kafka_topic: str
    kafka_dlq_topic: str
    s3_endpoint_url: str
    s3_region: str
    s3_access_key_id: str
    s3_secret_access_key: str
    raw_bucket: str
    evidence_bucket: str
    ingest_token: str
    alert_token: str
    read_token: str
    telemetry_rpm: int
    alert_rpm: int
    worker_stale_seconds: int
    max_event_bytes: int
    s3_server_side_encryption: str = "none"
    s3_kms_key_id: str = ""

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> "LiveSettings":
        env = os.environ if environ is None else environ

        def integer(name: str, default: int, lower: int, upper: int) -> int:
            raw = env.get(name, str(default)).strip()
            try:
                value = int(raw)
            except ValueError as exc:
                raise ValueError(f"{name} must be an integer") from exc
            if not lower <= value <= upper:
                raise ValueError(f"{name} must be between {lower} and {upper}")
            return value

        return cls(
            mode=env.get("SOC_MODE", env.get("CHAIN2WIRE_MODE", "")).strip().upper(),
            database_url=env.get("LIVE_DATABASE_URL", "").strip(),
            migration_database_url=env.get("LIVE_MIGRATION_DATABASE_URL", "").strip(),
            kafka_bootstrap_servers=env.get("LIVE_KAFKA_BOOTSTRAP_SERVERS", "").strip(),
            kafka_topic=env.get("LIVE_KAFKA_TOPIC", "chain2wire.live.events.v1").strip(),
            kafka_dlq_topic=env.get("LIVE_KAFKA_DLQ_TOPIC", "chain2wire.live.quarantine.v1").strip(),
            s3_endpoint_url=env.get("LIVE_S3_ENDPOINT_URL", "").strip(),
            s3_region=env.get("LIVE_S3_REGION", "us-east-1").strip(),
            s3_access_key_id=env.get("LIVE_S3_ACCESS_KEY_ID", "").strip(),
            s3_secret_access_key=env.get("LIVE_S3_SECRET_ACCESS_KEY", "").strip(),
            raw_bucket=env.get("LIVE_RAW_BUCKET", "").strip(),
            evidence_bucket=env.get("LIVE_EVIDENCE_BUCKET", "").strip(),
            ingest_token=env.get("LIVE_INGEST_TOKEN", "").strip(),
            alert_token=env.get("LIVE_ALERT_TOKEN", "").strip(),
            read_token=env.get("LIVE_READ_TOKEN", "").strip(),
            telemetry_rpm=integer("LIVE_TELEMETRY_WRITE_RPM", 120, 1, 100_000),
            alert_rpm=integer("LIVE_ALERT_WRITE_RPM", 60, 1, 100_000),
            worker_stale_seconds=integer("LIVE_WORKER_STALE_SECONDS", 90, 10, 3600),
            max_event_bytes=integer("LIVE_MAX_UPLOAD_BYTES", 10 * 1024 * 1024, 1024, 100 * 1024 * 1024),
            s3_server_side_encryption=env.get("LIVE_S3_SERVER_SIDE_ENCRYPTION", "none").strip(),
            s3_kms_key_id=env.get("LIVE_S3_KMS_KEY_ID", "").strip(),
        )

    @staticmethod
    def _validate_postgres_url(value: str, *, setting: str) -> None:
        """Require authenticated TLS for remote PostgreSQL, while permitting the
        private, single-host Compose database to use its isolated local network.
        External URLs must verify the server certificate and hostname; encrypted
        transport without peer verification is not sufficient for LIVE evidence.
        """
        parsed = urlsplit(value)
        if parsed.scheme not in {"postgres", "postgresql"} or not parsed.hostname:
            raise RuntimeError(f"{setting} must be a PostgreSQL connection URL with a host")

        local_hosts = {"localhost", "127.0.0.1", "::1", "live-postgres"}
        if parsed.hostname.lower() in local_hosts:
            return

        query = parse_qs(parsed.query, keep_blank_values=True)
        sslmode = (query.get("sslmode") or [""])[-1].strip().lower()
        sslrootcert = (query.get("sslrootcert") or [""])[-1].strip()
        if sslmode != "verify-full":
            raise RuntimeError(
                f"{setting} must set sslmode=verify-full for non-local PostgreSQL"
            )
        if not sslrootcert:
            raise RuntimeError(
                f"{setting} must set sslrootcert for verified PostgreSQL TLS"
            )

    def validate(self, role: str = "api") -> None:
        if role not in {"api", "worker", "migrate"}:
            raise ValueError("LIVE runtime role must be api, worker, or migrate")
        if self.mode != "LIVE":
            raise RuntimeError("LIVE service refuses to start unless CHAIN2WIRE_MODE=LIVE")

        if role == "migrate":
            self._validate_postgres_url(
                self.migration_database_url,
                setting="LIVE_MIGRATION_DATABASE_URL",
            )
            return

        self._validate_postgres_url(
            self.database_url,
            setting="LIVE_DATABASE_URL",
        )
        if not self.kafka_bootstrap_servers:
            raise RuntimeError("LIVE_KAFKA_BOOTSTRAP_SERVERS is required")
        brokers = [part.strip() for part in self.kafka_bootstrap_servers.split(",")]
        if any(not part or ":" not in part or any(ch.isspace() for ch in part) for part in brokers):
            raise RuntimeError("LIVE_KAFKA_BOOTSTRAP_SERVERS must contain comma-separated host:port values")

        endpoint = urlsplit(self.s3_endpoint_url)
        local_s3_hosts = {"localhost", "127.0.0.1", "::1", "live-minio"}
        if endpoint.scheme not in {"https", "http"} or not endpoint.hostname:
            raise RuntimeError("LIVE_S3_ENDPOINT_URL must be an absolute HTTP(S) URL")
        if endpoint.scheme != "https" and endpoint.hostname not in local_s3_hosts:
            raise RuntimeError("LIVE_S3_ENDPOINT_URL must use HTTPS outside the local Compose lab")

        if endpoint.hostname not in local_s3_hosts:
            if self.s3_server_side_encryption not in {"AES256", "aws:kms"}:
                raise RuntimeError("external LIVE S3 requires LIVE_S3_SERVER_SIDE_ENCRYPTION=AES256 or aws:kms")
            if self.s3_server_side_encryption == "aws:kms" and not self.s3_kms_key_id:
                raise RuntimeError("LIVE_S3_KMS_KEY_ID is required when SSE mode is aws:kms")
        bucket_pattern = re.compile(r"^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$")
        if not bucket_pattern.fullmatch(self.raw_bucket) or not bucket_pattern.fullmatch(self.evidence_bucket):
            raise RuntimeError("LIVE S3 bucket names must be valid 3-63 character lowercase names")
        if self.raw_bucket == self.evidence_bucket:
            raise RuntimeError("LIVE raw telemetry and forensic evidence must use separate buckets")
        if not self.s3_region or not self.s3_access_key_id or len(self.s3_secret_access_key) < 24:
            raise RuntimeError("LIVE S3 region and dedicated credentials are required")

        if not self.kafka_topic.startswith("chain2wire.live.") or not self.kafka_dlq_topic.startswith("chain2wire.live."):
            raise RuntimeError("LIVE Kafka topics must use the isolated chain2wire.live.* namespace")
        if self.kafka_topic == self.kafka_dlq_topic:
            raise RuntimeError("LIVE Kafka source and quarantine topics must be distinct")

        if os.getenv("KAFKA_SECURITY_PROTOCOL", "SSL").strip().upper() != "SSL":
            raise RuntimeError("LIVE Kafka must use SSL/mTLS; plaintext is development-only")

        if role == "api":
            auth_mode = os.getenv("SOC_AUTH_MODE", "static").strip().lower()
            if auth_mode == "jwt":
                from shared.jwt_rbac import JwtAuthError, load_jwt_keys
                try:
                    if not os.getenv("SOC_JWT_ISSUER", "").strip() or not os.getenv("SOC_JWT_AUDIENCE", "").strip():
                        raise RuntimeError("SOC_JWT_ISSUER and SOC_JWT_AUDIENCE are required for JWT auth")
                    jwks_url = os.getenv("SOC_JWT_JWKS_URL", "").strip()
                    if jwks_url:
                        parsed_jwks = urlsplit(jwks_url)
                        if parsed_jwks.scheme != "https" or not parsed_jwks.hostname or parsed_jwks.username or parsed_jwks.password:
                            raise RuntimeError("SOC_JWT_JWKS_URL must be an absolute HTTPS URL without embedded credentials")
                    elif not load_jwt_keys():
                        raise RuntimeError("Configure SOC_JWT_JWKS_URL or at least one SOC_JWT_SIGNING_KEYS entry")
                except JwtAuthError as exc:
                    raise RuntimeError(str(exc)) from exc
            elif auth_mode == "static":
                tokens = (self.ingest_token, self.alert_token, self.read_token)
                if any(len(token) < 32 for token in tokens):
                    raise RuntimeError("LIVE static API credentials must each contain at least 32 characters")
                if len(set(tokens)) != 3:
                    raise RuntimeError("LIVE static ingestion, alert, and read credentials must be distinct")
            else:
                raise RuntimeError("SOC_AUTH_MODE must be static or jwt")
