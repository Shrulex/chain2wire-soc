"""Explicit runtime mode contract shared by the SOC API, worker and CLI."""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping
from urllib.parse import parse_qs, urlsplit


@dataclass(frozen=True, slots=True)
class SocMode:
    name: str
    tenant_id: str
    demo_enabled: bool
    live_enabled: bool

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> "SocMode":
        env = os.environ if environ is None else environ
        raw = env.get("SOC_MODE")
        if raw is None or not raw.strip():
            legacy = env.get("CHAIN2WIRE_MODE", "").strip().lower()
            raw = legacy if legacy in {"demo", "live"} else "demo"
        selected = raw.strip().lower()
        if selected not in {"demo", "live"}:
            raise RuntimeError("SOC_MODE must be exactly 'demo' or 'live'")
        if env.get("CHAIN2WIRE_MODE") and env.get("CHAIN2WIRE_MODE", "").strip().lower() in {"demo", "live"}:
            legacy = env["CHAIN2WIRE_MODE"].strip().lower()
            if legacy != selected:
                raise RuntimeError("SOC_MODE conflicts with the legacy CHAIN2WIRE_MODE setting")
        return cls(
            name=selected,
            tenant_id=selected.upper(),
            demo_enabled=selected == "demo",
            live_enabled=selected == "live",
        )

    def require_demo(self) -> None:
        if not self.demo_enabled:
            raise PermissionError("interactive demo operations are disabled when SOC_MODE=live")

    def require_live(self) -> None:
        if not self.live_enabled:
            raise PermissionError("production ingestion and enforcement are disabled when SOC_MODE=demo")


@dataclass(frozen=True, slots=True)
class SocModeSettings:
    mode: str
    tenant_id: str
    database_url: str
    database_schema: str
    kafka_bootstrap_servers: str
    kafka_topic: str
    kafka_dlq_topic: str
    s3_endpoint_url: str
    s3_region: str
    s3_access_key_id: str
    s3_secret_access_key: str
    raw_bucket: str
    evidence_bucket: str
    max_event_bytes: int
    ingest_token: str
    read_token: str
    demo_operator_token: str
    demo_reset_token: str
    s3_server_side_encryption: str = "none"
    s3_kms_key_id: str = ""

    @classmethod
    def from_env(
        cls,
        mode: SocMode | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> "SocModeSettings":
        env = os.environ if environ is None else environ
        selected = mode or SocMode.from_env(env)
        prefix = selected.name.upper()

        def value(name: str, fallback: str = "") -> str:
            # Sensitive runtime settings are mode-scoped only. A generic SOC_*
            # fallback can accidentally bind DEMO to LIVE infrastructure when
            # both deployments share a host environment.
            return env.get(f"{prefix}_{name}", fallback).strip()

        topic_prefix = "chain2wire." + selected.name
        try:
            max_event_bytes = int(value("MAX_UPLOAD_BYTES", "10485760"))
        except ValueError as exc:
            raise ValueError(f"{prefix}_MAX_UPLOAD_BYTES must be an integer") from exc
        if not 1024 <= max_event_bytes <= 100 * 1024 * 1024:
            raise ValueError(f"{prefix}_MAX_UPLOAD_BYTES must be between 1 KiB and 100 MiB")

        return cls(
            mode=selected.name,
            tenant_id=selected.tenant_id,
            database_url=value("DATABASE_URL"),
            database_schema=value("DATABASE_SCHEMA", selected.name),
            kafka_bootstrap_servers=value("KAFKA_BOOTSTRAP_SERVERS"),
            kafka_topic=value("KAFKA_TOPIC", topic_prefix + ".events.v1"),
            kafka_dlq_topic=value("KAFKA_DLQ_TOPIC", topic_prefix + ".quarantine.v1"),
            s3_endpoint_url=value("S3_ENDPOINT_URL"),
            s3_region=value("S3_REGION", "us-east-1"),
            s3_access_key_id=value("S3_ACCESS_KEY_ID"),
            s3_secret_access_key=value("S3_SECRET_ACCESS_KEY"),
            raw_bucket=value("RAW_BUCKET"),
            evidence_bucket=value("EVIDENCE_BUCKET"),
            max_event_bytes=max_event_bytes,
            ingest_token=value("INGEST_TOKEN"),
            read_token=value("READ_TOKEN"),
            # DEMO credentials are read only by the DEMO runtime. A LIVE
            # process never resolves or imports these environment variables.
            demo_operator_token=env.get("DEMO_OPERATOR_TOKEN", "").strip() if selected.demo_enabled else "",
            demo_reset_token=env.get("DEMO_RESET_TOKEN", "").strip() if selected.demo_enabled else "",
            s3_server_side_encryption=value("S3_SERVER_SIDE_ENCRYPTION", "none"),
            s3_kms_key_id=value("S3_KMS_KEY_ID"),
        )

    def _validate_database_url(self) -> None:
        parsed = urlsplit(self.database_url)
        if parsed.scheme not in {"postgres", "postgresql"} or not parsed.hostname:
            raise RuntimeError("SOC_DATABASE_URL must be a PostgreSQL connection URL with a host")

        # Only the mode's own Compose database and loopback are exempt from
        # remote TLS requirements. A DEMO runtime cannot use the LIVE service
        # hostname as a local exception (or vice versa).
        local_hosts = {"localhost", "127.0.0.1", "::1", f"{self.mode}-postgres"}
        if parsed.hostname.lower() in local_hosts:
            return

        query = parse_qs(parsed.query, keep_blank_values=True)
        sslmode = (query.get("sslmode") or [""])[-1].strip().lower()
        sslrootcert = (query.get("sslrootcert") or [""])[-1].strip()
        if sslmode != "verify-full":
            raise RuntimeError(
                "SOC_DATABASE_URL must set sslmode=verify-full for non-local PostgreSQL"
            )
        if not sslrootcert:
            raise RuntimeError(
                "SOC_DATABASE_URL must set sslrootcert for verified PostgreSQL TLS"
            )

    def validate(self, *, role: str) -> None:
        if role not in {"api", "worker", "migrate"}:
            raise ValueError("role must be api, worker, or migrate")
        self._validate_database_url()
        if role == "migrate":
            return
        if not self.database_schema.replace("_", "").isalnum() or not self.database_schema[0].isalpha():
            raise RuntimeError("SOC_DATABASE_SCHEMA must be a safe schema identifier")
        if not self.kafka_bootstrap_servers or ":" not in self.kafka_bootstrap_servers:
            raise RuntimeError("SOC_KAFKA_BOOTSTRAP_SERVERS must contain broker host:port")
        if not self.kafka_topic.startswith(f"chain2wire.{self.mode}."):
            raise RuntimeError("SOC Kafka source topic does not match SOC_MODE")
        if not self.kafka_dlq_topic.startswith(f"chain2wire.{self.mode}.") or self.kafka_topic == self.kafka_dlq_topic:
            raise RuntimeError("SOC Kafka quarantine topic does not match SOC_MODE")
        from urllib.parse import urlsplit
        endpoint = urlsplit(self.s3_endpoint_url)
        local = {"localhost", "127.0.0.1", "::1", f"{self.mode}-minio"}
        if endpoint.scheme not in {"http", "https"} or not endpoint.hostname:
            raise RuntimeError("SOC_S3_ENDPOINT_URL must be an absolute HTTP(S) URL")
        if endpoint.scheme != "https" and endpoint.hostname not in local:
            raise RuntimeError("SOC object storage must use HTTPS outside local Compose")
        if endpoint.hostname not in local:
            if self.s3_server_side_encryption not in {"AES256", "aws:kms"}:
                raise RuntimeError("external SOC object storage requires SSE AES256 or aws:kms")
            if self.s3_server_side_encryption == "aws:kms" and not self.s3_kms_key_id:
                raise RuntimeError("SOC_S3_KMS_KEY_ID is required when SSE mode is aws:kms")
        if not self.s3_access_key_id or len(self.s3_secret_access_key) < 24:
            raise RuntimeError("dedicated SOC object-store credentials are required")
        if not self.raw_bucket or not self.evidence_bucket or self.raw_bucket == self.evidence_bucket:
            raise RuntimeError("SOC raw and evidence buckets must be separate")
        if role == "api" and self.mode == "live":
            for name, token in (("LIVE_INGEST_TOKEN", self.ingest_token), ("LIVE_READ_TOKEN", self.read_token)):
                if len(token) < 32:
                    raise RuntimeError(f"{name} must contain at least 32 characters")
            if self.ingest_token == self.read_token:
                raise RuntimeError("LIVE ingest and read tokens must be distinct")
        if role == "api" and self.mode == "demo":
            demo_tokens = (
                self.ingest_token,
                self.read_token,
                self.demo_operator_token,
                self.demo_reset_token,
            )
            if any(len(token) < 32 for token in demo_tokens):
                raise RuntimeError("DEMO ingest, read, operator and reset credentials must each contain at least 32 characters")
            if len(set(demo_tokens)) != len(demo_tokens):
                raise RuntimeError("DEMO ingest, read, operator and reset credentials must be distinct")
