"""Fail-closed configuration for the isolated LIVE data plane."""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping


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
            mode=env.get("CHAIN2WIRE_MODE", "").strip().upper(),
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
        )

    def validate(self, role: str = "api") -> None:
        if role not in {"api", "worker", "migrate"}:
            raise ValueError("LIVE runtime role must be api, worker, or migrate")
        required = {"CHAIN2WIRE_MODE=LIVE": self.mode == "LIVE"}
        if role == "migrate":
            required["LIVE_MIGRATION_DATABASE_URL"] = bool(self.migration_database_url)
        else:
            required.update({
                "LIVE_DATABASE_URL": bool(self.database_url),
                "LIVE_KAFKA_BOOTSTRAP_SERVERS": bool(self.kafka_bootstrap_servers),
                "LIVE_S3_ENDPOINT_URL": bool(self.s3_endpoint_url),
                "LIVE_S3_ACCESS_KEY_ID": bool(self.s3_access_key_id),
                "LIVE_S3_SECRET_ACCESS_KEY": bool(self.s3_secret_access_key),
                "LIVE_RAW_BUCKET": bool(self.raw_bucket),
                "LIVE_EVIDENCE_BUCKET": bool(self.evidence_bucket),
            })
        if role == "api":
            required.update({
                "LIVE_INGEST_TOKEN": bool(self.ingest_token),
                "LIVE_ALERT_TOKEN": bool(self.alert_token),
                "LIVE_READ_TOKEN": bool(self.read_token),
            })
        missing = [name for name, present in required.items() if not present]
        if missing:
            raise RuntimeError(
                "LIVE service refuses to start; missing required configuration: "
                + ", ".join(missing)
            )
        if role != "migrate" and self.database_url.startswith("sqlite"):
            raise RuntimeError("LIVE_DATABASE_URL must use PostgreSQL; SQLite is demo/local-only")
        if role == "migrate" and self.migration_database_url.startswith("sqlite"):
            raise RuntimeError("LIVE_MIGRATION_DATABASE_URL must use PostgreSQL")
        if role == "migrate":
            return
        if self.raw_bucket == self.evidence_bucket:
            raise RuntimeError("LIVE raw telemetry and forensic evidence must use separate buckets")
        if len({self.ingest_token, self.alert_token, self.read_token}) != 3:
            raise RuntimeError("LIVE ingestion, alert, and read credentials must be distinct")
        if self.kafka_topic == self.kafka_dlq_topic:
            raise RuntimeError("LIVE Kafka source and quarantine topics must be distinct")
        if os.getenv("KAFKA_SECURITY_PROTOCOL", "SSL").strip().upper() != "SSL":
            raise RuntimeError("LIVE Kafka must use SSL/mTLS; plaintext is development-only")
