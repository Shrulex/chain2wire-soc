"""Continuous at-least-once LIVE event consumer with metadata-only quarantine."""
from __future__ import annotations

import hashlib
import json
import logging
import re
import signal
import threading
import time
from typing import Any

from pydantic import ValidationError

from services.live.kafka_io import create_consumer, create_dlq_producer
from services.live.object_store import S3ObjectStore
from services.live.postgres import LiveRecordConflict, PostgresLiveRepository
from services.soc.postgres_store import SocRecordConflictError
from services.live.settings import LiveSettings
from services.soc.models import parse_soc_record
from shared.schemas import CodeSliceAlert, EncryptedFlowAlert, SecurityTelemetryEvent

logger = logging.getLogger("chain2wire.live.worker")
STOP = threading.Event()
ALLOWED_TYPES = {"security_telemetry", "code_alert", "flow_alert", "zeek_connection", "pull_request", "build_scenario", "flow_drift_observation"}


class InvalidLiveEnvelope(ValueError):
    """A permanently invalid or cross-tenant Kafka message."""


def _quarantine_metadata(raw: bytes, message: Any, envelope: Any, reason: str) -> dict[str, Any]:
    event_id = None
    record_type = None
    declared_digest = None
    try:
        if isinstance(envelope, dict):
            event_id = str(envelope.get("event_id", ""))[:128] or None
            record_type = str(envelope.get("record_type", ""))[:64] or None
            raw_ref = envelope.get("raw_object")
            if isinstance(raw_ref, dict):
                declared_digest = str(raw_ref.get("sha256", ""))[:64] or None
    except Exception as metadata_exc:
        event_id = None
        record_type = None
        declared_digest = None
        logger.debug("untrusted LIVE quarantine metadata omitted (%s)", type(metadata_exc).__name__)
    return {
        "source_topic": str(getattr(message, "topic", "unknown"))[:128],
        "source_partition": int(getattr(message, "partition", -1)),
        "source_offset": int(getattr(message, "offset", -1)),
        "event_id": event_id,
        "record_type": record_type,
        "payload_sha256": hashlib.sha256(raw).hexdigest(),
        "declared_raw_sha256": declared_digest,
        "payload_bytes": len(raw),
        "reason_code": reason[:80],
    }


def validate_envelope(envelope: Any, *, settings: LiveSettings, object_store: Any) -> dict[str, Any]:
    if not isinstance(envelope, dict):
        raise InvalidLiveEnvelope("message_not_object")
    if envelope.get("mode") != "LIVE" or envelope.get("tenant_id") != "LIVE":
        raise InvalidLiveEnvelope("cross_tenant_or_mode_message")
    record_type = envelope.get("record_type")
    if record_type not in ALLOWED_TYPES:
        raise InvalidLiveEnvelope("unsupported_live_record_type")
    if envelope.get("schema_version") != "0.1.0":
        raise InvalidLiveEnvelope("unsupported_schema_version")
    payload = envelope.get("payload")
    if not isinstance(payload, dict):
        raise InvalidLiveEnvelope("payload_not_object")

    try:
        record = (
            SecurityTelemetryEvent.model_validate(payload)
            if record_type == "security_telemetry"
            else parse_soc_record(record_type, payload)
        )
    except (ValidationError, ValueError, TypeError) as exc:
        raise InvalidLiveEnvelope("record_schema_validation_failed") from exc
    if record_type == "security_telemetry" and not isinstance(record, SecurityTelemetryEvent):
        raise InvalidLiveEnvelope("wrong_record_type")
    if record_type == "code_alert" and not isinstance(record, CodeSliceAlert):
        raise InvalidLiveEnvelope("wrong_alert_schema")
    if record_type == "flow_alert" and not isinstance(record, EncryptedFlowAlert):
        raise InvalidLiveEnvelope("wrong_alert_schema")

    event_id = str(record.event_id)
    if envelope.get("event_id") != event_id:
        raise InvalidLiveEnvelope("event_id_mismatch")
    raw = envelope.get("raw_object")
    if not isinstance(raw, dict):
        raise InvalidLiveEnvelope("raw_object_reference_missing")
    bucket = str(raw.get("bucket", ""))
    key = str(raw.get("key", ""))
    sha256 = str(raw.get("sha256", ""))
    size_bytes = raw.get("size_bytes")
    if (
        isinstance(size_bytes, bool)
        or not isinstance(size_bytes, int)
        or size_bytes <= 0
        or size_bytes > settings.max_event_bytes
        or not re.fullmatch(r"[0-9a-f]{64}", sha256)
    ):
        raise InvalidLiveEnvelope("raw_object_reference_invalid")
    expected_bucket = settings.raw_bucket if record_type in {"security_telemetry", "zeek_connection"} else settings.evidence_bucket
    if bucket != expected_bucket:
        raise InvalidLiveEnvelope("raw_object_wrong_bucket")
    try:
        object_store.verify(
            bucket,
            key,
            sha256,
            expected_size=size_bytes,
            max_bytes=settings.max_event_bytes,
        )
    except (ValueError, RuntimeError) as exc:
        raise InvalidLiveEnvelope("raw_object_integrity_check_failed") from exc
    return {
        "mode": "LIVE",
        "tenant_id": "LIVE",
        "record_type": record_type,
        "event_id": event_id,
        "payload": record.model_dump(mode="json"),
        "raw_object": {"bucket": bucket, "key": key, "sha256": sha256, "size_bytes": size_bytes},
    }


def _dlq_envelope(metadata: dict[str, Any], reason_code: str) -> dict[str, Any]:
    # Never copy the original broker value or PII into the DLQ.
    return {
        "mode": "LIVE",
        "tenant_id": "LIVE",
        "reason_code": reason_code[:80],
        "source": {
            "topic": metadata.get("source_topic"),
            "partition": metadata.get("source_partition"),
            "offset": metadata.get("source_offset"),
        },
        "event_id": metadata.get("event_id"),
        "record_type": metadata.get("record_type"),
        "broker_message_sha256": metadata.get("payload_sha256"),
        "declared_raw_sha256": metadata.get("declared_raw_sha256"),
        "payload_bytes": metadata.get("payload_bytes"),
        "quarantined_at": time.time(),
    }


def _send_to_quarantine(
    raw_value: bytes,
    message: Any,
    envelope: Any,
    reason_code: str,
    *,
    settings: LiveSettings,
    repository: Any,
    dlq_producer: Any,
) -> dict[str, Any]:
    metadata = _quarantine_metadata(raw_value, message, envelope, reason_code)
    key = f"{metadata['source_partition']}:{metadata['source_offset']}"
    dlq_producer.send(
        settings.kafka_dlq_topic,
        key=key,
        value=_dlq_envelope(metadata, reason_code),
    ).get(timeout=15)
    repository.quarantine(metadata, reason_code=reason_code)
    return {"quarantined": True, "reason_code": reason_code}


def process_envelope(
    raw_value: bytes,
    message: Any,
    *,
    settings: LiveSettings,
    repository: Any,
    object_store: Any,
    dlq_producer: Any,
) -> dict[str, Any]:
    envelope: Any = None
    try:
        envelope = json.loads(raw_value)
    except (json.JSONDecodeError, UnicodeDecodeError, TypeError):
        return _send_to_quarantine(
            raw_value, message, None, "message_json_invalid",
            settings=settings, repository=repository, dlq_producer=dlq_producer,
        )

    try:
        validated = validate_envelope(envelope, settings=settings, object_store=object_store)
        result = repository.persist_message(validated)
        return {"quarantined": False, **result}
    except InvalidLiveEnvelope as exc:
        reason = str(exc)
    except (LiveRecordConflict, SocRecordConflictError):
        # A reused idempotency key with different content is poison, not a
        # transient database failure. Quarantine it so the partition progresses.
        reason = "event_id_payload_conflict"

    return _send_to_quarantine(
        raw_value, message, envelope, reason,
        settings=settings, repository=repository, dlq_producer=dlq_producer,
    )


def run_worker(
    *,
    settings: LiveSettings | None = None,
    repository: Any | None = None,
    object_store: Any | None = None,
    consumer: Any | None = None,
    dlq_producer: Any | None = None,
    stop_event: threading.Event | None = None,
    sleep: Any = time.sleep,
) -> None:
    config = settings or LiveSettings.from_env()
    config.validate(role="worker")
    repo = repository
    objects = object_store
    bus = consumer
    quarantine_bus = dlq_producer
    owns_repository = repository is None
    owns_object_store = object_store is None
    stop = stop_event if stop_event is not None else STOP

    def request_stop(_signum: int, _frame: Any) -> None:
        stop.set()

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    last_heartbeat = 0.0
    try:
        if repo is None:
            repo = PostgresLiveRepository(config.database_url)
        if objects is None:
            objects = S3ObjectStore(config)
        if bus is None:
            bus = create_consumer(config)
        if quarantine_bus is None:
            quarantine_bus = create_dlq_producer(config)
        objects.check()
        repo.check()
        logger.info("LIVE consumer started topic=%s tenant=LIVE", config.kafka_topic)
        while not stop.is_set():
            batches = bus.poll(timeout_ms=1000, max_records=1)
            messages = [message for records in batches.values() for message in records]
            if not messages:
                now = time.monotonic()
                if now - last_heartbeat >= 15:
                    try:
                        repo.heartbeat()
                        last_heartbeat = now
                    except Exception:
                        logger.exception("LIVE heartbeat persistence failed")
                continue
            for message in messages:
                if stop.is_set():
                    break
                try:
                    result = process_envelope(
                        message.value,
                        message,
                        settings=config,
                        repository=repo,
                        object_store=objects,
                        dlq_producer=quarantine_bus,
                    )
                    repo.heartbeat(
                        processed=not result.get("quarantined", False),
                        event_id=result.get("event_id"),
                    )
                    # kafka-python's commit() is synchronous. Do not use the
                    # confluent-kafka asynchronous keyword here: it is unsupported.
                    bus.commit()
                except Exception as exc:
                    # Transient PostgreSQL/S3/Kafka failures do not advance
                    # the Kafka offset. The same event is replayed on recovery.
                    try:
                        repo.heartbeat(error_class=type(exc).__name__)
                    except Exception as heartbeat_exc:
                        logger.warning("could not persist LIVE failure heartbeat (%s)", type(heartbeat_exc).__name__)
                    logger.exception("LIVE processing failed; retaining broker offset")
                    try:
                        from kafka.structs import TopicPartition
                        bus.seek(TopicPartition(message.topic, message.partition), message.offset)
                    except Exception as seek_exc:
                        # Continuing to poll after a failed rewind is unsafe:
                        # a later successful commit on this partition could
                        # advance the group offset past the unprocessed event.
                        logger.exception("failed to seek the LIVE consumer back to failed offset; stopping worker")
                        stop.set()
                        raise RuntimeError(
                            "LIVE worker cannot safely rewind the failed offset; stopping to prevent offset loss"
                        ) from seek_exc
                    sleep(2)
                    break
    finally:
        if bus is not None:
            try:
                try:
                    bus.close(autocommit=False)
                except TypeError:
                    bus.close()
            except Exception:
                logger.exception("could not close LIVE Kafka consumer cleanly")
        if quarantine_bus is not None:
            try:
                quarantine_bus.flush(timeout=15)
            except Exception:
                logger.exception("could not flush LIVE quarantine producer during shutdown")
            try:
                quarantine_bus.close(timeout=15)
            except Exception:
                logger.exception("could not close LIVE quarantine producer during shutdown")
        if owns_object_store and objects is not None:
            try:
                objects.close()
            except Exception:
                logger.exception("could not close owned LIVE S3 object-store client")
        if owns_repository and repo is not None and hasattr(repo, "close"):
            try:
                repo.close()
            except Exception:
                logger.exception("could not close owned LIVE PostgreSQL repository")
        logger.info("LIVE consumer stopped cleanly")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    run_worker()
